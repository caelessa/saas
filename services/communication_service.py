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


class CommunicationError(RuntimeError):
    pass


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

    @staticmethod
    def central_templates():
        defaults = {"contract_template_name": "envio_contrato",
                    "driver_portal_template_name": "acesso_portal_motorista",
                    "owner_portal_template_name": "portal_proprietario"}
        keys = ("contract_template_name", "driver_portal_template_name", "owner_portal_template_name",
                "mileage_template_name", "inspection_template_name", "maintenance_template_name",
                "maintenance_reminder_template_name", "oil_change_template_name", "payment_template_name",
                "payment_excess_template_name", "template_language")
        return {k: os.getenv("FF_WA_" + k.upper(), defaults.get(k, "pt_BR" if k == "template_language" else "")).strip() for k in keys}

    @staticmethod
    def parse_config(integration):
        cfg = CommunicationService.raw_config(integration)
        if integration is not None and getattr(integration, "tipo", None) == "whatsapp" and CommunicationService.is_central(integration):
            # Never copy shared credentials into a tenant configuration.
            cfg.update(provider="business", onboarding_mode="central")
            for k, v in CommunicationService.central_templates().items():
                if v and (os.getenv("FF_WA_" + k.upper()) is not None or not cfg.get(k)):
                    cfg[k] = v
        if getattr(integration, "central_mode", None) == "off":
            cfg.update(provider="off", onboarding_mode="off")
        return cfg

    @staticmethod
    def central_credentials():
        return {"access_token": os.getenv("FF_WA_ACCESS_TOKEN", ""),
                "phone_number_id": os.getenv("FF_WA_PHONE_NUMBER_ID", ""),
                "business_account_id": os.getenv("FF_WA_WABA_ID", ""),
                "graph_version": os.getenv("FF_WA_GRAPH_VERSION", "v23.0")}

    def send_whatsapp(self, *, phone: str, message: str, integration=None,
                      template_name: str | None = None,
                      template_language: str = "pt_BR",
                      template_parameters: list[str] | None = None) -> CommunicationResult:
        config = self.parse_config(integration)
        provider = (config.get("provider") or "web").lower()
        if getattr(integration, "central_mode", None) == "off":
            raise CommunicationError("WhatsApp desativado pelo administrador da plataforma.")
        if self.is_central(integration):
            config.update(self.central_credentials())
            if not template_name:
                raise CommunicationError("WhatsApp central exige template aprovado.")
            if not os.getenv("META_APP_SECRET") or not os.getenv("FF_WA_VERIFY_TOKEN"):
                raise CommunicationError("Webhook central ainda não configurado.")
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
        except requests.RequestException as exc:
            raise CommunicationError("Falha de comunicação com a Meta; confira o histórico antes de reenviar.") from exc
        try:
            body = response.json()
        except ValueError:
            body = {"raw": response.text[:2000]}
        if not response.ok:
            detail = body.get("error", {}).get("message") if isinstance(body, dict) else None
            raise CommunicationError(detail or f"Falha no WhatsApp Business Platform (HTTP {response.status_code}).")
        message_id = None
        if isinstance(body, dict) and body.get("messages"):
            message_id = body["messages"][0].get("id")
        return CommunicationResult(
            provider="whatsapp_business",
            status="ACEITA_META",
            external_id=message_id,
            response_payload=body,
        )
