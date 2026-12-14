"""Contratos posicionais do WhatsApp da plataforma, independentes da locadora."""

import os
import re
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit

import requests


class CommunicationError(RuntimeError):
    pass


@dataclass(frozen=True)
class Template:
    key: str
    name: str
    count: int
    link: int = 0  # índice Meta (começa em 1)
    money: tuple = ()

    @property
    def setting(self):
        return self.key + "_template_name"


CATALOG = {
    "contrato": Template("contract", "envio_contrato", 5, 5),
    "acesso_portal_motorista": Template("driver_portal", "acesso_portal_motorista", 3, 3),
    "acesso_portal_proprietario": Template("owner_portal", "portal_proprietario", 3, 3),
    "solicitacao_km": Template("mileage", "solicitacao_km", 4, 4),
    "vistoria": Template("inspection", "solicitacao_vistoria_fotos", 6, 5),
    "manutencao_agendada": Template("maintenance", "manutencao_agendada", 6),
    "lembrete_manutencao": Template("maintenance_reminder", "lembrete_manutencao", 6),
    "troca_oleo": Template("oil_change", "troca_oleo", 6),
    "lembrete_pagamento_semanal": Template("payment", "cobranca_semanal_com_comprovante", 6, 6, (4,)),
    "pagamento_excesso": Template(
        "payment_excess", "cobranca_semanal_excesso_com_comprovante", 11, 11, (4, 8, 9)
    ),
    "pagamento_sem_link": Template("payment_no_link", "lembrete_pagamento_semanal", 5, money=(4,)),
    "excesso_sem_link": Template(
        "payment_excess_no_link", "cobranca_semanal_com_excesso", 8, money=(3, 7, 8)
    ),
}


def central_templates():
    defaults = {t.setting: t.name for t in CATALOG.values()}
    defaults["template_language"] = "pt_BR"
    return {k: os.getenv("FF_WA_" + k.upper(), v).strip() for k, v in defaults.items()}


def public_origin():
    origin = os.getenv("FF_WA_PUBLIC_URL", "https://app.frotafaciltech.com.br").strip().rstrip("/")
    if not re.fullmatch(r"https://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", origin):
        raise CommunicationError("FF_WA_PUBLIC_URL deve conter somente uma origem HTTPS válida.")
    return origin


def valid_link(url):
    return (
        isinstance(url, str)
        and url.startswith(public_origin() + "/")
        and not re.search(r"[\s\\]", url)
        and len(urlsplit(url).path) > 1
    )


def mileage_params(driver, vehicle, link):
    return [driver.nome, vehicle.marca_modelo or "Veículo", vehicle.placa, link]


def oil_params(driver, vehicle, next_km):
    current = vehicle.km_atual
    if current is None or next_km is None or current < 0 or next_km <= 0:
        return []
    remaining = next_km - current
    if remaining > 0:
        situation = f"faltam apenas {remaining} km"
    elif remaining == 0:
        situation = "quilometragem prevista atingida"
    else:
        situation = f"quilometragem prevista excedida em {-remaining} km"
    return [driver.nome, vehicle.marca_modelo, vehicle.placa, str(current), str(next_km), situation]


def maintenance_params(driver, vehicle, maintenance):
    try:
        day = datetime.strptime(maintenance.proxima_data, "%Y-%m-%d").strftime("%d/%m/%Y")
    except (ValueError, TypeError):
        day = ""
    return [driver.nome, vehicle.marca_modelo, vehicle.placa, maintenance.tipo, day, maintenance.proxima_hora]


def recipient_link(spec, url, tenant_id):
    if not valid_link(url):
        return False
    target = url[len(public_origin()) :]
    if spec.key in ("driver_portal", "owner_portal"):
        portal = "/portal-motorista" if spec.key == "driver_portal" else "/portal-proprietario"
        return target == f"{portal}/entrar?tenant={tenant_id}" or bool(
            re.fullmatch(portal + r"/ativar/[a-zA-Z0-9._-]+", target)
        )
    paths = {
        "contract": "contrato-publico",
        "inspection": "vistoria",
        "mileage": "km",
        "payment": "pagamento",
        "payment_excess": "pagamento",
    }
    return bool(re.fullmatch("/" + paths[spec.key] + r"/[a-zA-Z0-9_-]+", target))


