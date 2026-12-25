"""Testes isolados da rota e serviço reais, usando persistência e HTTP simulados.

Não importa app.py (que inicializa serviços e banco); nenhum WhatsApp é enviado.
Executar: python -m unittest discover -s tests -p test_oil_shortcut.py
"""
import ast
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
import unittest
import unicodedata
from urllib.parse import urlencode
from zoneinfo import ZoneInfo
import sys

from jinja2 import DictLoader, Environment

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from services.alert_service import sync_operational_alerts, maintenance_indicator


class HTTPError(Exception):
    pass


def abort(code):
    raise HTTPError(code)


class Field:
    def __init__(self, name):
        self.name = name

    def __eq__(self, value):
        return Predicate(lambda row: getattr(row, self.name) == value)

    def __ne__(self, value):
        return Predicate(lambda row: getattr(row, self.name) != value)

    def is_(self, value):
        return self == value

    def like(self, value):
        return Predicate(lambda row: (getattr(row, self.name) or '').startswith(value[:-1]))

    def desc(self):
        return self


class Predicate:
    def __init__(self, fn):
        self.fn = fn

    def __and__(self, other):
        return Predicate(lambda row: self.fn(row) and other.fn(row))


class Query:
    def __init__(self, rows):
        self.rows = rows

    def filter_by(self, **values):
        return Query([r for r in self.rows if all(getattr(r, k, None) == v for k, v in values.items())])

    def filter(self, *predicates):
        return Query([r for r in self.rows if all(p.fn(r) for p in predicates)])

    def order_by(self, *args):
        return self

    def with_for_update(self):
        return self

    def all(self):
        return self.rows[:]

    def first(self):
        return self.rows[0] if self.rows else None

    def first_or_404(self):
        if not self.rows:
            abort(404)
        return self.rows[0]


class QueryDescriptor:
    def __get__(self, obj, cls):
        return Query(cls.rows)


class Model:
    query = QueryDescriptor()
    id = Field('id')
    tenant_id = Field('tenant_id')

    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class Vehicle(Model):
    rows = []


class Maintenance(Model):
    rows = []
    status = Field('status')


class Alert(Model):
    rows = []
    resolvido_em = Field('resolvido_em')
    entidade = Field('entidade')
    criado_em = Field('criado_em')
    source_key = Field('source_key')


class VehicleEvent(Model):
    rows = []


class Session:
    def add(self, row):
        row.id = len(type(row).rows) + 100
        if isinstance(row, Maintenance):
            row.vehicle = Vehicle.query.filter_by(id=row.vehicle_id, tenant_id=row.tenant_id).first()
        type(row).rows.append(row)

    def flush(self):
        pass

    def commit(self):
        pass


class Params(dict):
    def get(self, key, default=None, type=None):
        value = super().get(key, default)
        if type is not None:
            try:
                return type(value)
            except (TypeError, ValueError):
                return default
        return value


def url_for(endpoint, **kwargs):
    routes = {'manutencoes': '/manutencoes', 'troca_oleo': '/manutencoes/troca-de-oleo',
              'alerta_abrir': '/alertas/{id}/abrir', 'editar_veiculo': '/veiculos/{id}/editar'}
    path = routes.get(endpoint, '/' + endpoint)
    if '{id}' in path:
        path = path.format(id=kwargs.pop('id'))
    anchor = kwargs.pop('_anchor', None)
    return path + ('?' + urlencode(kwargs) if kwargs else '') + ('#' + anchor if anchor else '')


