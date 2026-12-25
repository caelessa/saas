"""Verificações isoladas de identidade PWA, sem importar app.py nem acessar o banco."""
import json
import struct
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode

from jinja2 import Environment, FileSystemLoader


ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
ROLES = {"motorista": "Motorista", "proprietario": "Proprietário"}


def static_url(endpoint, filename, **params):
    assert endpoint == "static"
    return "/static/" + filename + ("?" + urlencode(params) if params else "")


class HeadTags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = {}

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        key = data.get("rel") if tag == "link" else data.get("name") if tag == "meta" else None
        if key:
            assert key not in self.tags, f"Metadado duplicado: {key}"
            self.tags[key] = data


class PortalIdentityTest(unittest.TestCase):
    def setUp(self):
        self.env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
        self.env.globals["url_for"] = static_url

    def test_manifests_preserve_app_identity_and_use_distinct_pngs(self):
        icons = {}
        for role, label in ROLES.items():
            with self.subTest(role=role):
                manifest = json.loads((ROOT / f"static/pwa/{role}.webmanifest").read_text())
                self.assertEqual(manifest["id"], f"/portal-{role}")
                self.assertEqual(manifest["start_url"], f"/portal-{role}")
                self.assertEqual(manifest["scope"], f"/portal-{role}")
                self.assertEqual(manifest["display"], "standalone")
                self.assertEqual(manifest["short_name"], f"FF {label}")
                self.assertEqual({icon["sizes"] for icon in manifest["icons"]}, {"192x192", "512x512"})
                for icon in manifest["icons"]:
                    size = int(icon["sizes"].split("x")[0])
                    self.assertEqual(icon["src"], f"/static/pwa/{role}-app-v2-{size}.png")
                    self.assertEqual(icon["type"], "image/png")
                for size in (180, 192, 512):
                    content = (ROOT / f"static/pwa/{role}-app-v2-{size}.png").read_bytes()
                    self.assertEqual(content[:8], b"\x89PNG\r\n\x1a\n")
                    self.assertEqual(struct.unpack(">II", content[16:24]), (size, size))
                    icons[role, size] = content
        for size in (180, 192, 512):
            self.assertNotEqual(icons["motorista", size], icons["proprietario", size])

    def test_identity_is_independent_of_tenant_and_role_metadata_is_complete(self):
        for role, label in ROLES.items():
            results = []
            for tenant in ({"id": 1, "nome": "Teste A"}, {"id": 2, "nome": "Teste B"}):
                rendered = self.env.get_template("pwa/portal_identity.html").render(
                    pwa_role=role, tenant=tenant
                )
                parser = HeadTags()
                parser.feed(rendered)
                tags = parser.tags
                self.assertEqual(tags["icon"]["href"], f"/static/pwa/{role}-app-v2-192.png")
                self.assertEqual(tags["apple-touch-icon"]["href"], f"/static/pwa/{role}-app-v2-180.png")
                self.assertEqual(tags["apple-touch-icon"]["sizes"], "180x180")
                self.assertEqual(tags["manifest"]["href"], f"/static/pwa/{role}.webmanifest?v=2")
                self.assertEqual(tags["apple-mobile-web-app-capable"]["content"], "yes")
                self.assertEqual(tags["apple-mobile-web-app-title"]["content"], f"FF {label}")
                results.append(rendered)
            self.assertEqual(*results)

    def test_login_pages_render_for_two_distinct_tenants(self):
        self.env.globals["get_flashed_messages"] = lambda **kwargs: []
        for role, label in ROLES.items():
            for tenant_id, color in [(1, "#2468aa"), (2, "#234567")]:
                tenant = {"id": tenant_id, "nome": f"Teste {tenant_id}", "nome_fantasia": "",
                          "logo_key": "", "cor_primaria": color, "cor_secundaria": "#111111"}
                with self.subTest(role=role, tenant=tenant_id):
                    html = self.env.get_template(f"portal_{role}_login.html").render(tenant_login=tenant)
                    head = html.split("<head>", 1)[1].split("</head>", 1)[0]
                    parser = HeadTags()
                    parser.feed(head)
                    self.assertEqual(parser.tags["apple-mobile-web-app-title"]["content"], f"FF {label}")
                    self.assertEqual(parser.tags["apple-touch-icon"]["href"], f"/static/pwa/{role}-app-v2-180.png")
                    self.assertIn(f'name="tenant" value="{tenant_id}"', html)
                    self.assertIn(color, head)

    def test_all_portal_pages_use_identity_once_inside_head(self):
        for role in ROLES:
            pages = sorted(TEMPLATES.glob(f"portal_{role}*.html"))
            if role == "proprietario":
                pages.append(TEMPLATES / "owner_settlements_portal.html")
            self.assertGreaterEqual(len(pages), 3)
            for page in pages:
                with self.subTest(page=page.name):
                    html = page.read_text()
                    self.env.parse(html)
                    head = html.split("<head>", 1)[1].split("</head>", 1)[0]
                    expected = '{% with pwa_role="' + role + '" %}{% include "pwa/portal_identity.html" %}{% endwith %}'
                    self.assertEqual(head.count(expected), 1)
                    self.assertEqual(html.count('pwa/portal_identity.html'), 1)
                    self.assertNotRegex(head, r'<link[^>]+rel="(?:icon|manifest|apple-touch-icon)"')
                    self.assertNotRegex(head, r'<meta[^>]+name="apple-mobile-web-app-')


if __name__ == "__main__":
    unittest.main()
