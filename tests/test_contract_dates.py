"""Vigência na minuta oficial, PDF original, PDF assinado e data real."""
import sys
import unittest
from pathlib import Path
from datetime import date
from io import BytesIO
from PIL import Image
from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.contract_service import datas_vigencia_contrato, preencher_texto_contrato
from services.pdf_service import gerar_pdf_contrato

def pdf_text(payload):
    return "\n".join(page.extract_text() for page in PdfReader(BytesIO(payload)).pages)

class ContractDateTests(unittest.TestCase):
    def test_validity_and_marker_variants(self):
        start,end=datas_vigencia_contrato("2026-12-21","2027-04-01")
        values=dict(data_inicio_formatada="21/12/2026",data_fim_formatada="01/04/2027",
                    data_assinatura_formatada="data registrada no ato da assinatura",
                    data_atual="01/01/2027")
        for template in (
            "CONTRATO PARTICULAR\nInício: {{ data_inicio }}; término: {{data_fim_formatada}}.\n{{data_assinatura_formatada}}",
            "CONTRATO PARTICULAR\nInício em __/__/____ e término previsto para __/__/____.",
            "CONTRATO PARTICULAR\nCláusula sem campos de datas.",
        ):
            with self.subTest(template=template):
                document=preencher_texto_contrato(template,values,start,end)
                self.assertIn("21/12/2026",document)
                self.assertIn("01/04/2027",document)
                self.assertNotIn("__/",document)
                self.assertNotIn("{{",document)
                original=pdf_text(gerar_pdf_contrato("TESTE",document))
                self.assertIn("21/12/2026",original)
                self.assertIn("01/04/2027",original)
                png=BytesIO()
                Image.new("RGB",(300,80),"white").save(png,format="PNG")
                signed=pdf_text(gerar_pdf_contrato("TESTE",document+"\n{{assinatura_motorista}}",
                            assinatura_png=png.getvalue(),assinatura_info={"assinado_em":"01/01/2027 09:48"}))
                self.assertIn("21/12/2026",signed)
                self.assertIn("01/04/2027",signed)
                self.assertIn("01/01/2027 09:48",signed)

    def test_invalid_period(self):
        for start,end in (("2026-12-21","2026-12-20"),("","2027-04-01"),("2026-02-30","2027-04-01")):
            with self.assertRaises(ValueError):
                datas_vigencia_contrato(start,end)

if __name__=="__main__":
    unittest.main()
