"""Camada única de comunicação do Frota Fácil.

Mantém o WhatsApp Web como fallback e deixa a aplicação pronta para a
WhatsApp Business Platform (Cloud API). O envio pela API só ocorre quando a
locadora habilita e fornece as credenciais em Integrações.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

import requests

from services.whatsapp_catalog import CommunicationError, central_templates, validate, approved_parameters


@dataclass
class CommunicationResult:
    provider: str
    status: str
    external_id: str | None = None
    redirect_url: str | None = None
    response_payload: dict[str, Any] | None = None


class CommunicationService:
    def __init__(self, *, timeout: int = 20):
        self.timeout = timeout

    @staticmethod
    def raw_config(integration) -> dict[str, Any]:
        if not integration or not integration.configuracao:
            return {}
        try:
            value = json.loads(integration.configuracao)
            return value if isinstance(value, dict) else {}
        except (TypeError, ValueError):
            return {}

    @staticmethod
    def central_enabled(tenant_id):
        return str(tenant_id) in {v.strip() for v in os.getenv("FF_WA_TENANTS", "").split(",") if v.strip()}

    @staticmethod
    def effective_integration(integration, tenant_id, mode=None):
        # Read-only adapter: never persist a synthetic integration.
        from types import SimpleNamespace
        if integration is not None and integration.tenant_id != tenant_id:
            raise CommunicationError("Integração não pertence à locadora.")
        if mode is None and integration is not None:
            return integration
        if mode is None and not CommunicationService.central_enabled(tenant_id):
            return None
        return SimpleNamespace(tenant_id=tenant_id, tipo="whatsapp", ativo=getattr(integration, "ativo", False),
                               configuracao=getattr(integration, "configuracao", "{}"), central_mode=mode)

    @staticmethod
    def is_central(integration):
        if integration is None:
            return False
        mode = getattr(integration, "central_mode", None)
        return mode == "central" if mode is not None else CommunicationService.central_enabled(integration.tenant_id)

    central_templates = staticmethod(central_templates)

    @staticmethod
    def parse_config(integration):
        cfg = CommunicationService.raw_config(integration)
        if integration is not None and getattr(integration, "tipo", None) == "whatsapp" and CommunicationService.is_central(integration):
            # Never copy shared credentials into a tenant configuration.
            for key in ("access_token", "verify_token", "business_account_id", "phone_number_id", "graph_version"):
                cfg.pop(key, None)
            cfg.update(provider="business", onboarding_mode="central")
            cfg.update(central_templates())
        if getattr(integration, "central_mode", None) == "off":
            cfg.update(provider="off", onboarding_mode="off")
        return cfg

    @staticmethod
    def central_credentials():
        return {"access_token": os.getenv("FF_WA_ACCESS_TOKEN", ""),
                "phone_number_id": os.getenv("FF_WA_PHONE_NUMBER_ID", ""),
                "business_account_id": os.getenv("FF_WA_WABA_ID", ""),
                "graph_version": os.getenv("FF_WA_GRAPH_VERSION", "v23.0")}

    def send_whatsapp(self, *, purpose=None, phone: str, message: str, integration=None,
                      template_name: str | None = None,
                      template_language: str = "pt_BR",
                      template_parameters: list[str] | None = None) -> CommunicationResult:
        config = self.parse_config(integration)
        provider = (config.get("provider") or "web").lower()
        if getattr(integration, "central_mode", None) == "off":
            raise CommunicationError("WhatsApp desativado pelo administrador da plataforma.")
        if provider == "business" and purpose == "troca_oleo" and not template_parameters:
            raise CommunicationError("troca_oleo: confira a quilometragem atual e a próxima troca.")
        if self.is_central(integration):
            config.update(self.central_credentials())
            spec = validate(purpose, template_name, template_language, template_parameters, config, integration.tenant_id)
            if not config["access_token"].strip() or not config["phone_number_id"].strip():
                raise CommunicationError("Credenciais centrais incompletas.")
            if not os.getenv("META_APP_SECRET") or not os.getenv("FF_WA_VERIFY_TOKEN"):
                raise CommunicationError("Webhook central ainda não configurado.")
            template_parameters = approved_parameters(spec, template_name, template_parameters, config, self.timeout)
        if provider == "business":
            return self._send_business(
                phone=phone,
                message=message,
                config=config,
                template_name=template_name,
                template_language=template_language,
                template_parameters=template_parameters or [],
            )
        return CommunicationResult(
            provider="whatsapp_web",
            status="PREPARADA",
            redirect_url=f"https://wa.me/{phone}?text={quote(message)}",
        )

    def _send_business(self, *, phone: str, message: str, config: dict[str, Any],
                       template_name: str | None, template_language: str,
                       template_parameters: list[str]) -> CommunicationResult:
        token = (config.get("access_token") or "").strip()
        phone_number_id = (config.get("phone_number_id") or "").strip()
        graph_version = (config.get("graph_version") or "v23.0").strip()
        if not token or not phone_number_id:
            raise CommunicationError(
                "WhatsApp Business Platform ainda não possui Access Token e Phone Number ID configurados."
            )

        payload: dict[str, Any] = {
            "messaging_product": "whatsapp",
            "to": phone,
        }
        if template_name:
            payload.update({
                "type": "template",
                "template": {
                    "name": template_name,
                    "language": {"code": template_language},
                    "components": [{
                        "type": "body",
                        "parameters": [{"type": "text", "text": str(v)} for v in template_parameters],
                    }] if template_parameters else [],
                },
            })
        else:
            # Texto livre é aceito apenas dentro da janela de atendimento da Meta.
            payload.update({"type": "text", "text": {"preview_url": True, "body": message}})

        try:
            response = requests.post(
                f"https://graph.facebook.com/{graph_version}/{phone_number_id}/messages",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                json=payload,
                timeout=self.timeout,
            )
        except requests.RequestException:
            raise CommunicationError("Falha de comunicação com a Meta; confira o histórico antes de reenviar.") from None
        try:
            body = response.json()
        except ValueError:
            body = {}
        if not response.ok:
            raise CommunicationError(f"Falha no WhatsApp Business Platform (HTTP {response.status_code}).")
        messages = body.get("messages") if isinstance(body, dict) else None
        if not isinstance(messages, list) or len(messages) != 1 or not isinstance(messages[0], dict):
            raise CommunicationError("Resposta Meta sem confirmação. Confira o histórico antes de reenviar.")
        message_id = messages[0].get("id")
        if not isinstance(message_id, str) or not message_id.strip() or body.get("error"):
            raise CommunicationError("Identificador Meta inválido. Confira o histórico antes de reenviar.")
        return CommunicationResult(
            provider="whatsapp_business",
            status="ACEITA_META",
            external_id=message_id,
            response_payload=body,
        )
