"""Render the owner dashboard using synthetic vehicle rows, without database or network."""
import re
import unittest
from pathlib import Path
from decimal import Decimal
from types import SimpleNamespace as NS
from jinja2 import Environment, ChoiceLoader, DictLoader, FileSystemLoader, StrictUndefined, select_autoescape

ROOT = Path(__file__).resolve().parents[1]
def brl(value):
    return f"{value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")

def render_dashboard(vehicles):
    env = Environment(loader=ChoiceLoader([
        DictLoader({name: "" for name in ("pwa/portal_identity.html", "push_panel.html", "pwa_install.html")}),
        FileSystemLoader(str(ROOT / "templates")),
    ]), autoescape=select_autoescape(["html"]), undefined=StrictUndefined)
    env.filters["brl"] = brl
    env.globals["url_for"] = lambda endpoint, **kwargs: "/" + endpoint
    total = {metric: sum(row[metric] for row in vehicles) for metric in ("receita","repasse","repasse_pago","custos","resultado","resultado_real")}
    return env.get_template("portal_proprietario.html").render(
        tenant=NS(id=1, logo_key=None, nome_fantasia="TESTE", nome="TESTE"),
        investor=NS(nome="Proprietário fictício"), inicio="2026-12-01", fim="2026-12-31",
        vehicle_id=None, placa="", available_vehicles=[r["vehicle"] for r in vehicles],
        vehicles=vehicles, totals=total, ranking=[r for r in vehicles if r["roi_periodo"] is not None],
        months=[],
    )

def fixture():
    rows=[]
    for i in range(15):
        status="Alugado" if i<9 else "Disponível" if i<14 else "Manutenção"
        theoretical=Decimal((i+1)*100 if i<9 else -200 if i==14 else 0)
        actual=Decimal(300 if i==0 else -50 if i==1 else 0)
        roi=Decimal("2.5") if i==0 else Decimal("-0.5") if i==1 else Decimal("0") if i==2 else None
        rows.append(dict(vehicle=NS(id=i+1,placa=f"TST{i:04d}",marca_modelo="Teste",status=status,km_atual=0),
            resultado=theoretical,resultado_real=actual,receita=theoretical,repasse=theoretical,
            repasse_pago=actual,custos=Decimal(0),investment=None,roi_periodo=roi,rentabilidade_mensal=None,
            payback_meses=None,desempenho="Teste",ranking=None,driver=None,contract=None,maintenance=None,alerts=0))
    return rows

def chart(html, chart_id):
    return re.search(r'<section class="panel vehicle-chart" id="'+chart_id+r'".*?</section>',html,re.S).group()

class OwnerVehicleChartsTests(unittest.TestCase):
    def test_all_15_rows_and_value_sort(self):
        html=render_dashboard(fixture())
        for cid in ("theoreticalVehicleChart","actualVehicleChart","roiVehicleChart"):
            fragment=chart(html,cid)
            self.assertEqual(fragment.count('data-vehicle-status='),15)
            self.assertEqual(fragment.count('data-vehicle-status="Alugado"'),9)
            self.assertEqual(fragment.count('data-vehicle-status="Disponível"'),5)
            self.assertEqual(fragment.count('data-vehicle-status="Manutenção"'),1)
        theory=chart(html,"theoreticalVehicleChart")
        self.assertEqual(re.findall(r'class="vehicle-chart-plate">(.*?)</span>',theory),
                         [f"TST{i:04d}" for i in [8,7,6,5,4,3,2,1,0,9,10,11,12,13,14]])
        self.assertEqual(theory.count('class="vehicle-chart-row vehicle-zero"'),5)
        self.assertEqual(theory.count('class="vehicle-chart-row vehicle-negative"'),1)
        self.assertIn("R$ -200,00",theory)
    def test_roi_missing_is_not_zero_and_signed_real(self):
        html=render_dashboard(fixture())
        roi=chart(html,"roiVehicleChart")
        self.assertEqual(roi.count('class="vehicle-chart-row vehicle-missing"'),12)
        self.assertEqual(roi.count('class="vehicle-chart-row vehicle-zero"'),1)
        self.assertIn("2,50%",roi)
        self.assertIn("-0,50%",roi)
        self.assertIn("Sem ROI</span>",roi)
        real=chart(html,"actualVehicleChart")
        self.assertIn("R$ -50,00",real)
        self.assertIn("R$ 300,00",real)
    def test_empty_and_all_zero_do_not_divide_by_zero(self):
        html=render_dashboard([])
        for cid in ("theoreticalVehicleChart","actualVehicleChart","roiVehicleChart"):
            fragment=chart(html,cid)
            self.assertIn("0 de 0 veículos",fragment)
            self.assertIn("Nenhum veículo nesta seleção.",fragment)
            self.assertNotIn("data-vehicle-status=",fragment)
        rows=fixture()[9:14]
        fragment=chart(render_dashboard(rows),"theoreticalVehicleChart")
        self.assertEqual(fragment.count('class="vehicle-chart-zero"'),5)
        self.assertIn("--bar-zero:0.0%",fragment)
    def test_negative_only_range(self):
        row=fixture()[-1]
        fragment=chart(render_dashboard([row]),"theoreticalVehicleChart")
        self.assertIn("--bar-start:0.0%;--bar-width:100.0%;--bar-zero:100.0%",fragment)

if __name__=="__main__":
    unittest.main()