class OilShortcutTest(unittest.TestCase):
    def setUp(self):
        for model in (Vehicle, Maintenance, Alert, VehicleEvent):
            model.rows.clear()
        self.session = Session()
        self.vehicle = Vehicle(id=11, tenant_id=1, placa='TEST001', marca_modelo='Teste',
                               controlar_oleo=True, ultima_troca_oleo_km=138971, intervalo_oleo_km=10000,
                               alerta_oleo_km=100, km_atual=149050, status='Alugado')
        self.other = Vehicle(id=22, tenant_id=2, placa='TEST002', marca_modelo='Teste',
                             controlar_oleo=True, ultima_troca_oleo_km=10000, intervalo_oleo_km=10000,
                             alerta_oleo_km=100, km_atual=20100, status='Alugado')
        Vehicle.rows[:] = [self.vehicle, self.other]
        self.sync(1)
        self.sync(2)
        self.messages = []
        self.queued = []
        self.request = SimpleNamespace(method='GET', args=Params(), form=Params())
        self.env = dict(Vehicle=Vehicle, Maintenance=Maintenance, Alert=Alert, VehicleEvent=VehicleEvent,
                        db=SimpleNamespace(session=self.session), request=self.request, tid=lambda: 1,
                        current_user=SimpleNamespace(id=9), abort=abort, url_for=url_for, redirect=lambda s: s,
                        render_template=lambda template, **ctx: ctx, flash=lambda *args: self.messages.append(args),
                        _settlement_csrf=lambda: 'safe', Decimal=Decimal, datetime=datetime, date=date,
                        ZoneInfo=ZoneInfo, unicodedata=unicodedata, data_br=lambda x: x,
                        recalcular_alertas=self.sync, maintenance_indicator=maintenance_indicator,
                        or_=lambda *args: Predicate(lambda r: any(p.fn(r) for p in args)),
                        processar_mensagens_agendadas=lambda *a, **kw: self.queued.append(a),
                        MANUTENCAO_RESPONSABILIDADES={'proprietario', 'adiantamento', 'locadora'})
        source = ast.parse((ROOT / 'app.py').read_text())
        target = {'manutencoes', 'alerta_abrir', '_is_oil_service', '_record_oil_service', 'oil_status'}
        nodes = []
        for node in source.body:
            if isinstance(node, ast.FunctionDef) and node.name in target:
                node.decorator_list = []
                nodes.append(node)
        exec(compile(ast.Module(body=nodes, type_ignores=[]), 'app.py', 'exec'), self.env)
        self.today = datetime.now(ZoneInfo('America/Sao_Paulo')).date().isoformat()

    def sync(self, tenant):
        return sync_operational_alerts(self.session, Alert, Maintenance, Vehicle, tenant)

    def get(self, vehicle=None):
        self.request.method = 'GET'
        self.request.args = Params() if vehicle is None else Params(troca_oleo=str(vehicle))
        return self.env['manutencoes']()

    def post(self, **updates):
        self.request.method = 'POST'
        self.request.form = Params(origem='troca_oleo', csrf='safe', vehicle_id='11',
                                   situacao='Realizada', tipo='Troca de óleo e filtro',
                                   data=self.today, km='149050', custo='250,00')
        self.request.form.update(updates)
        return self.env['manutencoes']()

    def test_alert_and_get_scope(self):
        a = Alert.query.filter_by(tenant_id=1, source_key='oil:11').first()
        self.assertEqual(self.env['alerta_abrir'](a.id), '/manutencoes?troca_oleo=11#maintenance-form')
        foreign = Alert.query.filter_by(tenant_id=2).first()
        with self.assertRaisesRegex(HTTPError, '404'):
            self.env['alerta_abrir'](foreign.id)
        with self.assertRaisesRegex(HTTPError, '404'):
            self.get(22)
        self.assertEqual(self.queued, [])
        ctx = self.get(11)
        self.assertIs(ctx['oil_vehicle'], self.vehicle)
        self.assertEqual(ctx['oil_pending_ids'], [])
        self.assertEqual([a.source_key for a in ctx['alertas']], ['oil:11'])

    def test_other_vehicle_alert_unchanged(self):
        a = Alert(id=41, tenant_id=1, entidade='Veículo', entidade_id=11, source_key='other:11')
        Alert.rows.append(a)
        self.assertEqual(self.env['alerta_abrir'](41), '/veiculos/11/editar#troca-oleo')

    def test_register_resolves_only_own_alert_and_no_duplicate(self):
        result = self.post(proxima_km='160000', notificar_motorista='1')
        self.assertTrue(result.startswith('/manutencoes#manutencao-'))
        m, = Maintenance.rows
        self.assertEqual((m.status, m.km, m.custo, m.tenant_id), ('Concluída', 149050, Decimal('250'), 1))
        self.assertIsNone(m.proxima_km)
        self.assertFalse(m.notificar_motorista)
        self.assertEqual(len(VehicleEvent.rows), 1)
        self.assertEqual(self.vehicle.ultima_troca_oleo_km, 149050)
        self.assertEqual(self.env['oil_status'](self.vehicle)['next_km'], 159050)
        self.assertIsNotNone(Alert.query.filter_by(tenant_id=1, source_key='oil:11').first().resolvido_em)
        self.assertIsNone(Alert.query.filter_by(tenant_id=2, source_key='oil:22').first().resolvido_em)
        self.assertEqual(self.other.ultima_troca_oleo_km, 10000)
        self.post()
        self.assertEqual(len(Maintenance.rows), 1)

    def test_invalid_posts(self):
        with self.assertRaisesRegex(HTTPError, '404'):
            self.post(vehicle_id='22')
        with self.assertRaisesRegex(HTTPError, '403'):
            self.post(csrf='bad')
        with self.assertRaisesRegex(HTTPError, '400'):
            self.post(tipo='Pneus')
        for changes in ({'km': ''}, {'km': '138970'}, {'custo': 'NaN'}, {'custo': '-1'},
                        {'data': '2099-01-01'}, {'data': 'invalid'}):
            with self.subTest(changes=changes):
                self.assertIn('troca_oleo=11', self.post(**changes))
        self.assertEqual(Maintenance.rows, [])
        self.assertEqual(self.vehicle.ultima_troca_oleo_km, 138971)

    def test_pending_is_reused(self):
        m = Maintenance(id=33, tenant_id=1, vehicle_id=11, vehicle=self.vehicle,
                        tipo='Troca de óleo', status='Ativa', proxima_data=None, proxima_km=None,
                        alerta_dias_antes=7, alerta_km_antes=500, responsabilidade_financeira=None,
                        notificar_motorista=False, data=None, km=None, custo=None, oficina=None,
                        proxima_hora=None)
        Maintenance.rows.append(m)
        self.assertEqual(self.get(11)['oil_pending_ids'], [33])
        self.assertIn('troca_oleo=11', self.post())
        self.assertEqual(Maintenance.rows, [m])
        self.assertIn('Concluir troca de óleo agendada #33', self.render('manutencoes.html', self.get(11)))
        self.assertNotIn('Confirmar troca de óleo realizada', self.render('manutencoes.html', self.get(11)))

    def render(self, path, ctx):
        loader = DictLoader({
            'base.html': '{% block content %}{% endblock %}',
            '_configurar_oleo.html': '<button>Configurar</button>',
            path: (ROOT / 'templates' / path).read_text(),
        })
        return Environment(loader=loader).get_template(path).render(url_for=url_for, **ctx)

    def test_templates(self):
        page = self.render('manutencoes.html', self.get(11))
        self.assertIn('Confirmar troca de óleo realizada', page)
        self.assertIn('name="vehicle_id" value="11"', page)
        self.assertNotIn('name="proxima_km"', page)
        self.assertIn('Registrar troca de óleo', self.render('manutencoes.html', self.get()))
        self.assertIn('Registrar troca de óleo', self.render('alertas.html', {'items': Alert.rows[:1], 'nivel': None}))
        page = self.render('troca_oleo.html', dict(linhas=[(self.vehicle, self.env['oil_status'](self.vehicle), None)],
                                                   proprietarios=[], proprietario='', situacao=False))
        self.assertIn('/manutencoes?troca_oleo=11#maintenance-form', page)


if __name__ == '__main__':
    unittest.main()
