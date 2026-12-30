"""Synthetic SENATRAN-like notice, with concatenated PDF labels."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.fine_ocr import parse_fine_notice

NOTICE = '''NOTIFICAÇÃO DE AUTUAÇÃO
CÓDIGO DO ÓRGÃO AUTUADOR
123456ÓRGÃO AUTUADOR
PREF. MUNICIPAL EXEMPLO
CÓDIGO DO ÓRGÃO COMPETENTE
654321ÓRGÃO COMPETENTE
PREF. MUNICIPAL OUTRA
IDENTIFICAÇÃO DO AUTO DE INFRAÇÃO (Número do AIT)
X123456789
DATA DA NOTIFICAÇÃO DA AUTUAÇÃO
02/07/2026
DATA LIMITE PARA INTERPOSIÇÃO DE DEFESA PRÉVIA
30/08/2026
DATA LIMITE PARA IDENTIFICAÇÃO DO CONDUTOR INFRATOR
31/08/2026
PLACA
ABC1D23ESPÉCIE
PASSAGEIROPAÍS
Brasil
MARCA/MODELO/VERSÃO
MODELO FICTÍCIO
NOME
PESSOA FICTÍCIA
CNH
Não disponívelCPF
Não disponívelUF/PAÍS
**LOCAL DA INFRAÇÃO
RUA EXEMPLO, 100
DATA
26/06/2026HORA
09:47CÓDIGO DO MUNICÍPIO
1234
NOME DO MUNICÍPIO
EXEMPLOUF
SP
CÓDIGO DA INFRAÇÃO
5550DESDOBRAMENTO
0VALOR DA MULTA
R$\u00a0130,16
DESCRIÇÃO DA INFRAÇÃO
ESTACIONAR EM LOCAL/HORARIO PROIBIDO ESPECIFICAMENTE PELA
SINALIZACAO
MEDIÇÃO REALIZADA
Não disponívelVALOR CONSIDERADO
Não disponívelLIMITE REGULAMENTADO
Não disponível
NÚMERO RENAINF
12345678901NÚMERO RENAINF MULTA ORIGINAL
Não se aplica
Gerado em 30/12/2026 19:59:52
'''
EXPECTED = {'plate':'ABC1D23','auto':'X123456789','agency':'PREF. MUNICIPAL EXEMPLO','description':'ESTACIONAR EM LOCAL/HORARIO PROIBIDO ESPECIFICAMENTE PELA SINALIZACAO','amount':'130.16','happened':'2026-06-26T09:47','identification_due':'2026-08-31'}

class FineOCRTests(unittest.TestCase):
    def test_digital_notice(self):
        self.assertEqual(parse_fine_notice(NOTICE+'--- OCR DA IMAGEM ---\nPLACA\nZZZ9Z99'),EXPECTED)
    def test_explicit_due_and_amount(self):
        p=parse_fine_notice(NOTICE.replace('130,16','1.302,16')+'DATA DE VENCIMENTO\n01/02/2027')
        self.assertEqual(p['amount'],'1302.16')
        self.assertEqual(p['payment_due'],'2027-02-01')
    def test_invalid_fields(self):
        p=parse_fine_notice(NOTICE.replace('26/06/2026','31/06/2026').replace('ABC1D23','ABC123').replace('130,16','0,00'))
        self.assertNotIn('happened',p);self.assertNotIn('plate',p);self.assertNotIn('amount',p)
    def test_conflicting_plate(self):
        self.assertNotIn('plate',parse_fine_notice(NOTICE+'\nPLACA\nZZZ9Z99'))
    def test_no_unlabelled_guess(self):
        self.assertEqual(parse_fine_notice('02/07/2026\nABC1D23\n130,16'),{})
    def test_fallback(self):
        self.assertEqual(parse_fine_notice('--- OCR DA IMAGEM ---\n'+NOTICE),EXPECTED)
    def test_missing_time_not_assumed(self):
        self.assertNotIn('happened',parse_fine_notice(NOTICE.replace('09:47','Não disponível')))

if __name__=='__main__': unittest.main()
