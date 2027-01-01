"""Serviços centrais da Sprint 0.9.2A para contratos."""
from datetime import date, datetime
import re


def gerar_numero_contrato(contract_id: int, criado_em=None) -> str:
    """Gera número estável e único usando o ID persistido do contrato."""
    if not contract_id:
        raise ValueError("O contrato precisa estar persistido antes da numeração.")
    data = criado_em or datetime.utcnow()
    return f"CTR-{data.year}-{int(contract_id):06d}"


def registrar_evento_contrato(
    session, event_model, *, tenant_id: int, contract_id: int, user_id: int | None,
    evento: str, descricao: str | None = None, status_anterior: str | None = None,
    status_novo: str | None = None,
):
    """Acrescenta um evento à trilha de auditoria na mesma transação."""
    registro = event_model(
        tenant_id=tenant_id, contract_id=contract_id, user_id=user_id,
        evento=evento, descricao=descricao, status_anterior=status_anterior,
        status_novo=status_novo,
    )
    session.add(registro)
    return registro

def datas_vigencia_contrato(inicio, fim):
    inicio, fim = date.fromisoformat(inicio), date.fromisoformat(fim)
    if fim < inicio:
        raise ValueError("Término anterior ao início")
    return inicio, fim


def preencher_texto_contrato(modelo, valores, inicio, fim):
    """Materializa a vigência antes da assinatura, inclusive em minutas sem marcadores.

    A data do ato de assinatura não pode ser antecipada nem confundida com a
    vigência. Seu instante real é registrado separadamente no comprovante.
    """
    valores = dict(valores)
    valores.update(
        data_inicio=inicio.strftime("%d/%m/%Y"),
        data_fim=fim.strftime("%d/%m/%Y"),
        data_assinatura=valores["data_assinatura_formatada"],
    )
    texto = re.sub(r"\{\{\s*([A-Za-z_][A-Za-z_0-9]*)\s*\}\}",
                   lambda m: str(valores[m.group(1)]) if m.group(1) in valores else m.group(0),
                   modelo)
    # Preenche lacunas de data explícitas em minutas importadas, sem substituir
    # datas literais ou campos genéricos de outras cláusulas.
    vazio = r"(?:_{1,4}|[.]{2,})[ \t]*/[ \t]*(?:_{1,4}|[.]{2,})[ \t]*/[ \t]*(?:_{2,4}|[.]{2,})"
    for rotulo, valor in (
        (r"(?:data (?:de )?início|início em|início da vigência)", valores["data_inicio"]),
        (r"(?:data (?:de )?término|término(?: previsto)?(?: para| em)?|fim da vigência)", valores["data_fim"]),
    ):
        texto = re.sub(r"(" + rotulo + r"[ \t]*:?[ \t]*)" + vazio,
                       lambda m: m.group(1) + valor, texto, flags=re.I)
    resumo = f"Vigência contratual: início em {inicio:%d/%m/%Y}; término em {fim:%d/%m/%Y}."
    # O texto oficial, o PDF original e a versão assinada compartilham o mesmo conteúdo.
    linhas = texto.splitlines()
    if linhas and linhas[0].strip().startswith("CONTRATO"):
        linhas.insert(1, resumo)
        return "\n".join(linhas)
    return resumo + "\n\n" + texto
