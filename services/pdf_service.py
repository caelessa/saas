from html import escape
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, KeepTogether, LongTable, TableStyle
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.colors import black, HexColor
from reportlab.platypus import Image
import qrcode


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont('Helvetica', 8)
    canvas.drawCentredString(A4[0]/2, 10*mm, f'Página {doc.page}')
    canvas.restoreState()


def gerar_pdf_contrato(numero_contrato: str, texto: str, codigo_publico: str | None=None, url_validacao: str | None=None, assinatura_png: bytes | None=None, assinatura_info: dict | None=None) -> bytes:
    buffer=BytesIO()
    doc=SimpleDocTemplate(buffer,pagesize=A4,rightMargin=22*mm,leftMargin=22*mm,topMargin=20*mm,bottomMargin=18*mm,title=numero_contrato,author='Frota Fácil')
    styles=getSampleStyleSheet()
    normal=ParagraphStyle('Contrato',parent=styles['BodyText'],fontName='Helvetica',fontSize=10.2,leading=15,alignment=TA_JUSTIFY,spaceAfter=5,textColor=black)
    titulo=ParagraphStyle('Titulo',parent=styles['Heading1'],fontName='Helvetica-Bold',fontSize=13,leading=17,alignment=TA_CENTER,spaceAfter=12)
    heading=ParagraphStyle('Clausula',parent=styles['Heading2'],fontName='Helvetica-Bold',fontSize=10.5,leading=14,spaceBefore=8,spaceAfter=5)
    story=[]
    if url_validacao:
        qr_buffer=BytesIO()
        qrcode.make(url_validacao).save(qr_buffer,format='PNG')
        qr_buffer.seek(0)
        story.append(Image(qr_buffer,width=24*mm,height=24*mm,hAlign='RIGHT'))
        if codigo_publico:
            story.append(Paragraph(f'<b>Validação:</b> {codigo_publico}',ParagraphStyle('Codigo',parent=normal,alignment=TA_CENTER,spaceAfter=6,textColor=HexColor('#334155'))))
    linhas=[x.rstrip() for x in (texto or '').splitlines()]
    assinatura=[]
    em_assinaturas=False
    for linha in linhas:
        s=linha.strip()
        if not s:
            if em_assinaturas: assinatura.append(Spacer(1,4*mm))
            else: story.append(Spacer(1,2.5*mm))
            continue
        if s.startswith('________________________________'):
            em_assinaturas=True
        target=assinatura if em_assinaturas else story
        # Marcador opcional: a locadora pode posicionar a assinatura no modelo TXT.
        # Se ele não existir, o bloco de assinatura é anexado ao final do documento.
        if s == '{{assinatura_motorista}}' and assinatura_png:
            sig_buffer=BytesIO(assinatura_png)
            target.append(Image(sig_buffer,width=55*mm,height=16*mm,hAlign='LEFT'))
            continue
        safe=s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
        if s.startswith('CONTRATO PARTICULAR'):
            target.append(Paragraph(safe,titulo))
            target.append(Paragraph(f'<b>{numero_contrato}</b>',ParagraphStyle('Numero',parent=normal,alignment=TA_CENTER,spaceAfter=8)))
        elif s.startswith('CLÁUSULA ') or s=='IDENTIFICAÇÃO DAS PARTES':
            target.append(Paragraph(safe,heading))
        else:
            target.append(Paragraph(safe,normal))
    if assinatura:
        story.append(PageBreak())
        story.append(KeepTogether(assinatura))
    if assinatura_png:
        story.append(PageBreak())
        story.append(Paragraph('ASSINATURA ELETRÔNICA',titulo))
        if '{{assinatura_motorista}}' not in (texto or ''):
            sig_buffer=BytesIO(assinatura_png)
            story.append(Image(sig_buffer,width=65*mm,height=19*mm,hAlign='CENTER'))
        info=assinatura_info or {}
        detalhes=[]
        if info.get('nome'): detalhes.append(f"<b>Signatário:</b> {info['nome']}")
        if info.get('cpf'): detalhes.append(f"<b>CPF:</b> {info['cpf']}")
        if info.get('assinado_em'): detalhes.append(f"<b>Assinado em:</b> {info['assinado_em']}")
        if info.get('codigo'): detalhes.append(f"<b>Código de verificação:</b> {info['codigo']}")
        if info.get('hash_assinatura'): detalhes.append(f"<b>Hash da assinatura:</b> {info['hash_assinatura']}")
        for detalhe in detalhes:
            story.append(Paragraph(detalhe,normal))
    doc.build(story,onFirstPage=_footer,onLaterPages=_footer)
    return buffer.getvalue()


def gerar_pdf_historico_veiculo(titulo, modelo, proprietario, locadora, resumo, registros, gerado_em):
    buffer = BytesIO()
    margem = 16 * mm
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=margem, rightMargin=margem,
        topMargin=margem, bottomMargin=margem, title=titulo, author='Frota Fácil',
    )
    styles = getSampleStyleSheet()
    normal = ParagraphStyle('Historico', parent=styles['BodyText'], fontSize=9, leading=12)
    cabecalho = ParagraphStyle('HistoricoCabecalho', parent=normal, fontName='Helvetica-Bold')

    def paragrafo(valor, estilo=normal):
        return Paragraph(escape(str(valor if valor is not None else '')).replace('\n', '<br/>'), estilo)

    story = [
        paragrafo(locadora, cabecalho),
        paragrafo(titulo, styles['Heading1']),
        paragrafo(f'{modelo} · Proprietário: {proprietario}' if modelo else f'Proprietário: {proprietario}'),
        Spacer(1, 3 * mm),
    ]
    story.extend(Paragraph(f'<b>{escape(rotulo)}:</b> {escape(str(valor or ""))}', normal) for rotulo, valor in resumo)
    story.append(Spacer(1, 4 * mm))
    linhas = [[paragrafo(campo, cabecalho) for campo in ('Data', 'Tipo', 'Registro', 'Detalhes')]]
    linhas.extend([paragrafo(valor) for valor in registro] for registro in registros)
    if not registros:
        linhas.append([paragrafo(''), paragrafo(''), paragrafo(''), paragrafo('Nenhum registro encontrado.')])
    tabela = LongTable(
        linhas, colWidths=[doc.width * proporcao for proporcao in (.20, .16, .22, .42)],
        repeatRows=1, splitInRow=1, hAlign='LEFT',
    )
    tabela.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#f3f4f6')),
        ('LINEBELOW', (0, 0), (-1, -1), .4, HexColor('#d1d5db')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.extend([tabela, Spacer(1, 4 * mm), paragrafo(f'Gerado em {gerado_em} · Tecnologia Frota Fácil')])
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
