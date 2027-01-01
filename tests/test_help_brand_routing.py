"""Regression tests for the help router, without starting the app or using the model."""
import ast
import re
import unicodedata
import unittest
from unittest.mock import Mock
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class HelpBrandRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source=ast.parse((ROOT/"app.py").read_text(encoding="utf-8"))
        names={"_HELP_STOPWORDS","_HELP_ACTIONS","_HELP_STEMS","_HELP_SYNONYMS",
               "_help_terms","_help_sections","_help_topic","_help_context","_public_help_context","_PUBLIC_HELP_TOPICS"}
        nodes=[node for node in source.body if
               (isinstance(node,ast.FunctionDef) and node.name in names) or
               (isinstance(node,ast.Assign) and any(isinstance(target,ast.Name)
                and target.id in names for target in node.targets))]
        namespace={"re":re,"unicodedata":unicodedata,"Counter":Counter}
        exec(compile(ast.Module(body=nodes,type_ignores=[]),"help-router","exec"),namespace)
        cls.route=staticmethod(namespace["_help_topic"])
        base=(ROOT/"static"/"Base_Conhecimento_IA_Frota_Facil.txt").read_text(encoding="utf-8")
        cls.sections=namespace["_help_sections"](base)
        namespace["_help_read_static"]=lambda _:base
        cls.context=staticmethod(namespace["_help_context"])
        cls.public_context=staticmethod(namespace["_public_help_context"])
        cls.parse=staticmethod(namespace["_help_sections"])

    def test_signature_natural_language(self):
        for q in ("Como posso consultar e comprovar a assinatura eletrônica de um contrato no Frota Fácil?",
                  "Como consultar a assinatura eletrônica no Frota Fácil?",
                  "Como comprovar assinatura eletrônica no Frota Facil?",
                  "Como validar contrato pelo QR Code no Frota Fácil?",
                  "Como vejo o IP da assinatura no Frota Fácil?"):
            with self.subTest(q=q):
                self.assertEqual(self.route(q,self.sections),"CONTRATOS")
        self.assertIn("Baixar certificado de evidências",self.sections["CONTRATOS"])

    def test_specific_tasks_with_brand(self):
        cases={
            "Como solicitar KM no Frota Fácil?":"QUILOMETRAGEM",
            "Como registrar pagamento de repasse no Frota Fácil?":"REPASSES SEMANAIS E DATAVIZ",
            "Como importar CRLV em lote no Frota Fácil?":"CRLV EM LOTE",
            "Como registrar troca de óleo vencida no Frota Fácil?":"MANUTENÇÕES",
            "Como registrar pagamento de várias cobranças de uma só vez no Frota Fácil?":"DAR BAIXA EM COBRANÇA",
            "Que informações tem no portal do proprietário do Frota Fácil?":"O QUE O PROPRIETÁRIO VÊ",
        }
        for q,topic in cases.items():
            with self.subTest(q=q):
                self.assertEqual(self.route(q,self.sections),topic)

    def test_parser_preserves_paragraphs_and_stops_at_heading(self):
        actual=self.parse("Regras\n[A]\nIntenções: primeira.\nTexto 1.\n\nTexto 2.\n\n[B]\nIntenções: segunda.\nTexto 3.")
        self.assertIn("Texto 2.",actual["A"])
        self.assertNotIn("Texto 3.",actual["A"])
        self.assertIn("Texto 3.",actual["B"])
        self.assertNotIn("Regras",actual["A"])

    def test_post_settlement_questions_retrieve_complete_safe_context(self):
        for q in (
            "como registro uma ocorrencia relativa a um repasse ja realizado",
            "Como lançar uma ocorrência relativa a um repasse já efetuado?",
            "Como registrar paralisação após repasse?",
            "Como calcular horas quando o repasse já foi pago?",
            "Como registro manutenção com repasse pago?",
            "Como registrar uma ocorrência depois de pagar o proprietário?",
            "Como corrigir uma ocorrência de aluguel já pago?",
            "Como corrigir o valor líquido do repasse já fechado?",
            "Como cancelar ocorrência de paralisação depois de paga?",
        ):
            with self.subTest(q=q):
                self.assertEqual(self.route(q,self.sections),"OCORRÊNCIAS APÓS REPASSE REALIZADO")
                context=self.context(q)
                for phrase in ("Conferir horas após repasse","Salvar ocorrência de paralisação",
                               "Aplicar ajuste financeiro","Retificar valor","Registrar desconto ou crédito",
                               "pergunte qual destes casos","não use Registrar ocorrência para criar cobrança pendente"):
                    self.assertIn(phrase,context)
                self.assertNotIn("[OCORRÊNCIAS CONTRATUAIS E ALUGUEL PROPORCIONAL]",context)
                self.assertEqual(self.public_context(q),"")

    def test_other_financial_workflows_are_distinct(self):
        cases={
            "Como registrar uma ocorrência antes de receber o aluguel?":"OCORRÊNCIAS CONTRATUAIS E ALUGUEL PROPORCIONAL",
            "Como registrar desconto por manutenção antes da baixa?":"OCORRÊNCIAS CONTRATUAIS E ALUGUEL PROPORCIONAL",
            "Como registrar ocorrência antes do repasse?":"OCORRÊNCIAS APÓS REPASSE REALIZADO",
            "Como registrar ocorrência relativa a um repasse ainda não realizado?":"OCORRÊNCIAS APÓS REPASSE REALIZADO",
            "Como registrar ocorrência com cobrança ainda não paga?":"OCORRÊNCIAS CONTRATUAIS E ALUGUEL PROPORCIONAL",
            "Como retificar aluguel bruto de cobrança paga?":"RETIFICAÇÃO DE ALUGUEL BRUTO RECEBIDO",
            "Como corrigir valor bruto do motorista após repasse?":"RETIFICAÇÃO DE ALUGUEL BRUTO RECEBIDO",
            "Como registrar desconto ou crédito no fechamento?":"AJUSTES E DESCONTOS DE REPASSE",
            "Como estornar ajuste de repasse?":"AJUSTES E DESCONTOS DE REPASSE",
            "Como estornar lançamento indevido?":"ESTORNO DE LANÇAMENTO INDEVIDO",
            "Como cancelar um contrato indevido no repasse já realizado?":"ESTORNO DE LANÇAMENTO INDEVIDO",
            "Como registrar relançamento pendente?":"RELANÇAMENTO PENDENTE",
            "Como lançar baixa retroativa?":"DAR BAIXA EM COBRANÇA",
            "Como processo a semana anterior?":"DAR BAIXA EM COBRANÇA",
            "Como baixar demonstrativo versionado?":"DEMONSTRATIVOS VERSIONADOS E CONFERÊNCIA DE INTEGRIDADE",
            "Como registrar pagamento de repasse já efetuado?":"REPASSES SEMANAIS E DATAVIZ",
            "Como registrar uma cobrança paga?":"DAR BAIXA EM COBRANÇA",
        }
        for q,topic in cases.items():
            with self.subTest(q=q):
                self.assertEqual(self.route(q,self.sections),topic)
                self.assertTrue(self.context(q))
        self.assertIn("Competência semanal",self.context("Como processo a semana anterior?"))
        self.assertNotIn("Aplicar ajuste financeiro",self.context("Como registrar uma ocorrência antes de receber o aluguel?"))
        self.assertNotEqual(self.route("Como corrigir valor bruto de manutenção?",self.sections),"RETIFICAÇÃO DE ALUGUEL BRUTO RECEBIDO")
        self.assertNotEqual(self.route("Como registrar manutenção que já paguei?",self.sections),"OCORRÊNCIAS APÓS REPASSE REALIZADO")

    def test_maintenance_discount_requires_billing_phase(self):
        for q in (
            "Como registro uma ocorrência relativa a desconto por horas de manutenção",
            "Como registrar desconto por horas de manutenção?",
            "Como registrar ocorrência com cobrança paga mas repasse ainda não realizado?",
            "Como registrar desconto por manutenção depois da baixa e antes do repasse?",
            "Como registrar ocorrência antes do pagamento do proprietário?",
        ):
            with self.subTest(q=q):
                self.assertEqual(self.route(q,self.sections),"OCORRÊNCIAS APÓS REPASSE REALIZADO")
                context=self.context(q)
                for phrase in ("aluguel pendente elegível", "cobrança paga, mas repasse ainda não realizado",
                               "não use Registrar ocorrência para criar cobrança pendente",
                               "Retificar valor somente se o bruto registrado estava errado",
                               "Conferir repasse líquido e horas de paralisação",
                               "Confirme responsabilidade, autorização e ausência de duplicidade"):
                    self.assertIn(phrase,context)
                self.assertEqual(self.public_context(q),"")

    def test_existing_billing_and_public_regressions(self):
        cases={
            "A cobrança semanal sempre vence na segunda-feira?":"COBRANÇAS",
            "Como automatizar o envio de lembrete de KM?":"QUILOMETRAGEM",
            "Como funciona o envio de km por whatsapp":"QUILOMETRAGEM",
            "Como enviar cobrança de KM excedente pelo WhatsApp?":"COBRANÇAS",
            "Como gerar um modelo de contrato a partir de um contrato preenchido?":"MODELOS DE CONTRATO",
            "Como gerar contrato para um motorista e um veículo?":"CONTRATOS",
            "Como cadastro um veículo?":"VEÍCULOS",
        }
        for q,topic in cases.items():
            with self.subTest(q=q):
                self.assertEqual(self.route(q,self.sections),topic)
                self.assertIn(f"[{topic}]",self.public_context(q))
        for q in ("Como enviar?","Qual o limite?","Como criar algo que voa?"):
            with self.subTest(q=q):
                self.assertEqual(self.context(q),"")
                self.assertEqual(self.public_context(q),"")

    def test_public_questions_still_work(self):
        for q in ("O que é Frota Fácil?","Quero conhecer Frota Fácil",
                  "Como solicitar demonstração do Frota Fácil?"):
            with self.subTest(q=q):
                self.assertEqual(self.route(q,self.sections),"APRESENTAÇÃO E AJUDA PÚBLICA")