def validate(purpose, name, language, params, cfg, tenant_id):
    spec = CATALOG.get(purpose)
    if not spec:
        raise CommunicationError("Sem template central confirmado para esta finalidade.")
    if not name or name != cfg[spec.setting] or not re.fullmatch(r"[a-z0-9_]+", name):
        raise CommunicationError(f"Template incompatível com {purpose}. Confira o mapeamento central.")
    if name == "solicitacao_vistoria" or any(
        t != spec and name in (t.name, cfg[t.setting]) for t in CATALOG.values()
    ):
        raise CommunicationError("Template central atribuído a outra finalidade.")
    if language != "pt_BR" or cfg["template_language"] != language:
        raise CommunicationError("O catálogo central exige pt_BR.")
    if (
        not isinstance(params, list)
        or len(params) != spec.count
        or any(not isinstance(p, str) or not p.strip() or re.search(r"[\r\n\t]", p) for p in params)
    ):
        raise CommunicationError(f"{name} exige {spec.count} parâmetros de texto preenchidos.")
    if spec.key == "oil_change" and not all(v.isdecimal() for v in params[3:5]):
        raise CommunicationError("Informe as quilometragens de óleo sem unidades.")
    if spec.key in ("maintenance", "maintenance_reminder"):
        try:
            when = datetime.strptime(params[4] + " " + params[5], "%d/%m/%Y %H:%M")
            if when.strftime("%d/%m/%Y %H:%M") != params[4] + " " + params[5]:
                raise ValueError
        except ValueError:
            raise CommunicationError("Manutenção exige data DD/MM/AAAA e horário HH:MM.") from None
    if spec.link and not recipient_link(spec, params[spec.link - 1], tenant_id):
        raise CommunicationError(f"{name}: link HTTPS inválido ou fora do domínio público.")
    return spec


def approved_parameters(spec, name, params, credentials, timeout):
    """Valida novas rotinas e overrides contra o catálogo, sem alterar a Meta."""
    if spec.key in ("contract", "driver_portal", "owner_portal") and name == spec.name:
        return params  # fluxo pré-existente da RC 3.1
    waba = credentials["business_account_id"]
    if not waba:
        raise CommunicationError("FF_WA_WABA_ID ausente para conferência do template.")
    try:
        response = requests.get(
            f"https://graph.facebook.com/{credentials['graph_version']}/{waba}/message_templates",
            headers={"Authorization": "Bearer " + credentials["access_token"]},
            params={"name": name, "fields": "name,status,language,category,components"},
            timeout=timeout,
        )
        response.raise_for_status()
        matches = [
            t
            for t in response.json()["data"]
            if t["name"] == name
            and t["language"] == "pt_BR"
            and t["status"] == "APPROVED"
            and t["category"] in ("UTILITY", "MARKETING")
        ]
        (template,) = matches
        (body,) = [c["text"] for c in template["components"] if c["type"] == "BODY"]
        if any(
            c["type"] != "BODY" and ("{{" in str(c) or c.get("format") in ("IMAGE", "VIDEO", "DOCUMENT"))
            for c in template["components"]
        ):
            raise ValueError
        if re.findall(r"{{(.*?)}}", body) != list(map(str, range(1, spec.count + 1))):
            raise ValueError
    except (requests.RequestException, KeyError, ValueError, TypeError, AttributeError):
        raise CommunicationError(
            f"{name}: não foi possível validar aprovação, idioma, categoria e variáveis na Meta."
        ) from None
    values = params.copy()
    for index in spec.money:
        prefix = body.split("{{%d}}" % index)[0].rstrip()
        if not prefix.rstrip("*_ ").endswith("R$"):
            values[index - 1] = "R$ " + values[index - 1]
    return values
