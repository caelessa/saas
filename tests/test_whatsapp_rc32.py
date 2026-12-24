"""Sem acesso à rede ou a uma DATABASE_URL externa, mesmo com FF_WA_TENANTS definido."""

import hashlib
import hmac
import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import Mock, patch

import requests
from flask import g
from pypdf import PdfReader
from services.communication_service import CommunicationError, CommunicationService
from services.whatsapp_catalog import CATALOG

ORIGIN = "https://app.frotafaciltech.com.br"
ENV = dict(
    FF_WA_ACCESS_TOKEN="fake",
    FF_WA_PHONE_NUMBER_ID="123",
    FF_WA_WABA_ID="456",
    META_APP_SECRET="fake",
    FF_WA_VERIFY_TOKEN="fake",
)


def catalog_response(url, params, **kwargs):
    name = params["name"]
    spec = next(t for t in CATALOG.values() if t.name == name)
    body = " ".join(("R$ " if i in spec.money else "") + "{{%d}}" % i for i in range(1, spec.count + 1))
    result = Mock()
    result.json.return_value = {
        "data": [
            dict(
                name=name,
                language="pt_BR",
                category="UTILITY",
                status="APPROVED",
                components=[{"type": "BODY", "text": body}],
            )
        ]
    }
    return result


class Meta(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, ENV, clear=True))
        self.get = self.enterContext(patch("requests.get", side_effect=catalog_response))
        self.post = self.enterContext(patch("requests.post"))
        self.post.return_value.json.return_value = {"messages": [{"id": "wamid.test"}]}
        self.central = CommunicationService.effective_integration(None, 2, "central")

    def send(self, purpose, values, **options):
        options.setdefault("template_name", CATALOG[purpose].name)
        return CommunicationService().send_whatsapp(
            phone="5511999990000",
            message="teste",
            integration=self.central,
            purpose=purpose,
            template_parameters=values,
            **options,
        )

    def check_payload(self, name, values):
        self.assertEqual(
            self.post.call_args.kwargs["json"]["template"],
            dict(
                name=name,
                language={"code": "pt_BR"},
                components=[dict(type="body", parameters=[dict(type="text", text=str(v)) for v in values])],
            ),
        )


class CatalogTests(Meta):
    def test_block_invalid(self):
        for purpose in ("manutencao_agendada", "lembrete_manutencao"):
            with self.assertRaisesRegex(CommunicationError, "horário"):
                self.send(purpose, ["x"] * 6)
        km = ["Nome", "Modelo", "Placa", ORIGIN + "/km/token"]
        for values, kw in [
            (km[:-1], {}),
            (km, dict(template_language="en_US")),
            (km, dict(template_name="envio_contrato")),
            (km[:3] + ["https://outro.test/x"], {}),
            (km[:3] + ["http://app.frotafaciltech.com.br/km/x"], {}),
        ]:
            with self.assertRaises(CommunicationError):
                self.send("solicitacao_km", values, **kw)
        self.post.assert_not_called()
        self.get.assert_not_called()

    def test_catalog_and_transport_errors(self):
        values = ["Nome", "Modelo", "Placa", ORIGIN + "/km/token"]
        self.get.side_effect = requests.Timeout()
        with self.assertRaises(CommunicationError):
            self.send("solicitacao_km", values)
        self.post.assert_not_called()
        self.get.side_effect = catalog_response
        for body in ({}, {"messages": [{}]}, {"messages": [None]}, {"messages": [{"id": " "}]}, None):
            self.post.return_value.json.return_value = body
            with self.assertRaises(CommunicationError):
                self.send("solicitacao_km", values)
        self.post.return_value.ok = False
        self.post.return_value.status_code = 400
        with self.assertRaisesRegex(CommunicationError, "400"):
            self.send("solicitacao_km", values)
        self.post.side_effect = requests.Timeout()
        with self.assertRaises(CommunicationError):
            self.send("solicitacao_km", values)

    def test_metadata_and_currency(self):
        values = ["Nome", "Veículo", "Placa", "800,00", "01/01/2026"]
        result = catalog_response("", {"name": "lembrete_pagamento_semanal"})
        self.get.side_effect = None
        self.get.return_value = result
        meta = result.json.return_value["data"][0]
        for field, value in [
            ("language", "en_US"),
            ("status", "PAUSED"),
            ("category", "AUTHENTICATION"),
            ("components", [dict(type="BODY", text="{{2}} {{1}}")]),
        ]:
            with patch.dict(meta, {field: value}), self.assertRaises(CommunicationError):
                self.send("pagamento_sem_link", values)
        self.post.assert_not_called()
        meta["components"][0]["text"] = "{{1}} {{2}} {{3}} {{4}} {{5}}"
        self.send("pagamento_sem_link", values)
        self.check_payload(meta["name"], values[:3] + ["R$ 800,00", values[4]])

    def test_mode_isolation(self):
        raw = SimpleNamespace(
            tenant_id=2,
            ativo=True,
            tipo="whatsapp",
            configuracao=json.dumps(
                dict(
                    provider="business",
                    mileage_template_name="legado",
                    phone_number_id="999",
                    access_token="own",
                )
            ),
        )
        os.environ["FF_WA_TENANTS"] = "2"
        service = CommunicationService()
        self.assertEqual(service.parse_config(raw)["mileage_template_name"], "solicitacao_km")
        own = service.effective_integration(raw, 2, "own")
        service.send_whatsapp(integration=own, phone="55", message="test")
        self.assertIn("/999/messages", self.post.call_args.args[0])
        self.assertEqual(self.post.call_args.kwargs["json"]["type"], "text")
        with self.assertRaises(CommunicationError):
            service.send_whatsapp(
                integration=service.effective_integration(raw, 2, "off"), phone="55", message="test"
            )
        self.assertEqual(self.post.call_count, 1)


