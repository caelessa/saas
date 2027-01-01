"""Technical evidence export; canonical signed PDFs are never modified."""
from html import escape
from io import BytesIO
from datetime import date
import hashlib
import hmac
import re

import qrcode
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image


class EvidenceExportError(ValueError):
    pass


def _registered_date(value):
    try:
        return date.fromisoformat(value).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return None


def signature_evidence_fields(contract, signature):
    # Use the captured signature record, not mutable driver profile fields.
    dt = signature.assinado_em
    return [
        ("Contrato", contract.numero_contrato),
        ("Início da vigência (cadastro atual do contrato)", _registered_date(contract.data_inicio)),
        ("Término da vigência (cadastro atual do contrato)", _registered_date(contract.data_fim)),
        ("Signatário registrado", signature.signatario_nome),
        ("CPF confirmado", signature.cpf_confirmado),
        ("Data e hora registradas", dt.strftime("%d/%m/%Y %H:%M:%S") + " (horário local registrado; fuso não persistido)" if dt else None),
        ("IP registrado na conexão", signature.ip),
        ("Navegador / dispositivo (User-Agent registrado)", signature.user_agent),
        ("SHA-256 do documento original registrado no aceite", signature.hash_documento),
        ("SHA-256 da imagem da assinatura", signature.hash_assinatura),
        ("SHA-256 do PDF assinado armazenado", contract.hash_documento_assinado),
        ("Declaração de aceite", signature.aceite_texto),
    ]


def render_signature_evidence(contract, signature, verification_url, *, combined=False):
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm,
                            topMargin=17*mm, bottomMargin=17*mm,
                            title="Certificado de evidências da assinatura eletrônica", author="Frota Fácil")
    normal = ParagraphStyle("EvidenceValue", fontName="Helvetica", fontSize=9, leading=12,
                            splitLongWords=True, textColor=colors.HexColor("#172033"), spaceAfter=5)
    label = ParagraphStyle("EvidenceLabel", parent=normal, fontName="Helvetica-Bold",
                           fontSize=9, leading=11, spaceAfter=2, keepWithNext=True)
    title = ParagraphStyle("EvidenceTitle", parent=normal, fontName="Helvetica-Bold",
                           fontSize=16, leading=20, spaceAfter=10)
    small = ParagraphStyle("EvidenceNote", parent=normal, fontSize=8, leading=10)
    def value(text):
        # Do not interpret fields as ReportLab markup; retain captured values.
        return escape(str(text) if text not in (None, "") else "Não registrado").replace("\n", "<br/>")
    story = [Paragraph("Certificado de evidências da assinatura eletrônica", title),
             Paragraph("Registro técnico do mecanismo próprio de assinatura do Frota Fácil.", normal)]
    for name, text in signature_evidence_fields(contract, signature):
        story.extend([Paragraph(escape(name), label), Paragraph(value(text), normal)])
    story.append(Spacer(1, 2*mm))
    story.append(Paragraph("As datas de vigência acima são dados cadastrais de consulta; não substituem nem retificam o PDF assinado. O fluxo atual registra a hora local de America/Sao_Paulo, sem gravar o fuso separadamente. O IP e o User-Agent são evidências técnicas registradas; não identificam inequivocamente o aparelho ou a pessoa. Os hashes referem-se aos arquivos indicados, não a este certificado. Não é um certificado ICP-Brasil.", small))
    if combined:
        story.append(Paragraph("Cópia de consulta: reúne uma cópia do PDF assinado e este certificado. O arquivo canônico permanece preservado; o hash do PDF armazenado não corresponde ao hash deste arquivo combinado.", small))
    if verification_url:
        qr_buf = BytesIO()
        qrcode.make(verification_url).save(qr_buf, format="PNG")
        qr_buf.seek(0)
        story.extend([Paragraph("QR Code para consulta ao registro do contrato", label),
                      Image(qr_buf, width=23*mm, height=23*mm, hAlign="LEFT")])
    doc.build(story)
    return buf.getvalue()


def combine_signed_document(signed_pdf, expected_sha, certificate_pdf):
    # Refuse to create a combined package with an unverified/mismatched signed file.
    if not isinstance(expected_sha, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_sha):
        raise EvidenceExportError("Hash do PDF assinado não registrado; baixe as evidências separadamente.")
    if not hmac.compare_digest(hashlib.sha256(signed_pdf).hexdigest(), expected_sha.lower()):
        raise EvidenceExportError("O PDF assinado armazenado não corresponde ao hash registrado.")
    try:
        writer = PdfWriter()
        for payload in (signed_pdf, certificate_pdf):
            reader = PdfReader(BytesIO(payload), strict=False)
            if reader.is_encrypted or not reader.pages:
                raise ValueError("PDF não disponível")
            writer.append_pages_from_reader(reader)
        writer.add_metadata({"/Title": "Cópia do contrato assinado com evidências", "/Author": "Frota Fácil"})
        target = BytesIO()
        writer.write(target)
        return target.getvalue()
    except Exception as exc:
        raise EvidenceExportError("Não foi possível montar a cópia com evidências.") from exc