class HelpCompletionTests(unittest.TestCase):
    def setUp(self):
        source=ast.parse((ROOT/"app.py").read_text(encoding="utf-8"))
        nodes=[node for node in source.body if isinstance(node,ast.FunctionDef)
               and node.name in {"_help_answer","_help_clean_answer"}]
        self.requests=Mock()
        namespace={"re":re,"requests":self.requests}
        exec(compile(ast.Module(body=nodes,type_ignores=[]),"help-answer","exec"),namespace)
        self.answer=namespace["_help_answer"]

    def response(self,status="completed",reason=None,text="Passo concluído.",item_status="completed"):
        result={"status":status,"output":[{"status":item_status,"content":[{"type":"output_text","text":text}]}]}
        if reason:
            result["incomplete_details"]={"reason":reason}
        mock=Mock(status_code=200)
        mock.json.return_value=result
        return mock

    def test_complete_answer_needs_no_retry(self):
        self.requests.post.return_value=self.response(text="**Passo concluído.**")
        self.assertEqual(self.answer("q","contexto","key","model",1500,45,retry_incomplete=True),"Passo concluído.")
        self.requests.post.assert_called_once()
        self.assertEqual(self.requests.post.call_args.kwargs["json"]["max_output_tokens"],1500)

    def test_truncation_retries_once_and_discards_partial(self):
        self.requests.post.side_effect=[
            self.response("incomplete","max_output_tokens","Antes de confirmar, valide a"),
            self.response(text="Confirme a autorização e ausência de duplicidade.")]
        self.assertEqual(self.answer("q","contexto","key","model",1500,45,retry_incomplete=True),
                         "Confirme a autorização e ausência de duplicidade.")
        self.assertEqual(self.requests.post.call_count,2)
        retry=self.requests.post.call_args.kwargs
        self.assertIn("ainda mais conciso",retry["json"]["input"][0]["content"][0]["text"])
        self.assertEqual(retry["timeout"],30)
        self.assertEqual(retry["json"]["max_output_tokens"],1500)

    def test_persistent_incomplete_is_not_displayed(self):
        self.requests.post.return_value=self.response("incomplete","max_output_tokens","Aplic")
        self.assertEqual(self.answer("q","contexto","key","model",1500,45,retry_incomplete=True),"")
        self.assertEqual(self.requests.post.call_count,2)

    def test_non_token_incomplete_no_retry(self):
        self.requests.post.return_value=self.response("incomplete","content_filter","Parcial")
        self.assertEqual(self.answer("q","contexto","key","model",1500,45,retry_incomplete=True),"")
        self.requests.post.assert_called_once()

    def test_partial_output_item_is_not_displayed(self):
        self.requests.post.return_value=self.response(item_status="incomplete",text="Parcial")
        self.assertEqual(self.answer("q","contexto","key","model",1500,45,retry_incomplete=True),"")
        self.requests.post.assert_called_once()

    def test_public_budget_and_storage_unchanged(self):
        self.requests.post.return_value=self.response("incomplete","max_output_tokens","Parcial")
        self.assertEqual(self.answer("q","contexto","key","model",350,20,store=False),"")
        self.requests.post.assert_called_once()
        payload=self.requests.post.call_args.kwargs["json"]
        self.assertEqual(payload["max_output_tokens"],350)
        self.assertFalse(payload["store"])

if __name__=="__main__":
    unittest.main()