class AppTests(Meta):
    @classmethod
    def setUpClass(cls):
        global ff
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.pg = os.getenv("FF_TEST_LOCAL_PG") == "1"
        uri = "sqlite:///" + tmp.name + "/wa.db"
        if cls.pg:
            import pgserver

            pg = pgserver.get_server(tmp.name, cleanup_mode="stop")
            cls.addClassCleanup(pg.cleanup)
            uri = pg.get_uri()
        with patch.dict(os.environ, dict(DATABASE_URL=uri, SECRET_KEY="test"), clear=True):
            import app as ff
        assert ff.app.config["SQLALCHEMY_DATABASE_URI"] == uri
        ff.app.testing = True
        with ff.app.app_context():
            cls.addClassCleanup(ff.db.engine.dispose)

    def setUp(self):
        super().setUp()
        self.enterContext(ff.app.test_request_context("/", base_url="http://host.invalid"))
        self.db = ff.db.session
        tenant = ff.Tenant(nome="Locadora")
        self.db.add(tenant)
        self.db.flush()
        t = self.t = tenant.id
        self.d = ff.Driver(tenant_id=t, nome="Ana", telefone="11999990000")
        self.v = ff.Vehicle(tenant_id=t, placa="ABC1234", marca_modelo="Carro")
        self.c = ff.Contract(
            tenant_id=t,
            driver=self.d,
            vehicle=self.v,
            status="Ativo",
            valor_locacao=800,
            numero_contrato="C" + str(t),
            dia_vencimento="quarta-feira",
            arquivo_pdf="test.pdf",
        )
        self.db.add_all([self.d, self.v, self.c])
        self.db.commit()
        os.environ["FF_WA_TENANTS"] = str(t)

    def test_vehicle_registration_requires_explicit_odometer_reading(self):
        client = self.client()
        plate = "TST1A23"
        form = {"placa": plate, "marca_modelo": "Carro teste"}
        with patch.object(ff, "armazenar_documento_cadastro") as storage:
            for reading in ({}, {"km_atual": ""}, {"km_atual": "-1"}, {"km_atual": "1.5"}, {"km_atual": "2147483648"}):
                with self.subTest(reading=reading):
                    response = client.post("/veiculos", data={**form, **reading}, follow_redirects=True)
                    self.assertIn("Informe a quilometragem atual do painel", response.get_data(as_text=True))
                    self.assertIsNone(ff.Vehicle.query.filter_by(tenant_id=self.t, placa=plate).first())
            storage.assert_not_called()
            for plate, reading in ((plate, 0), ("TST1A24", 6550)):
                response = client.post("/veiculos", data={**form, "placa": plate, "km_atual": str(reading)})
                self.assertEqual(response.status_code, 302)
                vehicle = ff.Vehicle.query.filter_by(tenant_id=self.t, placa=plate).one()
                self.assertEqual(vehicle.km_atual, reading)
                odometer = ff.Odometer.query.filter_by(tenant_id=self.t, vehicle_id=vehicle.id, origem="Cadastro").one()
                self.assertEqual(odometer.km, reading)

        with ff.app.test_request_context():
            for template, context in (
                ("veiculos.html", {"items": [], "investidores": []}),
                ("confirmar_veiculo.html", {"dados": {}, "investidores": []}),
            ):
                rendered = ff.render_template(template, **context)
                self.assertRegex(rendered, r'name="km_atual"[^>]*\brequired\b')

    def test_motorista_cpf_duplicado_no_cadastro_manual_e_cnh(self):
        client = self.client()
        tenant_id, driver_id, contract_id = self.t, self.d.id, self.c.id
        self.d.cpf = "529.982.247-25"
        self.db.commit()
        edit_url = f"/motoristas/{driver_id}/editar"

        response = client.post("/motoristas", data={"nome": "Duplicado", "cpf": "52998224725"})
        self.assertEqual(response.location, edit_url)
        with patch.object(ff, "storage") as storage, patch.object(ff, "extract_text"), patch.object(
            ff, "parse_cnh", return_value={"nome": "Importada", "cpf": "52998224725"}
        ):
            response = client.post("/motoristas/importar", data={"arquivo": (BytesIO(b"teste"), "cnh.pdf")})
            self.assertIn('value="52998224725"', response.get_data(as_text=True))
            temp_key = storage.upload.call_args.args[1]
            dados = {"nome": "Importada", "_documento_temp_key": temp_key}
            response = client.post("/motoristas", data={**dados, "cpf": "52998224724"})
            self.assertEqual(response.status_code, 400)
            self.assertIn(temp_key, response.get_data(as_text=True))
            response = client.post("/motoristas", data={**dados, "cpf": "52998224725"})
            self.assertEqual(response.location, edit_url)
            storage.download.assert_not_called()

        self.assertEqual(ff.Driver.query.filter_by(tenant_id=tenant_id).count(), 1)
        self.assertEqual(ff.Document.query.filter_by(tenant_id=tenant_id).count(), 0)
        self.assertEqual(self.db.get(ff.Driver, driver_id).nome, "Ana")
        self.assertEqual(self.db.get(ff.Contract, contract_id).driver_id, driver_id)

        outra_locadora = ff.Tenant(nome="Outra locadora")
        self.db.add(outra_locadora)
        self.db.commit()
        self.t = outra_locadora.id
        outro_cliente = self.client()
        g.pop("_login_user", None)
        response = outro_cliente.post("/motoristas", data={"nome": "Outro cadastro", "cpf": "52998224725"})
        self.assertEqual(response.location, "/motoristas")
        self.assertEqual(ff.Driver.query.filter_by(tenant_id=self.t).one().cpf, "52998224725")
        self.assertEqual(outro_cliente.post(edit_url, data={"cpf": "52998224725"}).status_code, 404)

    def test_motorista_cpf_valida_alteracoes_e_preserva_cadastros_antigos(self):
        client = self.client()
        self.d.cpf = "CPF antigo"
        outro = ff.Driver(tenant_id=self.t, nome="Outro", cpf="52998224725")
        self.db.add(outro)
        self.db.commit()
        edit_url = f"/motoristas/{self.d.id}/editar"
        response = client.post(edit_url, data={"nome": "Ana Atualizada", "cpf": "CPF antigo"})
        self.assertEqual(response.location, "/motoristas")
        self.assertEqual(self.d.nome, "Ana Atualizada")
        self.assertEqual(self.d.cpf, "CPF antigo")

        for cpf in ("529.982.247-25", "52998224724", "11111111111", "529 982 247 25"):
            with self.subTest(cpf=cpf):
                response = client.post(edit_url, data={"nome": "Mudança indevida", "cpf": cpf})
                self.assertEqual(response.location, edit_url)
                self.assertEqual(self.d.nome, "Ana Atualizada")

        response = client.post(edit_url, data={"nome": self.d.nome, "cpf": "123.456.789-09"})
        self.assertEqual(response.location, "/motoristas")
        self.assertEqual(self.d.cpf, "123.456.789-09")
        response = client.post("/motoristas", data={"nome": "Sem CPF", "cpf": ""})
        self.assertEqual(response.location, "/motoristas")
        self.assertIsNone(ff.Driver.query.filter_by(tenant_id=self.t, nome="Sem CPF").one().cpf)

    def test_locadora_cnpj_validation(self):
        client = self.client()
        tenant = self.db.get(ff.Tenant, self.t)
        other = ff.Tenant(nome="Outra locadora", cnpj="11.222.333/0001-81")
        tenant.cnpj = "Cadastro antigo"
        self.db.add(other)
        self.db.commit()
        url = "/configuracoes/locadora"

        self.assertIn("Cadastro antigo", client.get(url).get_data(as_text=True))
        for invalid in ("GUTOS CAR", "11222333000180", "12.ABC.345/01DE-34", "00000000000000"):
            with self.subTest(invalid=invalid):
                response = client.post(url, data={"cnpj": invalid, "nome_fantasia": "Mudança"}, follow_redirects=True)
                self.assertIn("Informe um CNPJ válido", response.get_data(as_text=True))
                self.assertEqual(tenant.cnpj, "Cadastro antigo")
                self.assertEqual(tenant.nome, "Locadora")

        for value, expected in (
            ("11222333000181", "11.222.333/0001-81"),
            ("12.abc.345/01de-35", "12.ABC.345/01DE-35"),
            ("", None),
        ):
            with self.subTest(value=value):
                response = client.post(url, data={"cnpj": value}, follow_redirects=True)
                self.assertIn("Dados e identidade visual da locadora atualizados", response.get_data(as_text=True))
                self.assertEqual(tenant.cnpj, expected)
                self.assertEqual(other.cnpj, "11.222.333/0001-81")

    def test_portals_contract_inspection(self):
        owner = ff.Investor(tenant_id=self.t, nome="Bruno", telefone="11999990001")
        item = ff.Inspection(
            tenant_id=self.t, driver=self.d, vehicle=self.v, tipo_vistoria="fotos", token="fotos"
        )
        self.db.add_all([owner, item])
        self.db.commit()
        for func, obj, name, args in [
            (
                ff.enviar_acesso_portal_motorista_whatsapp,
                self.d,
                "acesso_portal_motorista",
                ["Ana", "Locadora"],
            ),
            (
                ff.enviar_acesso_portal_proprietario_whatsapp,
                owner,
                "portal_proprietario",
                ["Bruno", "Locadora"],
            ),
            (
                ff.enviar_contrato_whatsapp_automatico,
                self.c,
                "envio_contrato",
                ["Ana", self.c.numero_contrato, "Carro", "ABC1234"],
            ),
            (
                ff.enviar_vistoria_whatsapp_automatico,
                item,
                "solicitacao_vistoria_fotos",
                ["Ana", "Locadora", "Carro", "ABC1234"],
            ),
        ]:
            ok, msg = func(obj)
            self.assertTrue(ok, msg)
            row = (
                ff.MessageQueue.query.filter_by(tenant_id=self.t).order_by(ff.MessageQueue.id.desc()).first()
            )
            link = json.loads(row.template_parameters)[len(args)]
            self.assertTrue(link.startswith(ORIGIN + "/"))
            self.check_payload(name, args + [link] + (["1"] if obj is item else []))
            self.assertIsNone(row.sent_at)
        self.assertFalse(ff.Integration.query.filter_by(tenant_id=self.t).first())

    def test_billing_variants(self):
        audit = SimpleNamespace(billing_date=date(2026, 12, 11))
        cfg = ff._automation_cfg(self.t)[1]
        info = dict(
            usa_excesso=False,
            valor_base=800,
            km_periodo=1100,
            limite_km=1000,
            km_excedente=100,
            valor_excesso=150,
            total=950,
        )
        link = ORIGIN + "/pagamento/test"
        base = ["Ana", "Carro", "ABC1234", "800,00"]
        extra = ["1100", "1000", "100", "150,00", "950,00"]
        for excess, url, name, expected in [
            (False, link, "cobranca_semanal_com_comprovante", base + ["09/12/2026", link]),
            (False, None, "lembrete_pagamento_semanal", base + ["09/12/2026"]),
            (True, link, "cobranca_semanal_excesso_com_comprovante", base + extra + ["09/12/2026", link]),
            (True, None, "cobranca_semanal_com_excesso", ["Ana", "Carro", "800,00"] + extra),
        ]:
            info["usa_excesso"] = excess
            if excess and not url:
                with self.assertRaises(CommunicationError):
                    ff._billing_template(self.c, audit, cfg, info, url)
                self.c.dia_vencimento = "segunda-feira"
            purpose, template, values = ff._billing_template(self.c, audit, cfg, info, url)
            self.send(purpose, values, template_name=template)
            self.check_payload(name, expected)

    def test_resend(self):
        row, audit, _, err = ff.gerar_e_enviar_cobranca(self.c)
        self.assertIsNone(err)
        self.db.commit()
        self.assertEqual(row.status, "ACEITA_META")
        self.assertIsNotNone(ff.gerar_e_enviar_cobranca(self.c)[3])
        audit.last_reminder_at -= timedelta(hours=1)
        self.c.valor_locacao = 900
        self.db.commit()
        new, same, _, err = ff.gerar_e_enviar_cobranca(self.c)
        self.assertIsNone(err)
        self.assertEqual(same.id, audit.id)
        self.assertEqual(same.base_amount, 800)
        self.assertEqual(new.template_parameters, row.template_parameters)
        self.assertEqual(self.post.call_count, 2)

    def test_km_and_webhook(self):
        self.db.add(
            ff.Integration(
                tenant_id=self.t,
                tipo="whatsapp",
                configuracao=json.dumps(
                    dict(
                        automation_enabled=True,
                        km_automation_enabled=True,
                        km_automation_weekdays=list(range(7)),
                        km_start_hour=0,
                        km_end_hour=23,
                    )
                ),
            )
        )
        self.db.commit()
        self.assertEqual(ff.processar_km_automatico(self.t), 1)
        self.assertEqual(ff.processar_km_automatico(self.t), 0)
        req = ff.MileageRequest.query.filter_by(tenant_id=self.t).one()
        self.check_payload("solicitacao_km", ["Ana", "Carro", "ABC1234", ORIGIN + "/km/" + req.token])
        row = ff.MessageQueue.query.filter_by(tenant_id=self.t).one()
        row.external_id = "wamid.km"
        self.db.commit()
        for state, expected in [("delivered", "ENTREGUE"), ("read", "LIDA"), ("delivered", "LIDA")]:
            body = json.dumps(
                dict(entry=[dict(changes=[dict(value=dict(statuses=[dict(id="wamid.km", status=state)]))])])
            ).encode()
            sig = hmac.new(b"fake", body, hashlib.sha256).hexdigest()
            response = ff.app.test_client().post(
                "/webhooks/whatsapp",
                data=body,
                content_type="application/json",
                headers={"X-Hub-Signature-256": "sha256=" + sig},
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(row.status, expected)

    def test_queue_mode_change(self):
        row, _, _ = ff.criar_mensagem_whatsapp(
            tenant_id=self.t,
            driver=self.d,
            body="teste",
            message_type="lembrete_manutencao",
            related_entity="Manutencao",
            related_entity_id=1,
            scheduled_at=ff.agora_sao_paulo_naive() - timedelta(minutes=1),
        )
        self.db.add(
            ff.Integration(tenant_id=self.t, tipo="whatsapp_platform_mode", configuracao='{"mode":"own"}')
        )
        self.db.commit()
        self.assertEqual(ff.processar_mensagens_agendadas(self.t), 1)
        self.assertEqual(row.status, "CANCELADA")
        self.assertEqual(ff.processar_mensagens_agendadas(self.t), 0)
        self.post.assert_not_called()

    def test_concurrent_billing(self):
        if not self.pg:
            self.skipTest("Requer FF_TEST_LOCAL_PG=1 e pgserver")
        barrier = Barrier(2)
        cid = self.c.id

        def run():
            with ff.app.test_request_context("/"):
                contract = ff.db.session.get(ff.Contract, cid)
                barrier.wait(timeout=5)
                ff.gerar_e_enviar_cobranca(contract)
                ff.db.session.commit()

        with ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(run) for _ in range(2)]
            for job in jobs:
                job.result()
        self.assertEqual(ff.BillingAudit.query.filter_by(tenant_id=self.t).count(), 1)
        self.assertEqual(self.post.call_count, 1)

    def client(self):
        user = ff.User(
            tenant_id=self.t,
            email=f"t{self.t}@example.invalid",
            nome="Teste",
            senha=ff.generate_password_hash("senha-teste-inicial", method="pbkdf2:sha256:1000"),
        )
        self.db.add(user)
        self.db.commit()
        client = ff.app.test_client()
        with client.session_transaction() as session:
            session["_user_id"] = user.get_id()
            session["_fresh"] = True
        return client

    def test_contract_activation_blocks_due_maintenance_but_allows_future_schedule(self):
        client = self.client()
        self.c.status = "Assinado"
        self.v.status = "Reservado"
        self.v.current_contract_id = self.c.id
        self.v.current_driver_id = self.d.id
        self.v.km_atual = 1500
        today = ff.agora_sao_paulo_naive().date()
        review = ff.Maintenance(tenant_id=self.t, vehicle_id=self.v.id, tipo="Revisão",
                                status="Ativa", data=(today-timedelta(days=10)).isoformat(),
                                proxima_data=(today-timedelta(days=1)).isoformat())
        other = ff.Tenant(nome="Outra locadora")
        self.db.add_all([review, other])
        self.db.flush()
        self.db.add(ff.Maintenance(tenant_id=other.id, vehicle_id=self.v.id, tipo="Outra revisão",
                                   status="Ativa", proxima_data=review.proxima_data))
        self.db.commit()
        url = f"/contratos/{self.c.id}/status"

        def blocked():
            self.db.commit()
            self.assertEqual(client.post(url, data={"status": "Ativo"}).status_code, 302)
            self.assertEqual(self.c.status, "Assinado")

        blocked()
        review.proxima_data = (today+timedelta(days=1)).isoformat()
        review.proxima_km = 1500
        blocked()
        review.proxima_km = 1600
        review.status = "Em andamento"
        blocked()
        review.status = "Ativa"
        self.v.status = "Manutenção"
        blocked()
        self.v.status = "Reservado"
        self.v.controlar_oleo = True
        self.v.ultima_troca_oleo_km = 500
        self.v.intervalo_oleo_km = 1000
        blocked()

        self.v.ultima_troca_oleo_km = 1500
        review.proxima_data = None
        self.db.commit()
        self.assertEqual(client.post(url, data={"status": "Ativo"}).status_code, 302)
        self.assertEqual((self.c.status, self.v.status), ("Ativo", "Alugado"))
        self.post.assert_not_called()

    def test_public_signing_with_overdue_oil_does_not_store_files_or_activate(self):
        self.set_oil()
        self.v.km_atual = 150125
        self.c.status = "Visualizado"
        self.c.hash_documento = "hash-ficticio"
        self.c.codigo_publico = "teste-oleo-vencido"
        self.db.commit()
        with patch.object(ff.SignatureService, "validate_and_decode", return_value=b"imagem"), patch.object(ff, "storage") as storage:
            response = ff.app.test_client().post(
                "/contrato-publico/teste-oleo-vencido/assinar", base_url=ORIGIN,
                data={"signatario_nome": "Motorista de teste", "aceite": "1"},
            )
            self.assertEqual(response.status_code, 302)
            storage.upload.assert_not_called()
        self.assertEqual(self.c.status, "Visualizado")
        self.assertIsNone(self.c.signature)
        self.post.assert_not_called()

    def test_existing_charge_can_be_paid_after_contract_ends(self):
        client = self.client()
        self.c.status = "Encerrado"
        self.v.status = "Disponível"
        other = ff.Tenant(nome="Outra locadora")
        cancelled = ff.Contract(tenant_id=self.t, vehicle_id=self.v.id, status="Cancelado")
        self.db.add_all([other, cancelled])
        self.db.flush()
        today = ff.agora_sao_paulo_naive().date()
        audit = ff.BillingAudit(
            tenant_id=self.t, contract_id=self.c.id, billing_date=today - timedelta(days=14),
            total_amount=900, body="teste", payment_status="COMPROVANTE_RECEBIDO",
            receipt_key="teste/comprovante.pdf", receipt_name="comprovante.pdf",
        )
        foreign = ff.BillingAudit(
            tenant_id=other.id, contract_id=self.c.id, billing_date=today,
            total_amount=900, body="teste",
        )
        invalid = ff.BillingAudit(
            tenant_id=self.t, contract_id=cancelled.id, billing_date=today,
            total_amount=900, body="teste",
        )
        self.db.add_all([audit, foreign, invalid])
        self.db.flush()
        reminder = ff.MessageQueue(
            tenant_id=self.t, related_entity="Cobranca", related_entity_id=audit.id,
            recipient="5511999990000", body="teste", message_type="lembrete_pagamento_semanal",
            status="AGENDADA",
        )
        self.db.add(reminder)
        self.db.commit()

        self.assertEqual(ff._valores_a_receber_locadora(self.t, today)["total"], 900)
        self.assertEqual(client.post(f"/cobrancas/auditoria/{foreign.id}/pago").status_code, 404)
        self.assertEqual(client.post(f"/cobrancas/auditoria/{invalid.id}/pago").status_code, 302)
        self.assertEqual(invalid.payment_status, "PENDENTE")
        self.assertEqual(client.post(f"/cobrancas/{self.c.id}/baixa-manual-criar").status_code, 302)
        self.assertEqual(audit.payment_status, "COMPROVANTE_RECEBIDO")

        url = f"/cobrancas/auditoria/{audit.id}/pago"
        self.assertEqual(client.post(url, data={"payment_method": "Pix"}).status_code, 302)
        self.assertEqual(audit.payment_status, "PAGO")
        self.assertEqual(audit.receipt_key, "teste/comprovante.pdf")
        self.assertEqual(reminder.status, "CANCELADA")
        self.assertEqual(self.c.status, "Encerrado")
        self.assertEqual(self.v.status, "Disponível")
        self.assertEqual(ff._valores_a_receber_locadora(self.t, today)["total"], 0)
        self.assertEqual(ff.resumo_caixa_locadora(self.t, today, today)["entradas"], 900)

        paid_at = audit.paid_at
        self.assertEqual(client.post(url, data={"payment_method": "Dinheiro"}).status_code, 302)
        self.assertEqual((audit.paid_at, audit.payment_method), (paid_at, "Pix"))
        self.assertEqual(ff.BillingAudit.query.filter_by(tenant_id=self.t, contract_id=self.c.id).count(), 1)
        self.post.assert_not_called()

    def test_financeiro_locadora_uses_payment_dates_and_isolates_tenants(self):
        other = ff.Tenant(nome="Outra locadora")
        self.db.add(other)
        self.db.flush()
        own_contract = self.c
        other_vehicle = ff.Vehicle(tenant_id=other.id, placa="OUT0123")
        other_contract = ff.Contract(tenant_id=other.id, vehicle=other_vehicle)
        settlement = ff.OwnerSettlement(
            tenant_id=self.t, investor_id=1, week=date(2026, 5, 25),
            snapshot="[]", total=180, created_at=datetime(2026, 6, 1), created_by=1,
        )
        self.db.add_all([other_vehicle, other_contract, settlement])
        self.db.flush()

        def payment(contract, due, amount, received, status="PAGO"):
            self.db.add(ff.BillingAudit(
                tenant_id=contract.tenant_id, contract_id=contract.id,
                billing_date=due, paid_at=received, payment_status=status,
                total_amount=amount, body="teste",
            ))

        due = date(2026, 5, 29)
        payment(own_contract, due, 100, datetime(2026, 5, 30))
        payment(own_contract, due, 120, datetime(2026, 6, 1))
        payment(own_contract, date(2026, 6, 5), 45, None)
        payment(own_contract, date(2026, 6, 12), 500, None, "PENDENTE")
        payment(other_contract, due, 900, datetime(2026, 6, 1))
        self.db.add_all([
            ff.OwnerSettlementPayment(
                tenant_id=self.t, settlement_id=settlement.id, amount=30,
                paid_at=datetime(2026, 6, 1), created_by=1, nonce="repasse-teste",
            ),
            ff.OwnerSettlementPayment(
                tenant_id=other.id, settlement_id=settlement.id, amount=300,
                paid_at=datetime(2026, 6, 1), created_by=1, nonce="repasse-inconsistente",
            ),
            ff.Maintenance(
                tenant_id=self.t, vehicle_id=self.v.id, data="2026-06-01",
                custo=20, status="Concluída", responsabilidade_financeira="locadora",
            ),
            ff.Maintenance(
                tenant_id=self.t, vehicle_id=self.v.id, data="2026-06-01",
                custo=60, status="Ativa", responsabilidade_financeira="locadora",
            ),
            ff.Maintenance(
                tenant_id=self.t, vehicle_id=self.v.id, data="2026-06-01",
                custo=200, status="Concluída", responsabilidade_financeira="proprietario",
            ),
        ])
        self.db.commit()

        period = (date(2026, 6, 1), date(2026, 6, 30))
        cash = ff.resumo_caixa_locadora(self.t, *period)
        expected = {"entradas": 120, "repasses": 30, "saldo": 90, "manutencao": 20, "sem_data": 1}
        self.assertEqual({key: cash[key] for key in expected}, expected)
        self.assertEqual(cash["meses"], [{"label": "06/2026", "entradas": 120, "repasses": 30}])
        other_cash = ff.resumo_caixa_locadora(other.id, *period)
        self.assertEqual((other_cash["entradas"], other_cash["repasses"], other_cash["manutencao"]), (900, 0, 0))
        may = (date(2026, 5, 1), date(2026, 5, 31))
        self.assertEqual(ff.resumo_caixa_locadora(self.t, *may)["entradas"], 0)
        self.assertEqual(ff.resumo_financeiro_locadora(self.t, *may)["totals"]["receita_paga"], 120)

        self.assertEqual(ff.app.test_client().get("/financeiro-locadora").status_code, 302)
        client = self.client()
        with ff.app.app_context():
            response = client.get("/financeiro-locadora?inicio=2026-06-01&fim=2026-06-30")
            self.assertEqual(response.status_code, 200)
            self.assertIn("Saldo após repasses", response.get_data(as_text=True))
            self.assertIn("R$ 90,00", response.get_data(as_text=True))
            history = client.get("/financeiro-locadora?visao=competencia&inicio=2026-05-01&fim=2026-05-31")
            self.assertEqual(history.status_code, 200)
            self.assertIn("Financeiro por competência", history.get_data(as_text=True))

        with ff.app.app_context(), patch.object(ff, "agora_sao_paulo_naive", return_value=datetime(2026, 6, 15)):
            dashboard = client.get("/")
            self.assertEqual(dashboard.status_code, 200)
            html = dashboard.get_data(as_text=True)
            self.assertIn("Receitas recebidas de locação", html)
            self.assertIn('href="#ffReceita"', html)
            self.assertEqual(html.count('class="ff-receita-linha"'), 6)
            self.assertIn("<dt>06/2026</dt>", html)
            self.assertIn("<strong>R$ 120,00</strong>", html)
            self.assertNotIn("<strong>R$ 900,00</strong>", html)
            self.assertIn("/financeiro-locadora?inicio=2026-01-01&amp;fim=2026-06-15", html)

        with ff.app.app_context(), patch.object(ff, "agora_sao_paulo_naive", return_value=datetime(2027, 1, 10)):
            empty = client.get("/").get_data(as_text=True)
            self.assertIn("Nenhum recebimento de locação", empty)
            self.assertEqual(empty.count('class="ff-receita-linha"'), 6)
            self.assertEqual(empty.count("<strong>R$ 0,00</strong>"), 6)
            self.assertIn('<dt>08/2026</dt>', empty)
            self.assertIn('<dt>01/2027</dt>', empty)
            self.assertIn("/financeiro-locadora?inicio=2026-08-01&amp;fim=2027-01-10", empty)

    def test_owner_history_uses_civil_contract_date_and_correct_event_offsets(self):
        investor = ff.Investor(tenant_id=self.t, nome="Proprietário teste")
        other = ff.Tenant(nome="Outra locadora")
        self.db.add_all([investor, other])
        self.db.flush()
        foreign_vehicle = ff.Vehicle(tenant_id=other.id, placa="OUT0001")
        self.v.investor_id = investor.id
        self.c.data_inicio = "2026-12-21"
        access = ff.InvestorAccess(
            tenant_id=self.t, investor_id=investor.id,
            email="historico-teste@example.invalid", senha=ff.generate_password_hash("senha-de-teste"), ativo=True,
        )
        self.db.add_all([access, foreign_vehicle])
        for minute, description in ((9, "Reserva teste"), (13, "Ativação teste")):
            self.db.add(ff.VehicleEvent(
                tenant_id=self.t, vehicle_id=self.v.id, contract_id=self.c.id,
                evento="STATUS_ALTERADO", descricao=description,
                criado_em=datetime(2026, 12, 21, 17, minute),
            ))
        self.db.commit()
        portal = ff.app.test_client()
        origin = "https://localhost"
        login = portal.post("/portal-proprietario/entrar", base_url=origin, data={"email": access.email, "senha": "senha-de-teste"})
        self.assertEqual(login.location, "/portal-proprietario")
        url = f"/portal-proprietario/veiculos/{self.v.id}/historico"
        for suffix in ("", "/imprimir"):
            page = portal.get(url + suffix, base_url=origin)
            self.assertEqual(page.status_code, 200)
            self.assertIn("21/12/2026 17:09", page.text)
            self.assertIn("21/12/2026 17:13", page.text)
            self.assertNotIn("20/12/2026 21:00", page.text)
            self.assertGreater(page.text.index("Reserva teste"), page.text.index("Ativação teste"))
        history = portal.get(url, base_url=origin)
        self.assertIn('data-tipo="Contrato" data-data="2026-12-21"', history.text)
        self.assertIn(f'href="{url}/imprimir">Imprimir ou baixar PDF', history.text)
        tenant = self.db.get(ff.Tenant, self.t)
        for timezone_name in ("America/Sao_Paulo", "America/Manaus"):
            with self.subTest(timezone_name=timezone_name):
                tenant.timezone_name = timezone_name
                self.db.commit()
                zone = ff.ZoneInfo(timezone_name)
                before = datetime.now(zone)
                printed = portal.get(url + "/imprimir", base_url=origin)
                after = datetime.now(zone)
                expected = [f"Gerado em {instant:%d/%m/%Y %H:%M}" for instant in (before, after)]
                self.assertTrue(any(text in printed.text for text in expected))
                self.assertIn(f'href="{url}">Voltar ao histórico', printed.text)
                self.assertIn(f'href="{url}/imprimir?formato=pdf">Baixar PDF', printed.text)
                before = datetime.now(zone)
                pdf = portal.get(url + "/imprimir?formato=pdf", base_url=origin)
                after = datetime.now(zone)
                self.assertEqual(pdf.status_code, 200)
                self.assertEqual(pdf.mimetype, "application/pdf")
                self.assertIn("attachment; filename=historico-ABC1234.pdf", pdf.headers["Content-Disposition"])
                self.assertIn("no-store", pdf.headers["Cache-Control"])
                text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf.data)).pages)
                self.assertIn("Histórico do veículo ABC1234", text)
                self.assertIn("21/12/2026", text)
                self.assertIn("Reserva teste", text)
                self.assertTrue(any(f"Gerado em {instant:%d/%m/%Y %H:%M}" in text for instant in (before, after)))
        self.assertEqual(portal.get(f"/portal-proprietario/veiculos/{foreign_vehicle.id}/historico", base_url=origin).status_code, 404)
        foreign_pdf = f"/portal-proprietario/veiculos/{foreign_vehicle.id}/historico/imprimir?formato=pdf"
        self.assertEqual(portal.get(foreign_pdf, base_url=origin).status_code, 404)
        self.assertEqual(ff.app.test_client().get(url + "/imprimir?formato=pdf", base_url=origin).status_code, 302)

    def test_excess_mileage_requires_a_valid_baseline(self):
        client = self.client()
        tenant = self.db.get(ff.Tenant, self.t)
        tenant.cobrar_km_excedente = True
        self.c.limite_km = 1200
        self.c.valor_km_excedente = 1
        self.c.valor_locacao = 700
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        baseline = ff.Odometer(
            tenant_id=self.t, vehicle_id=self.v.id, contract_id=self.c.id,
            km=0, origem="Base da solicitação", data=now - timedelta(days=1),
        )
        current = ff.Odometer(
            tenant_id=self.t, vehicle_id=self.v.id, contract_id=self.c.id,
            km=130302, origem="Motorista via link", data=now,
        )
        self.db.add_all([baseline, current])
        self.db.commit()
        preview = ff.calcular_cobranca_semanal(self.c)
        self.assertTrue(preview["base_km_pendente"])
        self.assertEqual((preview["total"], preview["valor_excesso"], preview["km_periodo"]), (700, 0, None))
        self.assertIn("Base de KM a conferir", client.get("/cobrancas").text)
        baseline.origem = "Atualização manual"
        current.km = 1302
        self.db.commit()
        preview = ff.calcular_cobranca_semanal(self.c)
        self.assertFalse(preview["base_km_pendente"])
        self.assertEqual((preview["total"], preview["valor_excesso"]), (802, 102))
        self.post.assert_not_called()

    def test_excess_mileage_requires_review_after_overwriting_inspection_reading(self):
        client = self.client()
        tenant = self.db.get(ff.Tenant, self.t)
        tenant.cobrar_km_excedente = True
        other = ff.Tenant(nome="Outra locadora")
        self.db.add(other)
        self.db.flush()
        self.c.limite_km = 1500
        self.c.valor_km_excedente = 1
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        inspection = ff.Inspection(
            tenant_id=self.t, vehicle_id=self.v.id, driver_id=self.d.id, contract_id=self.c.id,
            token="vistoria-km-base", status="Concluída", km_informada=149000,
            submitted_at=now - timedelta(days=2),
        )
        self.db.add(inspection)
        self.db.flush()
        baseline = ff.Odometer(
            tenant_id=self.t, vehicle_id=self.v.id, contract_id=self.c.id,
            km=136971, origem="Base da solicitação", data=now - timedelta(days=3),
        )
        latest = ff.Odometer(
            tenant_id=self.t, vehicle_id=self.v.id, contract_id=self.c.id,
            inspection_id=inspection.id, km=149050, origem="Motorista via link", data=now,
        )
        self.db.add_all([baseline, latest])
        self.db.commit()

        self.assertIn("Base de KM a conferir", client.get("/cobrancas").text)
        preview = ff.calcular_cobranca_semanal(self.c)
        self.assertTrue(preview["base_km_pendente"])
        self.assertEqual((preview["total"], preview["valor_excesso_teorico"], preview["km_periodo"]), (800, 0, None))
        self.post.assert_not_called()
        _, audit, _, error = ff.gerar_e_enviar_cobranca(self.c)
        self.assertIsNone(error)
        self.assertEqual((audit.total_amount, audit.excess_amount, audit.km_period), (800, 0, None))
        self.assertEqual((baseline.km, inspection.km_informada, latest.km), (136971, 149000, 149050))

        inspection.tenant_id = other.id
        self.db.commit()
        self.assertFalse(ff.calcular_cobranca_semanal(self.c)["base_km_pendente"])
        inspection.tenant_id = self.t
        baseline.origem = "Atualização manual"
        baseline.km = 149000
        self.db.commit()
        preview = ff.calcular_cobranca_semanal(self.c)
        self.assertFalse(preview["base_km_pendente"])
        self.assertEqual((preview["km_periodo"], preview["total"]), (50, 800))

    def test_financeiro_a_receber_separates_due_dates_and_deduplicates(self):
        other = ff.Tenant(nome="Outra locadora")
        self.db.add(other)
        self.db.flush()
        other_vehicle = ff.Vehicle(tenant_id=other.id, placa="OUT0456")
        other_contract = ff.Contract(
            tenant_id=other.id, status="Ativo", vehicle=other_vehicle, dia_vencimento="sexta-feira",
        )
        canceled = ff.Contract(tenant_id=self.t, status="Cancelado", vehicle=self.v)
        without_due = ff.Contract(tenant_id=self.t, status="Encerrado", vehicle=self.v)
        monthly = ff.Contract(
            tenant_id=self.t, status="Ativo", vehicle=self.v, periodicidade="Mensal",
        )
        self.db.add_all([other_vehicle, other_contract, canceled, without_due, monthly])
        self.db.flush()

        def audit(contract, day, amount, status="PENDENTE"):
            self.db.add(ff.BillingAudit(
                tenant_id=contract.tenant_id, contract_id=contract.id,
                billing_date=date(2026, 6, day), total_amount=amount,
                payment_status=status, body="teste",
            ))

        audit(self.c, 1, 400, "PAGO")
        audit(self.c, 3, 400)  # A baixa da mesma semana prevalece.
        audit(self.c, 8, 75)
        audit(self.c, 10, 80, "COMPROVANTE_RECEBIDO")
        audit(self.c, 12, 90)  # O comprovante da competência prevalece.
        audit(self.c, 15, 120)  # Quarta de vencimento = 17 de junho.
        audit(self.c, 22, 100)
        audit(self.c, 24, 110)  # Duplicata pendente mais recente.
        audit(other_contract, 15, 1000)
        audit(canceled, 15, 888)
        audit(without_due, 15, 15)
        audit(monthly, 15, 10)
        audit(monthly, 30, 25)
        self.db.commit()

        position = ff._valores_a_receber_locadora(self.t, date(2026, 6, 17))
        self.assertEqual(position, {
            "total": 360, "vencido": 90, "a_vencer": 255, "sem_vencimento": 15, "em_analise": 80,
        })
        self.assertEqual(ff._valores_a_receber_locadora(other.id, date(2026, 6, 17))["total"], 1000)
        client = self.client()
        with ff.app.app_context():
            body = client.get("/financeiro-locadora?inicio=2026-05-01&fim=2026-05-31").get_data(as_text=True)
            self.assertIn("Valores a receber", body)
            self.assertIn("R$ 360,00", body)
            self.assertIn("R$ 80,00 têm comprovante", body)
            self.assertNotIn("R$ 1.000,00", body)

    def test_public_signup_can_be_paused_and_reopened(self):
        visitor = ff.app.test_client()
        signup = {
            "nome": "Novo usuário",
            "empresa": "Nova locadora",
            "email": "cadastro-teste@example.invalid",
            "senha": "senha-de-cadastro-teste",
        }
        original_tenants = ff.Tenant.query.count()
        for path in ("/entrar", "/conheca"):
            self.assertNotIn(b'href="/criar-conta"', visitor.get(path).data)
        self.assertEqual(visitor.get("/criar-conta").status_code, 403)
        self.assertEqual(visitor.post("/criar-conta", data=signup).status_code, 403)
        self.assertEqual(ff.Tenant.query.count(), original_tenants)
        self.assertIsNone(ff.User.query.filter_by(email=signup["email"]).first())

        existing = self.client()
        with ff.app.app_context():
            self.assertEqual(existing.get("/configuracoes").status_code, 200)
        with patch.dict(ff.app.config, {"FROTA_FACIL_CADASTRO_PUBLICO": True}):
            with ff.app.app_context():
                self.assertIn(b'href="/criar-conta"', visitor.get("/entrar").data)
                self.assertEqual(visitor.get("/criar-conta").status_code, 200)
                self.assertEqual(visitor.post("/criar-conta", data=signup).status_code, 302)
            self.assertEqual(ff.Tenant.query.count(), original_tenants + 1)
            self.assertIsNotNone(ff.User.query.filter_by(email=signup["email"]).first())

    def test_tenant_password_change_and_session_revocation(self):
        def request(client, method, path, **kwargs):
            # The shared fixture keeps an application context open for database setup.
            with ff.app.app_context():
                return client.open(path, method=method, **kwargs)

        initial = "senha-teste-inicial"
        updated = "nova-senha-de-teste"
        email = f"t{self.t}@example.invalid"
        active = self.client()
        secondary = ff.app.test_client()
        legacy = ff.app.test_client()
        user = ff.User.query.filter_by(email=email).one()
        other_tenant = ff.Tenant(nome="Outra locadora")
        self.db.add(other_tenant)
        self.db.flush()
        other_user = ff.User(
            tenant_id=other_tenant.id, nome="Outro", email="outro-access@example.invalid",
            senha=user.senha,
        )
        self.db.add(other_user)
        self.db.commit()
        other = ff.app.test_client()

        self.assertEqual(request(secondary, "POST", "/entrar", data={"email": email, "senha": initial}).status_code, 302)
        self.assertEqual(request(other, "POST", "/entrar", data={"email": other_user.email, "senha": initial}).status_code, 302)
        with legacy.session_transaction() as session:
            session["_user_id"] = str(user.id)
        self.assertEqual(request(legacy, "GET", "/configuracoes").status_code, 302)
        self.assertEqual(request(secondary, "GET", "/configuracoes").status_code, 200)
        self.assertEqual(request(active, "GET", "/configuracoes/senha").status_code, 200)
        with active.session_transaction() as session:
            csrf = session["senha_csrf"]
        form = {"atual": initial, "nova": updated, "confirmacao": updated}
        self.assertEqual(request(active, "POST", "/configuracoes/senha", data=form).status_code, 403)
        response = request(active, "POST", "/configuracoes/senha", data={**form, "atual": "errada", "csrf": csrf})
        self.assertTrue(response.location.endswith("/configuracoes/senha"))
        self.assertEqual(request(secondary, "GET", "/configuracoes").status_code, 200)

        response = request(active, "POST", "/configuracoes/senha", data={**form, "csrf": csrf})
        self.assertTrue(response.location.endswith("/configuracoes"))
        self.assertEqual(request(active, "GET", "/configuracoes").status_code, 200)
        self.assertEqual(request(secondary, "GET", "/configuracoes").status_code, 302)
        self.assertEqual(request(other, "GET", "/configuracoes").status_code, 200)
        fresh = ff.app.test_client()
        self.assertEqual(request(fresh, "POST", "/entrar", data={"email": email, "senha": initial}).status_code, 200)
        self.assertEqual(request(fresh, "POST", "/entrar", data={"email": email, "senha": updated}).status_code, 302)

        user.senha = None
        self.db.commit()
        self.assertEqual(request(active, "GET", "/configuracoes").status_code, 302)
        self.assertEqual(request(fresh, "GET", "/configuracoes").status_code, 302)
        self.assertEqual(request(fresh, "POST", "/entrar", data={"email": email, "senha": updated}).status_code, 200)
        self.assertEqual(request(other, "GET", "/configuracoes").status_code, 200)

    def test_manual_km_and_tenant_isolation(self):
        client = self.client()
        other = ff.Tenant(nome="Outra")
        self.db.add(other)
        self.db.flush()
        v = ff.Vehicle(tenant_id=other.id, placa="OUT0001")
        d = ff.Driver(tenant_id=other.id, nome="Outro", telefone="11999990002")
        self.db.add_all([v, d])
        self.db.commit()
        os.environ["FF_WA_TENANTS"] += f",{other.id}"
        self.assertEqual(client.post(f"/veiculos/{v.id}/solicitar-km").status_code, 404)
        for _ in range(2):
            self.assertEqual(client.post(f"/veiculos/{self.v.id}/solicitar-km").status_code, 302)
        req = ff.MileageRequest.query.filter_by(tenant_id=self.t).one()
        self.assertEqual(ff._push_km_latest(self.t, self.d.id), req.id)
        self.assertIsNone(ff._push_km_latest(other.id, self.d.id))
        self.assertEqual(ff.MessageQueue.query.filter_by(tenant_id=other.id).count(), 0)
        self.assertEqual(self.post.call_count, 1)
        self.check_payload("solicitacao_km", ["Ana", "Carro", "ABC1234", ORIGIN + "/km/" + req.token])
        self.assertTrue(ff.enviar_acesso_portal_motorista_whatsapp(d)[0])
        self.assertEqual(self.post.call_args.kwargs["json"]["to"], "5511999990002")
        row = ff.MessageQueue.query.filter_by(tenant_id=other.id).one()
        token = json.loads(row.template_parameters)[2].split("/")[-1]
        self.assertEqual(
            ff._driver_activation_serializer().loads(token), dict(tenant_id=other.id, driver_id=d.id)
        )

    def test_mileage_page_submission(self):
        client = self.client()
        other = ff.Tenant(nome="Outra")
        self.db.add(other)
        self.db.flush()
        foreign_vehicle = ff.Vehicle(tenant_id=other.id, placa="OUT0001")
        foreign_driver = ff.Driver(tenant_id=other.id, nome="Condutor de outra locadora")
        unlinked_vehicle = ff.Vehicle(tenant_id=self.t, placa="SEM0001")
        self.db.add_all([foreign_vehicle, foreign_driver, unlinked_vehicle])
        self.db.commit()

        page = client.get("/quilometragens")
        self.assertEqual(page.status_code, 200)
        self.assertIn('action="/quilometragens/solicitar-km"', page.text)
        self.assertIn("ABC1234", page.text)
        self.assertNotIn("OUT0001", page.text)
        self.assertNotIn(foreign_driver.nome, page.text)

        route = "/quilometragens/solicitar-km"
        response = client.post(route, data={"vehicle_id": foreign_vehicle.id})
        self.assertEqual(response.status_code, 404)
        response = client.post(
            route, data={"vehicle_id": unlinked_vehicle.id, "driver_id": foreign_driver.id}
        )
        self.assertEqual(response.location, "/quilometragens")
        self.post.assert_not_called()

        response = client.post(route, data={"vehicle_id": self.v.id})
        self.assertEqual(response.location, "/quilometragens")
        request = ff.MileageRequest.query.filter_by(tenant_id=self.t, vehicle_id=self.v.id).one()
        self.check_payload("solicitacao_km", ["Ana", "Carro", "ABC1234", ORIGIN + "/km/" + request.token])

        response = client.post(
            route, data={"vehicle_id": unlinked_vehicle.id, "driver_id": self.d.id}
        )
        self.assertEqual(response.location, "/quilometragens")
        self.assertEqual(self.post.call_count, 2)

    def test_portal_links_from_contact_lists(self):
        client = self.client()
        owner = ff.Investor(tenant_id=self.t, nome="Bruno", telefone="11999990001")
        driver_access = ff.DriverAccess(
            tenant_id=self.t, driver_id=self.d.id, email="ana@example.invalid",
            senha="test-hash", ativo=True,
        )
        other = ff.Tenant(nome="Outra")
        self.db.add_all([owner, driver_access, other])
        self.db.flush()
        foreign_owner = ff.Investor(tenant_id=other.id, nome="Outra pessoa", telefone="11999990002")
        self.db.add(foreign_owner)
        self.db.commit()

        driver_url = f"/motoristas/{self.d.id}/portal/whatsapp"
        owner_url = f"/investidores/{owner.id}/acesso/whatsapp"
        for page_url, action, caption in (
            ("/motoristas?q=Ana", driver_url, "Reenviar link do portal"),
            ("/investidores?q=Bruno", owner_url, "Enviar acesso ao portal"),
        ):
            page = client.get(page_url)
            self.assertEqual(page.status_code, 200)
            self.assertIn(action, page.text)
            self.assertIn(caption, page.text)

        for send_url, name, number, page_url, template in (
            (driver_url, "Ana", "5511999990000", "/motoristas", "acesso_portal_motorista"),
            (owner_url, "Bruno", "5511999990001", "/investidores", "portal_proprietario"),
        ):
            sent_before = self.post.call_count
            confirmation = client.get(send_url, query_string={"q": name})
            self.assertEqual(confirmation.status_code, 200)
            self.assertIn(name, confirmation.text)
            self.assertIn(number, confirmation.text)
            self.assertEqual(self.post.call_count, sent_before)
            wrong = client.post(send_url, data={"origem": "lista", "telefone_confirmado": "0", "q": name})
            self.assertTrue(wrong.location.startswith(send_url))
            self.assertEqual(self.post.call_count, sent_before)
            sent = client.post(
                send_url, data={"origem": "lista", "telefone_confirmado": number, "q": name}
            )
            self.assertEqual(sent.location, f"{page_url}?q={name}")
            payload = self.post.call_args.kwargs["json"]
            self.assertEqual(payload["to"], number)
            self.assertEqual(payload["template"]["name"], template)
            self.assertEqual(self.post.call_count, sent_before + 1)

        self.assertEqual(client.get(f"/investidores/{foreign_owner.id}/acesso/whatsapp").status_code, 404)
        self.assertEqual(client.post(driver_url).location, "/motoristas/portal-acessos")
        self.assertEqual(client.post(owner_url).location, f"/investidores/{owner.id}/acesso")

    def test_public_product_assistant(self):
        os.environ.update(
            OPENAI_API_KEY="test", FF_DEMO_WHATSAPP="11999990000",
            FF_PUBLIC_HELP_DAILY_LIMIT="1",
        )
        self.db.query(ff.SystemSetting).filter(ff.SystemSetting.key.like("public_help_calls:%")).delete()
        self.db.commit()
        client = ff.app.test_client()
        page = client.get("/conheca")
        self.assertEqual(page.status_code, 200)
        self.assertIn("private, no-store", page.headers["Cache-Control"])
        self.assertIn("https://wa.me/5511999990000", page.text)
        self.assertIn('href="/conheca"', client.get("/entrar").text)
        self.assertEqual(client.get("/ajuda/assistente").status_code, 302)
        with client.session_transaction() as browser_session:
            csrf = browser_session["public_help_csrf"]

        self.assertEqual(client.post("/conheca", data={"pergunta": "KM"}).status_code, 400)
        unrelated = client.post("/conheca", data={"csrf_token": csrf, "pergunta": "Abacaxi extraterrestre"})
        self.assertIn("Não encontrei", unrelated.text)
        self.post.assert_not_called()

        self.post.return_value.status_code = 200
        self.post.return_value.json.return_value = {
            "output": [{"content": [{"type": "output_text", "text": "Envie um link ao motorista. <script>"}]}],
        }
        payload = {"csrf_token": csrf, "pergunta": "KM"}
        answer = client.post("/conheca", data=payload)
        self.assertEqual(answer.status_code, 200)
        self.assertIn("Envie um link ao motorista. &lt;script&gt;", answer.text)
        request_json = self.post.call_args.kwargs["json"]
        context = request_json["input"][0]["content"][0]["text"]
        self.assertIn("[QUILOMETRAGEM]", context)
        self.assertNotIn("VAPID_PRIVATE_KEY", context)
        self.assertNotIn("MODO DE MANUTENÇÃO", context)
        self.assertFalse(request_json["store"])

        self.assertEqual(client.post("/conheca", data=payload).status_code, 429)
        self.post.assert_called_once()
        counter = ff.SystemSetting.query.filter(ff.SystemSetting.key.like("public_help_calls:%")).one()
        self.assertEqual(counter.value, "1")
        os.environ["FF_PUBLIC_HELP_DAILY_LIMIT"] = "2"
        self.assertEqual(client.post("/conheca", data=payload).status_code, 200)
        self.db.refresh(counter)
        self.assertEqual(counter.value, "2")
        self.assertEqual(client.post("/conheca", data=payload).status_code, 429)
        self.assertEqual(self.post.call_count, 2)
        self.db.query(ff.SystemSetting).filter(ff.SystemSetting.key.like("public_help_calls:%")).delete()
        self.db.commit()

    def test_vehicle_registration_help_uses_current_labels(self):
        question = "como cadastro um veiculo"
        for context in (ff._public_help_context(question), ff._help_context(question)):
            for label in ("Cadastro automático por CRLV-e", "Extrair dados", "Conferir CRLV-e",
                          "Confirmar cadastro", "Novo veículo", "Salvar veículo"):
                self.assertIn(label, context)
            self.assertNotIn("Criar cadastro", context)
            self.assertIn("A placa é obrigatória", context)
            self.assertIn("fica à esquerda e usa leitura por OCR", context)
            self.assertIn("À direita, a seção Novo veículo", context)

    def test_public_help_for_importing_a_filled_contract_template(self):
        question = "como gerar um modelo de contrato a partir de um contrato preenchido"
        public_context = ff._public_help_context(question)
        self.assertEqual(public_context.split("\n\n")[1].splitlines()[0], "[MODELOS DE CONTRATO]")
        for context in (public_context, ff._help_context(question)):
            for expected in ("Novo modelo / Upload", "DOCX ou PDF", "Arquivo do contrato preenchido",
                             "Analisar e preparar contrato", "Salvar modelo"):
                self.assertIn(expected, context)
        self.assertNotIn("[MODO DE MANUTENÇÃO]", public_context)
        standard_contract = ff._public_help_context("Como gerar contrato para um motorista e um veículo?")
        self.assertEqual(standard_contract.split("\n\n")[1].splitlines()[0], "[CONTRATOS]")

    def test_help_distinguishes_mileage_request_and_excess_billing(self):
        for context_for in (ff._public_help_context, ff._help_context):
            for question in (
                "como funciona o envio de km por whatsapp",
                "Como solicitar quilometragem ao motorista?",
                "Como automatizar o envio de lembrete de KM?",
            ):
                context = context_for(question)
                self.assertIn("[QUILOMETRAGEM]", context)
                self.assertIn("Quilometragens > Solicitar KM", context)
                self.assertIn("Tirar foto do painel", context)
                self.assertNotIn("[COBRANÇAS]", context)
                self.assertNotIn("Enviar lembrete", context)
            billing = context_for("Como enviar cobrança de KM excedente pelo WhatsApp?")
            self.assertIn("[COBRANÇAS]", billing)
            self.assertIn("Cobrar KM excedente", billing)

    def test_help_routes_questions_to_one_documented_topic(self):
        public_cases = {
            "Como cadastro um veículo?": "VEÍCULOS",
            "Onde cadastrar um novo carro?": "VEÍCULOS",
            "Como importar a CNH de um motorista?": "MOTORISTAS",
            "Como atualizar CRLV em lote?": "CRLV EM LOTE",
            "Como criar um modelo de contrato a partir de um PDF preenchido?": "MODELOS DE CONTRATO",
            "Como gerar contrato para um motorista e um veículo?": "CONTRATOS",
            "Como gerar uma vistoria e mandar o link para o motorista?": "VISTORIA GUIADA",
            "Como comparar avarias entre vistorias?": "IA NA VISTORIA",
            "Como agendar uma manutenção?": "MANUTENÇÕES",
            "Como o motorista manda o comprovante de pagamento?": "COMPROVANTE DE PAGAMENTO",
            "Como enviar acesso ao portal do proprietário?": "ACESSO AO PORTAL DO PROPRIETÁRIO",
            "Como enviar acesso ao portal do motorista?": "PORTAL DO MOTORISTA",
            "O que o proprietário vê no portal?": "O QUE O PROPRIETÁRIO VÊ",
            "Como usar o WhatsApp central?": "WHATSAPP",
            "Como configurar cobrança automática?": "AUTOMAÇÃO DE COBRANÇA",
            "A cobrança semanal sempre vence na segunda-feira?": "COBRANÇAS",
            "Como funciona o ROI e o ponto de equilíbrio?": "ROI INTELIGENTE",
            "Como exportar o CSV dos repasses semanais?": "REPASSES SEMANAIS E DATAVIZ",
        }
        for question, expected in public_cases.items():
            with self.subTest(question=question):
                for context_for in (ff._public_help_context, ff._help_context):
                    headings = [
                        line for line in context_for(question).splitlines() if line.startswith("[")
                    ]
                    self.assertEqual(headings, [f"[{expected}]"])

        for question, expected in {
            "Como confirmar pagamento da cobrança?": "DAR BAIXA EM COBRANÇA",
            "Como reabrir cobrança paga por engano?": "REABRIR COBRANÇA",
            "Como abrir um chamado de suporte?": "SUPORTE",
        }.items():
            with self.subTest(question=question):
                self.assertIn(f"[{expected}]", ff._help_context(question))
                self.assertEqual(ff._public_help_context(question), "")

        for question in ("Como enviar?", "Qual o limite?", "Como criar algo que voa?"):
            with self.subTest(question=question):
                self.assertEqual(ff._public_help_context(question), "")
                self.assertEqual(ff._help_context(question), "")

    def test_settlement_calendar_transition_and_payments(self):
        client = self.client()
        other = ff.Tenant(nome="Outra locadora")
        investor = ff.Investor(tenant_id=self.t, nome="Proprietário do teste")
        self.db.add_all([other, investor])
        self.db.flush()
        self.v.investor_id = investor.id
        self.db.add(ff.InvestorVehicleRule(
            tenant_id=self.t, investor_id=investor.id, vehicle_id=self.v.id,
            percentual_proprietario=80, percentual_locadora=20, vigencia_inicio=date(2026, 12, 1),
        ))
        self.db.commit()
        settings_url = "/configuracoes/repasses"
        clock = self.enterContext(patch.object(ff, "agora_sao_paulo_naive", return_value=datetime(2026, 12, 16, 9)))
        self.assertEqual(client.get(settings_url).status_code, 200)
        with client.session_transaction() as browser_session:
            csrf = browser_session["settlement_csrf"]
        self.assertEqual(client.post(settings_url, data={"start_weekday": 3}).status_code, 403)
        self.assertEqual(client.post(settings_url, data={
            "csrf": csrf, "start_weekday": 3, "payment_weekday": 8,
        }).status_code, 400)
        for start_day in (2, 3):
            response = client.post(settings_url, data={
                "csrf": csrf, "start_weekday": start_day, "payment_weekday": 5,
            })
            self.assertEqual(response.status_code, 302)
        schedules = ff._settlement_calendars(self.t)
        self.assertEqual(len(schedules), 1)
        self.assertEqual(schedules[0].effective_on, date(2026, 12, 21))
        self.assertEqual(ff._settlement_calendars(other.id), [])

        legacy = ff.settlement_period(date(2026, 12, 20), schedules)
        self.assertEqual((legacy.start, legacy.end, legacy.payment_on),
                         (date(2026, 12, 14), date(2026, 12, 21), None))
        bridge = ff.settlement_period(date(2026, 12, 23), schedules)
        self.assertEqual((bridge.start, bridge.end, bridge.payment_on),
                         (date(2026, 12, 21), date(2026, 12, 24), date(2026, 12, 26)))
        regular = ff.settlement_period(date(2026, 12, 25), schedules)
        self.assertEqual((regular.start, regular.end, regular.payment_on),
                         (date(2026, 12, 24), date(2026, 12, 31), date(2027, 1, 2)))
        for bill_day, paid_day, amount in ((16, 23, 100), (23, 24, 200)):
            self.db.add(ff.BillingAudit(
                tenant_id=self.t, contract_id=self.c.id, billing_date=date(2026, 12, bill_day),
                paid_at=datetime(2026, 12, paid_day, 0), payment_status="PAGO",
                base_amount=amount, total_amount=amount, body="teste",
            ))
        self.db.commit()
        clock.return_value = datetime(2026, 12, 23, 10)
        close = {"csrf": csrf, "action": "close", "week": "2026-12-21", "investor": investor.id}
        self.assertEqual(client.post("/repasses", data=close).status_code, 409)
        clock.return_value = datetime(2026, 12, 24, 10)
        page = client.get("/repasses?week=2026-12-23")
        self.assertEqual(page.status_code, 200)
        self.assertIn("21/12/2026 a 23/12/2026", page.text)
        self.assertIn('name="week" value="2026-12-23"', page.text)
        self.assertIn('data-week="2026-12-23"', page.text)
        self.assertIn('name="week" value="2026-12-21"', page.text)
        self.assertIn("Pagamento previsto em 26/12/2026", page.text)
        self.assertEqual(client.post("/repasses", data=close).status_code, 302)
        record = ff.OwnerSettlement.query.filter_by(tenant_id=self.t, investor_id=investor.id).one()
        self.assertEqual(record.total, 80)
        self.assertEqual(client.post("/repasses", data=close).status_code, 409)
        self.assertEqual(ff._settlement_preview(self.t, investor.id, regular)[3], 160)
        self.c.data_inicio = "2026-12-01"
        self.c.dia_vencimento = "domingo"
        self.db.commit()
        self.assertEqual(ff._settlement_forecast(self.t, investor.id, bridge)[3], 0)
        self.assertEqual(ff._settlement_forecast(self.t, investor.id, regular)[3], 640)
        clock.return_value = datetime(2026, 12, 29, 10)
        response = client.post("/repasses", data={
            "csrf": csrf, "action": "pay", "week": "2026-12-21",
            "settlement": record.id, "nonce": "1" * 32, "amount": "30",
        })
        self.assertEqual(response.status_code, 302)
        payment = ff.OwnerSettlementPayment.query.filter_by(settlement_id=record.id).one()
        self.assertEqual(payment.amount, 30)
        self.assertEqual(payment.paid_at.date(), date(2026, 12, 29))
        self.assertEqual(self.db.get(ff.OwnerSettlement, record.id).total, 80)

    def test_settlement_can_close_selected_vehicles_and_pay_by_plate(self):
        client = self.client()
        investor = ff.Investor(tenant_id=self.t, nome="Proprietário do teste")
        other = ff.Tenant(nome="Outra locadora")
        self.db.add_all([investor, other])
        self.db.flush()
        self.v.investor_id = investor.id
        second = ff.Vehicle(tenant_id=self.t, investor_id=investor.id, placa="DEF1234")
        unpaid = ff.Vehicle(tenant_id=self.t, investor_id=investor.id, placa="GHI1234")
        foreign = ff.Vehicle(tenant_id=other.id, placa="OUT1234")
        self.db.add_all([second, unpaid, foreign])
        self.db.flush()
        second_contract = ff.Contract(tenant_id=self.t, vehicle=second, driver=self.d, status="Ativo")
        unpaid_contract = ff.Contract(tenant_id=self.t, vehicle=unpaid, driver=self.d, status="Ativo")
        self.db.add_all([second_contract, unpaid_contract])
        self.db.flush()
        for vehicle in (self.v, second, unpaid):
            self.db.add(ff.InvestorVehicleRule(
                tenant_id=self.t, investor_id=investor.id, vehicle_id=vehicle.id,
                percentual_proprietario=80, percentual_locadora=20, vigencia_inicio=date(2026, 12, 1),
            ))
        for contract, amount, status in ((self.c, 100, "PAGO"), (second_contract, 200, "PAGO"),
                                         (unpaid_contract, 300, "PENDENTE")):
            self.db.add(ff.BillingAudit(
                tenant_id=self.t, contract_id=contract.id, billing_date=date(2026, 12, 16),
                paid_at=datetime(2026, 12, 17) if status == "PAGO" else None,
                payment_status=status, total_amount=amount, body="teste",
            ))
        self.db.commit()
        self.enterContext(patch.object(ff, "agora_sao_paulo_naive", return_value=datetime(2026, 12, 22, 9)))
        page = client.get("/repasses?week=2026-12-14")
        self.assertEqual(page.status_code, 200)
        self.assertIn(f'name="vehicle_ids" value="{self.v.id}"', page.text)
        self.assertIn(f'name="vehicle_ids" value="{second.id}"', page.text)
        self.assertNotIn(f'name="vehicle_ids" value="{unpaid.id}"', page.text)
        with client.session_transaction() as browser:
            csrf = browser["settlement_csrf"]

        close = {"csrf": csrf, "action": "close", "week": "2026-12-14", "investor": investor.id, "selecao": "1"}
        self.assertEqual(client.post("/repasses", data=close).status_code, 400)
        for vehicle in (unpaid, foreign):
            response = client.post("/repasses", data={**close, "vehicle_ids": [self.v.id, vehicle.id]})
            self.assertEqual(response.status_code, 409)
        self.assertEqual(ff.OwnerSettlement.query.filter_by(tenant_id=self.t).count(), 0)

        self.assertEqual(client.post("/repasses", data={**close, "vehicle_ids": self.v.id}).status_code, 302)
        first = ff.OwnerSettlement.query.filter_by(tenant_id=self.t, investor_id=investor.id).one()
        original = first.snapshot
        self.assertEqual([row["plate"] for row in json.loads(original)], [self.v.placa])
        self.assertEqual(first.total, 80)
        self.assertEqual(client.post("/repasses", data={**close, "vehicle_ids": self.v.id}).status_code, 409)

        pay = {"csrf": csrf, "action": "pay", "week": "2026-12-14", "settlement": first.id,
               "nonce": "a" * 32, "amount": "80", "snapshot_row_index": "0"}
        self.assertEqual(client.post("/repasses", data={**pay, "snapshot_row_index": "-1"}).status_code, 400)
        self.assertEqual(client.post("/repasses", data={**pay, "amount": "81"}).status_code, 400)
        for _ in range(2):
            self.assertEqual(client.post("/repasses", data=pay).status_code, 302)
        self.assertEqual(ff.OwnerSettlementPayment.query.filter_by(settlement_id=first.id).one().snapshot_row_index, 0)

        self.assertEqual(client.post("/repasses", data={**close, "vehicle_ids": second.id}).status_code, 302)
        self.assertEqual(first.snapshot, original)
        self.assertEqual(first.total, 80)
        balances = ff._settlement_balances(first)
        self.assertEqual((balances["total"], balances["paid"], balances["balance"]), (240, 80, 160))
        self.assertEqual(balances["limits"], {0: 0, 1: 160})
        self.assertEqual(ff.OwnerSettlementSource.query.filter_by(settlement_id=first.id).count(), 2)
        self.assertEqual(client.post("/repasses", data={**pay, "nonce": "b" * 32, "amount": "1"}).status_code, 400)
        response = client.get("/repasses?week=2026-12-14")
        self.assertIn("R$ 80,00 · ABC1234", response.text)
        self.assertIn("DEF1234 · até R$ 160,00", response.text)
        self.assertEqual(ff._settlement_history(other.id, investor.id, []), [])

        access = ff.InvestorAccess(tenant_id=self.t, investor_id=investor.id,
                                   email="proprietario-teste@example.invalid", senha="stub", ativo=True)
        self.db.add(access)
        self.db.commit()
        portal = ff.app.test_client()
        with portal.session_transaction() as browser:
            browser["owner_access_id"] = access.id
            browser["owner_investor_id"] = investor.id
            browser["owner_tenant_id"] = self.t
        page = portal.get("/portal-proprietario/repasses")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Devido: R$ 240,00", page.text)
        self.assertIn("R$ 80,00 · ABC1234", page.text)
        self.assertNotIn("GHI1234", page.text)
        self.assertEqual(len(ff.tenant_backup_payload(self.t)["dados"]["owner_settlement_supplement"]), 1)

    def test_config_pages(self):
        client = self.client()
        self.db.add(
            ff.Integration(
                tenant_id=self.t,
                tipo="whatsapp",
                configuracao=json.dumps(
                    dict(
                        access_token="never-render",
                        verify_token="never-render",
                        inspection_template_name="incompativel",
                    )
                ),
            )
        )
        self.db.commit()
        for path in ("/integracoes", "/configuracoes/automacoes"):
            resp = client.get(path)
            self.assertEqual(resp.status_code, 200)
            self.assertNotIn("never-render", resp.text)
            self.assertIn("solicitacao_vistoria_fotos", resp.text)
        self.assertFalse(ff._automation_cfg(self.t)[1].get("automation_enabled"))

    def test_schedule_maintenance(self):
        client = self.client()
        day = ff.agora_sao_paulo_naive().date() + timedelta(days=4)
        response = client.post(
            "/manutencoes",
            data=dict(
                vehicle_id=self.v.id,
                tipo="Freios",
                proxima_data=day.isoformat(),
                proxima_hora="13:20",
                notificar_motorista="1",
                lembrete_um_dia="1",
            ),
        )
        self.assertEqual(response.status_code, 302)
        self.check_payload(
            "manutencao_agendada", ["Ana", "Carro", "ABC1234", "Freios", day.strftime("%d/%m/%Y"), "13:20"]
        )
        row = ff.MessageQueue.query.filter_by(tenant_id=self.t, status="AGENDADA").one()
        self.assertEqual(row.template_name, "lembrete_manutencao")
        self.assertEqual(self.post.call_count, 1)

    def test_queue_inactive_and_active(self):
        tomorrow = ff.agora_sao_paulo_naive().date() + timedelta(days=1)
        for status in ("Cancelada", "Concluída", "Ativa"):
            m = ff.Maintenance(
                tenant_id=self.t,
                vehicle=self.v,
                status=status,
                tipo="Revisão",
                notificar_motorista=True,
                proxima_data=tomorrow.isoformat(),
                proxima_hora="00:00",
                lembrete_um_dia=True,
            )
            self.db.add(m)
            self.db.flush()
            row, _, _ = ff.criar_mensagem_whatsapp(
                tenant_id=self.t,
                driver=self.d,
                body="teste",
                message_type="lembrete_manutencao",
                related_entity="Manutencao",
                related_entity_id=m.id,
                scheduled_at=ff.reminder_datetime(m),
                template_name="lembrete_manutencao",
                template_parameters=ff.maintenance_params(self.d, self.v, m),
            )
            m.notificacao_lembrete_id = row.id
            self.db.commit()
            self.assertEqual(ff.processar_mensagens_agendadas(self.t), 1)
            self.assertEqual(row.status, "ACEITA_META" if status == "Ativa" else "CANCELADA")
        self.assertEqual(self.post.call_count, 1)
        self.check_payload(
            "lembrete_manutencao",
            ["Ana", "Carro", "ABC1234", "Revisão", tomorrow.strftime("%d/%m/%Y"), "00:00"],
        )

    def set_oil(self):
        self.v.controlar_oleo = True
        self.v.ultima_troca_oleo_km = 140100
        self.v.intervalo_oleo_km = 10000
        self.v.km_atual = 150000

    def test_manual_oil(self):
        self.set_oil()
        alert = ff.Alert(
            tenant_id=self.t,
            entidade="Veículo",
            entidade_id=self.v.id,
            source_key=f"oil:{self.v.id}",
            titulo="Troca de óleo",
            mensagem="Alerta",
        )
        self.db.add(alert)
        self.db.commit()
        client = self.client()
        for current, situation in [
            (150000, "faltam apenas 100 km"),
            (150100, "quilometragem prevista atingida"),
            (150125, "quilometragem prevista excedida em 25 km"),
        ]:
            self.v.km_atual = current
            self.db.commit()
            self.assertEqual(client.post(f"/alertas/{alert.id}/whatsapp-motorista").status_code, 302)
            self.check_payload("troca_oleo", ["Ana", "Carro", "ABC1234", str(current), "150100", situation])
        self.assertEqual(self.post.call_count, 3)

    def test_driver_portal_maintenance_respects_current_vehicle_assignment(self):
        self.set_oil()
        self.v.km_atual = 150125
        new_driver = ff.Driver(tenant_id=self.t, nome="Motorista atual")
        other = ff.Tenant(nome="Outra locadora")
        self.db.add_all([new_driver, other])
        self.db.flush()
        replacement = ff.Contract(tenant_id=self.t, vehicle_id=self.v.id, driver_id=new_driver.id, status="Ativo")
        self.db.add_all([
            replacement,
            ff.Maintenance(tenant_id=self.t, vehicle_id=self.v.id, tipo="Revisão Fictícia",
                           status="Ativa", data="2026-12-30"),
            ff.Maintenance(tenant_id=other.id, vehicle_id=self.v.id, tipo="Revisão de outra locadora",
                           status="Ativa", data="2026-12-30"),
        ])
        accounts = [(self.d.id, "anterior@example.invalid"), (new_driver.id, "atual@example.invalid")]
        for driver_id, email in accounts:
            self.db.add(ff.DriverAccess(tenant_id=self.t, driver_id=driver_id, email=email,
                                        senha=ff.generate_password_hash("senha-de-teste"), ativo=True))
        self.db.flush()
        self.v.current_contract_id = replacement.id
        self.v.current_driver_id = new_driver.id
        self.db.commit()

        def portal(email):
            client = ff.app.test_client()
            login = client.post("/portal-motorista/entrar", base_url=ORIGIN,
                                data={"email": email, "senha": "senha-de-teste"})
            self.assertEqual(login.location, "/portal-motorista")
            page = client.get("/portal-motorista", base_url=ORIGIN)
            self.assertEqual(page.status_code, 200)
            return page.text

        old_page = portal(accounts[0][1])
        new_page = portal(accounts[1][1])
        self.assertNotIn("Troca de óleo necessária", old_page)
        self.assertNotIn("Revisão Fictícia", old_page)
        self.assertIn("Troca de óleo necessária", new_page)
        self.assertIn("Revisão Fictícia", new_page)
        self.assertNotIn("Revisão de outra locadora", new_page)
        self.assertEqual(self.c.status, "Ativo")

    def test_oil_and_generic_alert(self):
        clock = self.enterContext(patch.object(ff, "datetime", wraps=datetime))
        instant = datetime(2026, 12, 19, 11, tzinfo=timezone.utc)
        clock.now.side_effect = lambda zone: instant.astimezone(zone)
        self.set_oil()
        self.db.add(
            ff.Integration(
                tenant_id=self.t, tipo="whatsapp", configuracao='{"automatic_alerts_enabled":true}'
            )
        )
        for key in ("oil:", "other:"):
            self.db.add(
                ff.Alert(
                    tenant_id=self.t,
                    entidade="Veículo",
                    entidade_id=self.v.id,
                    source_key=key + str(self.v.id),
                    titulo="Teste",
                    mensagem="Alerta",
                )
            )
        self.db.commit()
        self.assertEqual(ff.processar_alertas_automaticos(self.t), 1)
        self.assertEqual(ff.processar_alertas_automaticos(self.t), 0)
        rows = ff.MessageQueue.query.filter_by(tenant_id=self.t).all()
        self.assertCountEqual([r.template_name for r in rows], ["troca_oleo", None])
        self.assertEqual(
            {r.template_name: r.status for r in rows}, {"troca_oleo": "ACEITA_META", None: "FALHA"}
        )
        self.check_payload(
            "troca_oleo", ["Ana", "Carro", "ABC1234", "150000", "150100", "faltam apenas 100 km"]
        )
        self.assertEqual(self.post.call_count, 1)

    def test_automatic_oil_respects_local_window_for_each_tenant(self):
        self.set_oil()
        other = ff.Tenant(nome="Outra locadora", timezone_name="America/Manaus")
        self.db.add(other)
        self.db.flush()
        other_driver = ff.Driver(tenant_id=other.id, nome="Bia", telefone="11999990001")
        other_car = ff.Vehicle(
            tenant_id=other.id, placa="DEF1234", marca_modelo="Outro carro", controlar_oleo=True,
            km_atual=150000, ultima_troca_oleo_km=140100, intervalo_oleo_km=10000,
        )
        self.db.add(ff.Contract(tenant_id=other.id, driver=other_driver, vehicle=other_car, status="Ativo"))
        self.db.flush()
        for tenant_id, car in ((self.t, self.v), (other.id, other_car)):
            self.db.add(ff.Integration(
                tenant_id=tenant_id, tipo="whatsapp",
                configuracao=json.dumps(dict(automatic_alerts_enabled=True, automation_enabled=True)),
            ))
            self.db.add(ff.Alert(
                tenant_id=tenant_id, entidade="Veículo", entidade_id=car.id,
                source_key=f"oil:{car.id}", titulo="Óleo", mensagem="Conferir troca",
            ))
        self.db.commit()
        os.environ["FF_WA_TENANTS"] = f"{self.t},{other.id}"
        clock = self.enterContext(patch.object(ff, "datetime", wraps=datetime))
        instant = datetime(2026, 12, 19, 4, 2, tzinfo=timezone.utc)
        clock.now.side_effect = lambda zone: instant.astimezone(zone)

        self.assertEqual(ff.processar_alertas_automaticos(), 0)
        self.post.assert_not_called()
        instant = instant.replace(hour=11, minute=0)
        self.assertEqual(ff.processar_alertas_automaticos(), 1)
        self.assertEqual(ff.processar_alertas_automaticos(), 0)
        instant = instant.replace(hour=12)
        self.assertEqual(ff.processar_alertas_automaticos(), 1)
        self.assertEqual(self.post.call_count, 2)
        for tenant_id in (self.t, other.id):
            self.assertEqual(ff.MessageQueue.query.filter_by(tenant_id=tenant_id).count(), 1)
        instant = (instant + timedelta(days=1)).replace(hour=23)
        self.assertEqual(ff.processar_alertas_automaticos(self.t), 0)
        self.assertEqual(self.post.call_count, 2)

    def test_concurrent_km(self):
        if not self.pg:
            self.skipTest("Requer FF_TEST_LOCAL_PG=1 e pgserver")
        self.db.add(
            ff.Integration(
                tenant_id=self.t,
                tipo="whatsapp",
                configuracao=json.dumps(
                    dict(
                        automation_enabled=True,
                        km_automation_enabled=True,
                        km_automation_weekdays=list(range(7)),
                        km_start_hour=0,
                        km_end_hour=23,
                    )
                ),
            )
        )
        self.db.commit()
        barrier = Barrier(2)

        def run():
            with ff.app.test_request_context("/"):
                barrier.wait(timeout=5)
                return ff.processar_km_automatico(self.t)

        with ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(run) for _ in range(2)]
            self.assertEqual(sum(job.result() for job in jobs), 1)
        self.assertEqual(ff.MileageRequest.query.filter_by(tenant_id=self.t).count(), 1)
        self.assertEqual(self.post.call_count, 1)

    def test_signed_consent_and_paid_receipt(self):
        signature = ff.SignatureService(None)
        with self.assertRaises(ff.SignatureValidationError):
            signature.validate_identity(driver=self.d, nome="Ana Teste", cpf="", aceite=False)
        signature.validate_identity(driver=self.d, nome="Ana Teste", cpf="", aceite=True)
        row, audit, _, err = ff.gerar_e_enviar_cobranca(self.c)
        self.assertIsNone(err)
        self.db.commit()
        url = json.loads(row.template_parameters)[-1]
        self.assertEqual(url, ORIGIN + "/pagamento/" + audit.receipt_token)
        self.assertEqual(ff.app.test_client().get(url).status_code, 200)
        audit.payment_status = "PAGO"
        self.db.commit()
        self.assertIsNotNone(ff.gerar_e_enviar_cobranca(self.c)[3])
        self.assertEqual(self.post.call_count, 1)

    def test_contract_http_failure_and_old_queue(self):
        self.c.status = "Gerado"
        self.db.commit()
        self.post.return_value.ok = False
        self.post.return_value.status_code = 400
        self.assertFalse(ff.enviar_contrato_whatsapp_automatico(self.c)[0])
        self.assertEqual(self.c.status, "Gerado")
        failed = ff.MessageQueue.query.filter_by(tenant_id=self.t).one()
        self.assertEqual(failed.status, "FALHA")
        self.assertIsNone(failed.sent_at)
        legacy = ff.MessageQueue(
            tenant_id=self.t,
            recipient="5511999990000",
            body="histórico",
            message_type="lembrete_manutencao",
            template_parameters='["antigo"]',
            status="AGENDADA",
            scheduled_at=ff.agora_sao_paulo_naive() - timedelta(hours=1),
        )
        self.db.add(legacy)
        self.db.commit()
        self.assertEqual(ff.processar_mensagens_agendadas(self.t), 1)
        self.assertEqual(legacy.status, "AGUARDANDO_MANUAL")
        self.assertEqual(legacy.template_parameters, '["antigo"]')
        self.assertEqual(self.post.call_count, 1)

    def test_manual_inspection_interval(self):
        self.db.add(
            ff.Integration(
                tenant_id=self.t, tipo="whatsapp", configuracao='{"inspection_reminder_interval_hours":4}'
            )
        )
        self.db.commit()
        response = self.client().post("/vistorias", data={"vehicle_id": self.v.id})
        self.assertEqual(response.status_code, 302)
        item = ff.Inspection.query.filter_by(tenant_id=self.t).one()
        url = ORIGIN + "/vistoria/" + item.token
        self.check_payload("solicitacao_vistoria_fotos", ["Ana", "Locadora", "Carro", "ABC1234", url, "4"])
        page = ff.app.test_client().get(url)
        self.assertEqual(page.status_code, 200)
        self.assertIn("ABC1234", page.text)

    def test_billing_automatic_and_off(self):
        self.assertEqual(ff.processar_cobrancas_automaticas(self.t), 0)
        self.db.add(
            ff.Integration(
                tenant_id=self.t,
                tipo="whatsapp",
                configuracao=json.dumps(
                    dict(
                        automation_enabled=True,
                        billing_automation_enabled=True,
                        billing_automation_weekdays=list(range(7)),
                        billing_start_hour=0,
                        billing_end_hour=23,
                    )
                ),
            )
        )
        self.db.commit()
        self.assertEqual(ff.processar_cobrancas_automaticas(self.t), 1)
        self.assertEqual(ff.processar_cobrancas_automaticas(self.t), 0)
        row = ff.BillingAudit.query.filter_by(tenant_id=self.t).one()
        self.assertEqual(row.template_name, "cobranca_semanal_com_comprovante")
        self.assertIn(ff.data_br(ff._billing_due(self.c, row)), row.body)
        self.db.add(
            ff.Integration(tenant_id=self.t, tipo="whatsapp_platform_mode", configuracao='{"mode":"off"}')
        )
        self.db.commit()
        self.assertIn("desativado", ff.gerar_e_enviar_cobranca(self.c)[3])
        self.assertEqual(self.post.call_count, 1)

    def test_own_manual_test(self):
        self.db.add(
            ff.Integration(
                tenant_id=self.t,
                tipo="whatsapp",
                ativo=True,
                configuracao=json.dumps(
                    dict(
                        provider="business",
                        phone_number_id="888",
                        access_token="own-test",
                        contract_template_name="contrato",
                    )
                ),
            )
        )
        self.db.add(
            ff.Integration(tenant_id=self.t, tipo="whatsapp_platform_mode", configuracao='{"mode":"own"}')
        )
        self.db.commit()
        client = self.client()
        self.assertNotIn("own-test", client.get("/integracoes").text)
        resp = client.post("/integracoes/whatsapp/testar", data={"telefone": "11999990000"})
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/888/messages", self.post.call_args.args[0])
        self.assertEqual(self.post.call_args.kwargs["json"]["type"], "text")

    def scheduled_billing(self, **prefs):
        settings = dict(
            automation_enabled=True,
            billing_automation_enabled=True,
            billing_automation_weekdays=list(range(7)),
            billing_start_hour=0,
            billing_end_hour=23,
        )
        settings.update(prefs)
        self.db.add(ff.Integration(tenant_id=self.t, tipo="whatsapp", configuracao=json.dumps(settings)))
        audit = ff.BillingAudit(
            tenant_id=self.t,
            contract_id=self.c.id,
            billing_date=date(2026, 12, 11),
            base_amount=800,
            total_amount=800,
            body="registro",
        )
        self.db.add(audit)
        self.db.flush()
        link = ff._wa_link(ff.url_comprovante_cobranca(audit), ff._automation_cfg(self.t)[1])
        row, _, _ = ff.criar_mensagem_whatsapp(
            tenant_id=self.t,
            driver=self.d,
            body="cobrança",
            message_type="lembrete_pagamento_semanal",
            related_entity="Cobranca",
            related_entity_id=audit.id,
            template_name="cobranca_semanal_com_comprovante",
            template_parameters=["Ana", "Carro", "ABC1234", "800,00", "09/12/2026", link],
            scheduled_at=ff.agora_sao_paulo_naive() - timedelta(minutes=5),
        )
        audit.message_id = row.id
        self.db.commit()
        return row, audit

    def test_scheduled_billing_valid(self):
        row, audit = self.scheduled_billing()
        self.assertEqual(ff.processar_cobrancas_automaticas(self.t), 0)
        self.assertEqual(ff.processar_mensagens_agendadas(self.t), 1)
        self.assertEqual(ff.processar_mensagens_agendadas(self.t), 0)
        self.assertEqual(row.status, "ACEITA_META")
        self.assertEqual(audit.external_id, "wamid.test")
        self.assertEqual(audit.reminder_count, 1)
        self.assertEqual(audit.billing_date, date(2026, 12, 11))
        self.check_payload(
            "cobranca_semanal_com_comprovante",
            ["Ana", "Carro", "ABC1234", "800,00", "09/12/2026", ORIGIN + "/pagamento/" + audit.receipt_token],
        )
        self.assertEqual(self.post.call_count, 1)

    def test_scheduled_billing_paid(self):
        row, audit = self.scheduled_billing()
        audit.payment_status = "PAGO"
        self.db.commit()
        ff.processar_mensagens_agendadas(self.t)
        self.assertEqual(row.status, "CANCELADA")
        self.assertIn("paga", row.events.one().description)
        self.post.assert_not_called()

    def test_scheduled_billing_disabled(self):
        row, _ = self.scheduled_billing(billing_automation_enabled=False)
        ff.processar_mensagens_agendadas(self.t)
        self.assertEqual(row.status, "CANCELADA")
        self.assertIn("desativad", row.events.one().description)
        self.post.assert_not_called()

    def test_scheduled_billing_recipient_changed(self):
        row, _ = self.scheduled_billing()
        self.d.telefone = "11999990010"
        self.db.commit()
        ff.processar_mensagens_agendadas(self.t)
        self.assertEqual(row.status, "CANCELADA")
        self.assertIn("destinatário", row.events.one().description)
        self.post.assert_not_called()

    def test_legacy_billing_requires_review(self):
        row, audit = self.scheduled_billing()
        row.template_parameters = json.dumps(json.loads(row.template_parameters)["params"])
        self.db.commit()
        ff.processar_mensagens_agendadas(self.t)
        self.assertEqual(row.status, "AGUARDANDO_MANUAL")
        self.assertEqual(audit.reminder_count, 0)
        self.assertEqual(ff.processar_cobrancas_automaticas(self.t), 0)
        self.post.assert_not_called()

    def test_due_week_all_days(self):
        audit = SimpleNamespace(billing_date=date(2027, 1, 1))
        for index, day in enumerate(
            [
                "segunda-feira",
                "terça-feira",
                "quarta-feira",
                "quinta-feira",
                "sexta-feira",
                "sábado",
                "domingo",
            ]
        ):
            self.c.dia_vencimento = day
            self.assertEqual(ff._billing_due(self.c, audit), date(2026, 12, 28) + timedelta(days=index))
            self.assertEqual(audit.billing_date, date(2027, 1, 1))

    def test_late_maintenance_before_and_after_appointment(self):
        day = date(2026, 12, 15)
        for hour, status in [(1, "ACEITA_META"), (9, "CANCELADA"), (10, "CANCELADA")]:
            m = ff.Maintenance(
                tenant_id=self.t,
                vehicle=self.v,
                tipo="Revisão",
                notificar_motorista=True,
                proxima_data=day.isoformat(),
                proxima_hora="09:00",
                lembrete_um_dia=True,
            )
            self.db.add(m)
            self.db.flush()
            row, _, _ = ff.criar_mensagem_whatsapp(
                tenant_id=self.t,
                driver=self.d,
                body="teste",
                message_type="lembrete_manutencao",
                related_entity="Manutencao",
                related_entity_id=m.id,
                scheduled_at=ff.reminder_datetime(m),
                template_name="lembrete_manutencao",
                template_parameters=ff.maintenance_params(self.d, self.v, m),
            )
            m.notificacao_lembrete_id = row.id
            self.db.commit()
            with patch.object(ff, "agora_sao_paulo_naive", return_value=ff.datetime(2026, 12, 15, hour)):
                ff.processar_mensagens_agendadas(self.t)
            self.assertEqual(row.status, status)
        self.assertEqual(self.post.call_count, 1)

    def test_scheduled_resend_original_week(self):
        row, audit = self.scheduled_billing()
        ff.processar_mensagens_agendadas(self.t)
        audit.last_reminder_at -= timedelta(hours=3)
        self.db.commit()
        with patch.object(ff, "agora_sao_paulo_naive", return_value=ff.datetime(2027, 1, 15, 10)):
            new, _, error = ff._enviar_cobranca_audit(self.c, audit, {})
        self.assertIsNone(error)
        self.assertNotEqual(new.id, row.id)
        self.assertEqual(json.loads(new.template_parameters)[4], "09/12/2026")
        self.assertEqual(audit.billing_date, date(2026, 12, 11))
        self.assertEqual(self.post.call_count, 2)

    def test_scheduled_unknown_preserved(self):
        row, _, _ = ff.criar_mensagem_whatsapp(
            tenant_id=self.t,
            driver=self.d,
            body="mensagem",
            message_type="outra",
            related_entity="Outro",
            related_entity_id=2,
            scheduled_at=ff.agora_sao_paulo_naive() - timedelta(hours=3),
        )
        self.db.commit()
        ff.processar_mensagens_agendadas(self.t)
        self.assertEqual(row.status, "AGUARDANDO_MANUAL")
        self.assertEqual(row.events.one().event, row.status)
        self.post.assert_not_called()

    def test_scheduled_km(self):
        self.db.add(
            ff.Integration(
                tenant_id=self.t,
                tipo="whatsapp",
                configuracao=json.dumps(
                    dict(
                        automation_enabled=True,
                        km_automation_enabled=True,
                        km_automation_weekdays=list(range(7)),
                        km_start_hour=0,
                        km_end_hour=23,
                    )
                ),
            )
        )
        req = ff.MileageRequest(
            tenant_id=self.t,
            driver_id=self.d.id,
            vehicle_id=self.v.id,
            contract_id=self.c.id,
            status="Pendente",
            token="km-scheduled",
            expires_at=ff.datetime.utcnow() + timedelta(days=1),
        )
        self.db.add(req)
        params = ["Ana", "Carro", "ABC1234", ORIGIN + "/km/km-scheduled"]
        row, _, _ = ff.criar_mensagem_whatsapp(
            tenant_id=self.t,
            driver=self.d,
            body="pedido " + params[-1],
            message_type="solicitacao_km",
            related_entity="Veiculo",
            related_entity_id=self.v.id,
            template_name="solicitacao_km",
            template_parameters=params,
            scheduled_at=ff.agora_sao_paulo_naive() - timedelta(minutes=5),
        )
        self.db.commit()
        self.assertEqual(ff.processar_km_automatico(self.t), 0)
        self.assertEqual(ff.processar_mensagens_agendadas(self.t), 1)
        self.assertEqual(row.status, "ACEITA_META")
        self.check_payload("solicitacao_km", params)
        self.assertEqual(self.post.call_count, 1)

    def test_concurrent_scheduled_billing(self):
        if not self.pg:
            self.skipTest("Requer PostgreSQL")
        self.scheduled_billing()
        barrier = Barrier(2)

        def run():
            with ff.app.test_request_context("/"):
                barrier.wait(timeout=5)
                return ff.processar_mensagens_agendadas(self.t)

        with ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(run) for _ in range(2)]
            self.assertEqual(sum(job.result() for job in jobs), 1)
        self.assertEqual(self.post.call_count, 1)

    def test_scheduled_cross_tenant(self):
        row, audit = self.scheduled_billing()
        other = ff.Tenant(nome="Outra")
        self.db.add(other)
        self.db.flush()
        audit.tenant_id = other.id
        self.db.commit()
        ff.processar_mensagens_agendadas(self.t)
        self.assertEqual(row.status, "CANCELADA")
        self.assertEqual(audit.reminder_count, 0)
        self.post.assert_not_called()

    def test_scheduled_billing_locked(self):
        if not self.pg:
            self.skipTest("Requer PostgreSQL")
        row, audit = self.scheduled_billing()
        ff.BillingAudit.query.filter_by(id=audit.id).with_for_update().one()

        def worker():
            with ff.app.test_request_context("/"):
                return ff.processar_mensagens_agendadas(self.t)

        with ThreadPoolExecutor(1) as pool:
            self.assertEqual(pool.submit(worker).result(timeout=5), 0)
        audit.payment_status = "PAGO"
        self.db.commit()
        self.assertEqual(row.status, "AGENDADA")
        self.assertEqual(worker(), 1)
        self.db.expire_all()
        self.assertEqual(row.status, "CANCELADA")
        self.post.assert_not_called()
