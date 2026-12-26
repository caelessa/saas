"""Regression tests for the help router, without starting the app or using the model."""
import ast
import re
import unicodedata
import unittest
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class HelpBrandRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source=ast.parse((ROOT/"app.py").read_text(encoding="utf-8"))
        names={"_HELP_STOPWORDS","_HELP_ACTIONS","_HELP_STEMS","_HELP_SYNONYMS",
               "_help_terms","_help_sections","_help_topic"}
        nodes=[node for node in source.body if
               (isinstance(node,ast.FunctionDef) and node.name in names) or
               (isinstance(node,ast.Assign) and any(isinstance(target,ast.Name)
                and target.id in names for target in node.targets))]
        namespace={"re":re,"unicodedata":unicodedata,"Counter":Counter}
        exec(compile(ast.Module(body=nodes,type_ignores=[]),"help-router","exec"),namespace)
        cls.route=staticmethod(namespace["_help_topic"])
        base=(ROOT/"static"/"Base_Conhecimento_IA_Frota_Facil.txt").read_text(encoding="utf-8")
        cls.sections=namespace["_help_sections"](base)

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

    def test_public_questions_still_work(self):
        for q in ("O que é Frota Fácil?","Quero conhecer Frota Fácil",
                  "Como solicitar demonstração do Frota Fácil?"):
            with self.subTest(q=q):
                self.assertEqual(self.route(q,self.sections),"APRESENTAÇÃO E AJUDA PÚBLICA")

if __name__=="__main__":
    unittest.main()
