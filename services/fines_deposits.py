"""Controle independente de multas e cauções; nenhum evento lança aluguel ou repasse."""
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo
from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import Path
import re
import uuid
import unicodedata

from flask import abort, flash, g, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename
from werkzeug.datastructures import FileStorage
from services.fine_ocr import parse_fine_notice

ZERO = Decimal("0.00")
TYPES = {
    "recebimento": "Recebimento de caução",
    "abatimento": "Abatimento do caução",
    "devolucao": "Devolução do caução",
    "cobranca_multa": "Recebimento direto do motorista",
    "quitacao_multa": "Quitação ao órgão autuador",
    "identificacao": "Indicação do condutor registrada",
    "repasse_caucao": "Ressarcimento ao proprietário",
    "estorno": "Estorno",
}
CATEGORIES = {"multa": "Multa", "km": "Excesso de KM", "avaria": "Avaria",
              "aluguel": "Aluguel", "outro": "Outro débito contratual"}


def money(value):
    try:
        d = Decimal(str(value).strip().replace(",", "."))
        if not d.is_finite() or d <= 0 or d > Decimal("9999999999.99") or d != d.quantize(Decimal(".01")):
            raise ValueError()
        return d.quantize(Decimal(".01"))
    except (InvalidOperation, ValueError):
        abort(400, "Valor inválido.")


def normalized(value):
    return "".join(c for c in unicodedata.normalize("NFKD", value or "") if not unicodedata.combining(c)).lower()


def register(app, db, Contract, ContractEvent, Vehicle, Driver, Investor, InvestorVehicleRule, Tenant,
             driver_required, owner_required, csrf, now, storage, extract_text, storage_not_found, owner_adjustment_conflict):
    class TrafficFine(db.Model):
        __tablename__ = "traffic_fine"
        id = db.Column(db.Integer, primary_key=True)
        tenant_id = db.Column(db.Integer, nullable=False, index=True)
        vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicle.id"), nullable=False)
        plate = db.Column(db.String(12), nullable=False)
        investor_id = db.Column(db.Integer, db.ForeignKey("investor.id"))
        contract_id = db.Column(db.Integer, db.ForeignKey("contract.id"))
        driver_id = db.Column(db.Integer, db.ForeignKey("driver.id"))
        agency = db.Column(db.String(150), nullable=False)
        auto_number = db.Column(db.String(80), nullable=False)
        happened_at = db.Column(db.DateTime, nullable=False)
        description = db.Column(db.String(500), nullable=False)
        amount = db.Column(db.Numeric(12, 2), nullable=False)
        identification_due = db.Column(db.Date)
        payment_due = db.Column(db.Date)
        notification_key = db.Column(db.String(255))
        notification_name = db.Column(db.String(255))
        created_at = db.Column(db.DateTime, nullable=False)
        created_by = db.Column(db.Integer, nullable=False)
        linked_at = db.Column(db.DateTime)
        linked_by = db.Column(db.Integer)
        __table_args__ = (db.UniqueConstraint("tenant_id", "agency", "auto_number"),)

    class DepositEvent(db.Model):
        __tablename__ = "deposit_event"
        id = db.Column(db.Integer, primary_key=True)
        tenant_id = db.Column(db.Integer, nullable=False, index=True)
        contract_id = db.Column(db.Integer, db.ForeignKey("contract.id"), index=True)
        fine_id = db.Column(db.Integer, db.ForeignKey("traffic_fine.id"), index=True)
        investor_id = db.Column(db.Integer, db.ForeignKey("investor.id"), index=True)
        allocation_id = db.Column(db.Integer, db.ForeignKey("deposit_event.id"), index=True)
        kind = db.Column(db.String(30), nullable=False)
        category = db.Column(db.String(20))
        destination = db.Column(db.String(20))
        amount = db.Column(db.Numeric(12, 2), nullable=False)
        effective_date = db.Column(db.Date, nullable=False)
        reason = db.Column(db.String(500), nullable=False)
        receipt_key = db.Column(db.String(255))
        receipt_name = db.Column(db.String(255))
        created_at = db.Column(db.DateTime, nullable=False)
        created_by = db.Column(db.Integer, nullable=False)
        reversal_of = db.Column(db.Integer, db.ForeignKey("deposit_event.id"), unique=True)
        nonce = db.Column(db.String(32), nullable=False, unique=True)

    def tenant():
        return current_user.tenant_id

    def lock(t):
        # Serializa todos os lançamentos desta locadora, inclusive multas vinculadas ao caução.
        Tenant.query.filter_by(id=t).with_for_update().first_or_404()

    def check():
        if request.form.get("csrf") != csrf():
            abort(403)

    def field(name, limit, required=True):
        value = (request.form.get(name) or "").strip()
        if (required and not value) or len(value) > limit:
            abort(400, "Campo inválido: " + name)
        return value

    def civil(name, required=True):
        v = field(name, 10, required)
        if not v:
            return None
        try:
            return date.fromisoformat(v)
        except ValueError:
            abort(400, "Data inválida.")

    def evidence(name):
        f = request.files.get(name)
        if not f or not f.filename:
            return None, None
        filename = secure_filename(f.filename)
        ext = Path(filename).suffix.lower()
        data = f.read(10 * 1024 * 1024 + 1)
        signatures = {".pdf": b"%PDF-", ".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}
        if ext not in signatures or not data.startswith(signatures[ext]) or len(data) > 10 * 1024 * 1024:
            abort(400, "Anexe PDF, JPG ou PNG de até 10 MB.")
        return filename, data

    def save_document(t, filename, data):
        if not filename:
            return None
        key = f"{t}/multas-caucao/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"
        storage.upload(BytesIO(data), key, "application/octet-stream")
        return key

    def commit(key=None):
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            if key:
                try:
                    storage.delete(key)
                except Exception:
                    app.logger.exception("Falha ao limpar anexo não registrado")
            raise

    def candidates(t, vehicle, when):
        result = []
        for c in Contract.query.filter_by(tenant_id=t, vehicle_id=vehicle).all():
            if normalized(c.status) not in ("assinado", "ativo", "encerrado", "finalizado"):
                continue
            if not Driver.query.filter_by(tenant_id=t, id=c.driver_id).first():
                continue
            try:
                start = datetime.fromisoformat(c.data_inicio + "T" + (c.hora_inicio or "00:00"))
                end = date.fromisoformat(c.data_fim) if c.data_fim else date.max
            except (TypeError, ValueError):
                continue
            if c.assinado_em:
                start = max(start, c.assinado_em)
            if normalized(c.status) in ("encerrado", "finalizado"):
                ev = ContractEvent.query.filter(ContractEvent.tenant_id == t, ContractEvent.contract_id == c.id,
                    ContractEvent.status_novo.in_(["Encerrado", "Finalizado"]), ContractEvent.evento == "STATUS_ALTERADO"
                    ).order_by(ContractEvent.criado_em.desc()).first()
                if not ev or not ev.criado_em or when > ev.criado_em.replace(tzinfo=timezone.utc).astimezone(ZoneInfo("America/Sao_Paulo")).replace(tzinfo=None):
                    continue
            if start <= when and when.date() <= end:
                result.append(c)
        return result

    def historical_owner(t, vehicle_id, day):
        rules = InvestorVehicleRule.query.filter(InvestorVehicleRule.tenant_id == t,
            InvestorVehicleRule.vehicle_id == vehicle_id, InvestorVehicleRule.vigencia_inicio <= day,
            db.or_(InvestorVehicleRule.vigencia_fim.is_(None), InvestorVehicleRule.vigencia_fim >= day)).all()
        owners = {r.investor_id for r in rules}
        owner_id = next(iter(owners)) if len(owners) == 1 else None
        return owner_id if owner_id and Investor.query.filter_by(tenant_id=t, id=owner_id).first() else None

    def allocations(t, rows):
        ar = active(rows)
        results = []
        for e in ar:
            if e.kind != "abatimento" or e.destination != "proprietario" or not e.investor_id:
                continue
            received = sum((r.amount for r in ar if r.kind == "repasse_caucao" and r.allocation_id == e.id), ZERO)
            results.append(dict(event=e, paid=received, pending=e.amount-received,
                owner=Investor.query.filter_by(tenant_id=t,id=e.investor_id).first(),
                plate=get_contract(t,e.contract_id).vehicle.placa))
        return results

    def get_contract(t, cid):
        c = Contract.query.filter_by(tenant_id=t, id=cid).first_or_404()
        if c.vehicle_id and not Vehicle.query.filter_by(tenant_id=t,id=c.vehicle_id).first():
            abort(404)
        if c.driver_id and not Driver.query.filter_by(tenant_id=t,id=c.driver_id).first():
            abort(404)
        return c

    def get_fine(t, fid):
        return TrafficFine.query.filter_by(tenant_id=t, id=fid).first_or_404()

    def events(t, cid=None, fid=None):
        q = DepositEvent.query.filter_by(tenant_id=t)
        if cid is not None:
            q = q.filter_by(contract_id=cid)
        if fid is not None:
            q = q.filter_by(fine_id=fid)
        return q.order_by(DepositEvent.id).all()

    def active(rows):
        reversed_ids = {r.reversal_of for r in rows if r.kind == "estorno"}
        return [r for r in rows if r.kind != "estorno" and r.id not in reversed_ids]

    def balance(rows):
        return sum((Decimal(r.amount) * (1 if r.kind == "recebimento" else -1)
                   for r in active(rows) if r.kind in ("recebimento", "abatimento", "devolucao")), ZERO)

    def fine_summary(f, rows):
        ar = active(rows)
        charged = sum((r.amount for r in ar if r.kind in ("cobranca_multa", "abatimento")), ZERO)
        paid = sum((r.amount for r in ar if r.kind == "quitacao_multa"), ZERO)
        return dict(charged=charged, paid=paid, identified=any(r.kind == "identificacao" for r in ar),
                    settled=any(r.kind == "quitacao_multa" for r in ar), remaining=max(ZERO, f.amount - charged))

    def deposit_history(rows):
        running = ZERO
        by_id = {r.id: r for r in rows}
        out = []
        for r in rows:
            origin = by_id.get(r.reversal_of) if r.kind == "estorno" else r
            if not origin or origin.kind not in ("recebimento", "abatimento", "devolucao"):
                continue
            delta = origin.amount * (1 if origin.kind == "recebimento" else -1)
            if r.kind == "estorno":
                delta = -delta
            previous = running
            running += delta
            out.append(dict(event=r, before=previous, after=running, delta=delta))
        return out

    def permitted_deduction(c, category):
        # A minuta legada exclui expressamente multas e avarias. Não tentar interpretar outras cláusulas.
        txt = normalized(c.texto_final)
        if category in ("multa", "avaria") and re.search(r"caucao\s+nao\s+cobre[^.\n]*(multas|avarias|danos)", txt):
            abort(409, "A minuta registrada exclui multas ou avarias do caução. Registre a cobrança separadamente.")
        if request.form.get("clause_confirmed") != "1":
            abort(400, "Confirme que o abatimento é permitido pelo contrato e documente a cláusula.")

    @app.route("/multas-caucao")
    @login_required
    def fines_deposits():
        t = tenant()
        v_id = request.args.get("vehicle", type=int)
        vehicles = Vehicle.query.filter_by(tenant_id=t).order_by(Vehicle.placa).all()
        if v_id and not any(v.id == v_id for v in vehicles):
            abort(404)
        fq = TrafficFine.query.filter_by(tenant_id=t)
        cq = Contract.query.filter_by(tenant_id=t)
        if v_id:
            fq = fq.filter_by(vehicle_id=v_id)
            cq = cq.filter_by(vehicle_id=v_id)
        fs = fq.order_by(TrafficFine.happened_at.desc()).all()
        cs = [c for c in cq.order_by(Contract.id.desc()).all() if c.vehicle and c.vehicle.tenant_id == t and c.driver and c.driver.tenant_id == t and normalized(c.status) in ("assinado", "ativo", "encerrado", "finalizado")]
        return render_template("fines_deposits.html", vehicles=vehicles, v_id=v_id, fines=[
            (f, fine_summary(f, events(t, fid=f.id))) for f in fs],
            contracts=[(c, balance(events(t, cid=c.id))) for c in cs],
            total=sum((balance(events(t, cid=c.id)) for c in cs), ZERO), csrf=csrf())

    @app.route("/multas/nova", methods=["GET", "POST"])
    @login_required
    def fine_new():
        t = tenant()
        vehicles = Vehicle.query.filter_by(tenant_id=t).order_by(Vehicle.placa).all()
        if request.method == "GET":
            return render_template("fine_new.html", vehicles=vehicles, csrf=csrf(), extracted="", values=request.args)
        check()
        if request.form.get("action") == "ocr":
            name, data = evidence("notification")
            if not name:
                abort(400, "Selecione um documento.")
            try:
                txt = extract_text(FileStorage(stream=BytesIO(data), filename=name), document_type="fine") or ""
            except Exception:
                txt = ""
            parsed = parse_fine_notice(txt)
            values = request.form.to_dict()
            filled, warnings = [], []
            plate = parsed.pop("plate", None)
            if plate:
                matches = [v for v in vehicles if re.sub(r"[^A-Z0-9]", "", (v.placa or "").upper()) == plate]
                if len(matches) == 1:
                    parsed["vehicle"] = str(matches[0].id)
                else:
                    warnings.append(f"Placa lida: {plate}. Não há correspondência única entre os veículos desta locadora.")
            labels = {"vehicle": "Veículo", "happened": "Data e hora da infração", "agency": "Órgão autuador",
                "auto": "Auto de infração", "description": "Descrição", "amount": "Valor original",
                "identification_due": "Prazo de indicação", "payment_due": "Prazo de pagamento"}
            for key, value in parsed.items():
                if not values.get(key, "").strip():
                    values[key] = value
                    filled.append(labels[key])
                elif values[key].strip() != value:
                    warnings.append(f"{labels[key]}: o valor já preenchido foi preservado; confira com o documento.")
            if not values.get("payment_due") and "payment_due" not in parsed:
                warnings.append("Prazo de pagamento não identificado. A data de defesa ou de indicação não é o vencimento.")
            return render_template("fine_new.html", vehicles=vehicles, csrf=csrf(), extracted=txt[:12000],
                values=values, ocr_attempted=True, ocr_filled=filled, ocr_warnings=warnings)
        lock(t)
        v = Vehicle.query.filter_by(tenant_id=t, id=request.form.get("vehicle", type=int)).first_or_404()
        try:
            raw = field("happened", 16)
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", raw):
                raise ValueError()
            happened = datetime.fromisoformat(raw)
        except ValueError:
            abort(400, "Informe data e hora da infração.")
        if happened > now():
            abort(400, "Infração futura.")
        agency = field("agency", 150).upper()
        auto = re.sub(r"\s+", "", field("auto", 80)).upper()
        if TrafficFine.query.filter_by(tenant_id=t, agency=agency, auto_number=auto).first():
            abort(409, "Auto já registrado.")
        owner_id = historical_owner(t, v.id, happened.date())
        name, data = evidence("notification")
        f = TrafficFine(tenant_id=t, vehicle_id=v.id, plate=v.placa, investor_id=owner_id,
            agency=agency, auto_number=auto, happened_at=happened, description=field("description", 500),
            amount=money(request.form.get("amount")), identification_due=civil("identification_due", False),
            payment_due=civil("payment_due", False), created_at=now(), created_by=current_user.id)
        f.notification_key = save_document(t, name, data)
        f.notification_name = name
        db.session.add(f)
        commit(f.notification_key)
        return redirect(url_for("fine_detail", fid=f.id))

    @app.route("/multas/<int:fid>", methods=["GET", "POST"])
    @login_required
    def fine_detail(fid):
        t = tenant()
        if request.method == "POST":
            check()
            lock(t)
        f = get_fine(t, fid)
        options = candidates(t, f.vehicle_id, f.happened_at) if not f.contract_id else []
        if request.method == "POST":
            if f.contract_id:
                abort(409, "Vínculo já confirmado.")
            c = next((c for c in options if c.id == request.form.get("contract", type=int)), None)
            if not c or request.form.get("confirmed") != "1":
                abort(400, "Confirme o contrato vigente na infração.")
            f.contract_id, f.driver_id, f.linked_at, f.linked_by = c.id, c.driver_id, now(), current_user.id
            commit()
            return redirect(url_for("fine_detail", fid=fid))
        rows = events(t, fid=fid)
        return render_template("fine_detail.html", f=f, candidates=options, contract=get_contract(t, f.contract_id) if f.contract_id else None,
            rows=rows, reversed_ids={r.reversal_of for r in rows if r.kind == "estorno"},
            summary=fine_summary(f, rows), allocations=allocations(t, rows), csrf=csrf(), nonce=uuid.uuid4().hex, today=now().date(),
            types=TYPES)

    @app.route("/caucoes/<int:cid>")
    @login_required
    def deposit_detail(cid):
        t = tenant()
        c = get_contract(t, cid)
        rows = events(t, cid=cid)
        return render_template("deposit_detail.html", c=c, rows=deposit_history(rows), balance=balance(rows),
            reversed_ids={r.reversal_of for r in rows if r.kind == "estorno"}, types=TYPES, categories=CATEGORIES,
            allocations=allocations(t, rows), reimbursements=[e for e in rows if e.kind=="repasse_caucao" or (e.kind=="estorno" and e.allocation_id)],
            csrf=csrf(), nonce=uuid.uuid4().hex, today=now().date())

    @app.route("/multas-caucao/movimento", methods=["POST"])
    @login_required
    def deposit_movement():
        check()
        t = tenant()
        lock(t)
        nonce = field("nonce", 32)
        if not re.fullmatch("[a-f0-9]{32}", nonce):
            abort(400)
        existing = DepositEvent.query.filter_by(tenant_id=t, nonce=nonce).first()
        if existing:
            flash("Movimentação já registrada.", "info")
            return redirect(url_for("fines_deposits"))
        fid, cid = request.form.get("fine", type=int), request.form.get("contract", type=int)
        kind = field("kind", 30)
        if kind not in TYPES or kind in ("estorno", "repasse_caucao"):
            abort(400)
        f = get_fine(t, fid) if fid else None
        if f:
            if cid and cid != f.contract_id:
                abort(400, "Contrato incompatível.")
            cid = f.contract_id
        c = get_contract(t, cid) if cid else None
        if kind in ("recebimento", "devolucao", "abatimento") and not c:
            abort(400, "Contrato obrigatório.")
        if kind in ("cobranca_multa", "quitacao_multa", "identificacao") and not f:
            abort(400)
        if f and kind not in ("abatimento", "cobranca_multa", "quitacao_multa", "identificacao"):
            abort(400)
        if f and kind in ("cobranca_multa", "identificacao", "abatimento") and not c:
            abort(409, "Confirme o vínculo do contrato antes.")
        if c and normalized(c.status) not in ("assinado", "ativo", "encerrado", "finalizado"):
            abort(409, "Contrato não elegível.")
        amount = ZERO if kind == "identificacao" else money(request.form.get("amount"))
        reason = field("reason", 500)
        effective = civil("effective")
        if effective > now().date():
            abort(400, "Data futura.")
        category = "multa" if f and kind == "abatimento" else field("category", 20, False) or None
        dest = field("destination", 20, False) or None
        owner_id = None
        if kind == "abatimento":
            if category not in CATEGORIES or (category == "multa" and not f) or dest not in ("locadora", "proprietario", "orgao"):
                abort(400, "Informe categoria, destino e vínculo da multa quando aplicável.")
            permitted_deduction(c, category)
            if dest == "proprietario":
                owner_id = f.investor_id if f else historical_owner(t, c.vehicle_id, effective)
                if not owner_id:
                    abort(409, "Proprietário histórico não comprovado.")
        else:
            category = dest = None
        if kind in ("abatimento", "devolucao") and amount > balance(events(t, cid=cid)):
            abort(409, "Saldo insuficiente.")
        if f:
            if kind in ("cobranca_multa", "abatimento") and owner_adjustment_conflict(t, f.id):
                abort(409, "Multa já descontada do repasse do proprietário.")
            summ = fine_summary(f, events(t, fid=f.id))
            if kind in ("cobranca_multa", "abatimento") and amount > summ["remaining"]:
                abort(409, "Valor superior ao saldo da multa.")
            if kind == "quitacao_multa" and (summ["settled"] or amount > f.amount):
                abort(409, "Quitação já registrada ou valor superior ao original.")
            if kind == "identificacao" and summ["identified"]:
                abort(409, "Identificação já registrada.")
        name, data = evidence("receipt")
        if kind in ("quitacao_multa", "abatimento", "identificacao") and not name:
            abort(400, "Comprovante obrigatório.")
        event = DepositEvent(tenant_id=t, contract_id=cid, fine_id=fid, kind=kind, category=category, destination=dest,
            amount=amount, effective_date=effective, reason=reason, created_at=now(), created_by=current_user.id, nonce=nonce, investor_id=owner_id)
        event.receipt_key = save_document(t, name, data)
        event.receipt_name = name
        db.session.add(event)
        commit(event.receipt_key)
        return redirect(url_for("fine_detail", fid=fid) if fid else url_for("deposit_detail", cid=cid))

    @app.route("/multas-caucao/movimento/<int:eid>/estornar", methods=["POST"])
    @login_required
    def deposit_reverse(eid):
        check()
        t = tenant()
        lock(t)
        old = DepositEvent.query.filter_by(tenant_id=t, id=eid).first_or_404()
        if old.kind == "estorno" or DepositEvent.query.filter_by(tenant_id=t, reversal_of=eid).first():
            abort(409, "Movimentação já estornada.")
        if old.kind == "abatimento" and any(r.kind == "repasse_caucao" and r.allocation_id == old.id for r in active(events(t, cid=old.contract_id))):
            abort(409, "Estorne primeiro o ressarcimento registrado.")
        if old.kind == "recebimento" and old.amount > balance(events(t, cid=old.contract_id)):
            abort(409, "Estorne antes os abatimentos ou devoluções correspondentes.")
        reason = field("reason", 500)
        db.session.add(DepositEvent(tenant_id=t, contract_id=old.contract_id, fine_id=old.fine_id, kind="estorno",
            amount=old.amount, reason=reason, effective_date=now().date(), created_at=now(), created_by=current_user.id,
            reversal_of=eid, investor_id=old.investor_id, allocation_id=old.allocation_id, nonce=uuid.uuid4().hex))
        commit()
        return redirect(url_for("fine_detail", fid=old.fine_id) if old.fine_id else url_for("deposit_detail", cid=old.contract_id))

    @app.route("/multas-caucao/ressarcimento/<int:eid>", methods=["POST"])
    @login_required
    def deposit_reimburse(eid):
        check()
        t = tenant()
        lock(t)
        old = DepositEvent.query.filter_by(tenant_id=t, id=eid, kind="abatimento", destination="proprietario").first_or_404()
        nonce = field("nonce", 32)
        if not re.fullmatch("[a-f0-9]{32}", nonce):
            abort(400)
        if DepositEvent.query.filter_by(tenant_id=t, nonce=nonce).first():
            return redirect(url_for("deposit_detail", cid=old.contract_id))
        a = next((a for a in allocations(t, events(t, cid=old.contract_id)) if a["event"].id == eid), None)
        amount = money(request.form.get("amount"))
        if not a or amount > a["pending"]:
            abort(409, "Ressarcimento superior ao saldo disponível.")
        effective = civil("effective")
        if not old.effective_date <= effective <= now().date():
            abort(400, "Data incompatível com a movimentação.")
        reason = field("reason", 500)
        name, data = evidence("receipt")
        if not name:
            abort(400, "Comprovante de transferência obrigatório.")
        e = DepositEvent(tenant_id=t, contract_id=old.contract_id, fine_id=old.fine_id, investor_id=old.investor_id,
            allocation_id=eid, kind="repasse_caucao", amount=amount, effective_date=effective, reason=reason,
            created_at=now(), created_by=current_user.id, nonce=nonce)
        e.receipt_key = save_document(t, name, data)
        e.receipt_name = name
        db.session.add(e)
        commit(e.receipt_key)
        return redirect(url_for("deposit_detail", cid=old.contract_id))

    def download(key, name):
        if not key:
            abort(404)
        try:
            data = storage.download(key)
        except storage_not_found:
            abort(404)
        res = send_file(BytesIO(data), mimetype="application/octet-stream", as_attachment=True, download_name=name or "documento")
        res.headers["Cache-Control"] = "private, no-store"
        res.headers["X-Content-Type-Options"] = "nosniff"
        return res

    @app.route("/multas-caucao/anexo/<kind>/<int:rid>")
    @login_required
    def fine_document(kind, rid):
        t = tenant()
        if kind == "multa":
            f = get_fine(t, rid)
            return download(f.notification_key, f.notification_name)
        if kind != "movimento":
            abort(404)
        e = DepositEvent.query.filter_by(tenant_id=t, id=rid).first_or_404()
        return download(e.receipt_key, e.receipt_name)

    @app.route("/portal-motorista/multas-caucao")
    @driver_required
    def driver_fines_deposits():
        t, d = g.portal_access.tenant_id, g.portal_access.driver_id
        fines = TrafficFine.query.filter_by(tenant_id=t, driver_id=d).order_by(TrafficFine.happened_at.desc()).all()
        contracts = Contract.query.filter_by(tenant_id=t, driver_id=d).order_by(Contract.id.desc()).all()
        return render_template("portal_fines_deposits.html", role="motorista", fines=[
            (f, fine_summary(f, events(t, fid=f.id))) for f in fines],
            deposits=[(c, balance(events(t, cid=c.id)), deposit_history(events(t, cid=c.id))) for c in contracts if c.caucao or events(t, cid=c.id)],
            fine_docs={f.id:[e for e in active(events(t,fid=f.id)) if e.kind in ("cobranca_multa","quitacao_multa","identificacao") and e.receipt_key] for f in fines}, types=TYPES, categories=CATEGORIES)

    @app.route("/portal-proprietario/multas-caucao")
    @owner_required
    def owner_fines_deposits():
        t, i = g.portal_access.tenant_id, g.portal_access.investor_id
        # Exige também vínculo atual; não vaza dados de frota transferida nem caução integral do motorista.
        ids = [v.id for v in Vehicle.query.filter_by(tenant_id=t, investor_id=i).all()]
        fines = TrafficFine.query.filter(TrafficFine.tenant_id == t, TrafficFine.investor_id == i,
            TrafficFine.vehicle_id.in_(ids or [-1])).order_by(TrafficFine.happened_at.desc()).all()
        cids = [c.id for c in Contract.query.filter(Contract.tenant_id == t, Contract.vehicle_id.in_(ids or [-1])).all()]
        owner_events = DepositEvent.query.filter(DepositEvent.tenant_id == t, DepositEvent.investor_id == i,
            DepositEvent.contract_id.in_(cids or [-1])).order_by(DepositEvent.id).all()
        return render_template("portal_fines_deposits.html", role="proprietario", owner_allocations=allocations(t, owner_events), owner_transfers=[e for e in active(owner_events) if e.kind=="repasse_caucao"],
            fines=[(f, fine_summary(f, events(t, fid=f.id))) for f in fines], deposits=[], types=TYPES, categories=CATEGORIES)

    @app.route("/portal-proprietario/multas-caucao/comprovante/<int:rid>")
    @owner_required
    def owner_deposit_document(rid):
        t, i = g.portal_access.tenant_id, g.portal_access.investor_id
        e = DepositEvent.query.filter_by(tenant_id=t, investor_id=i, id=rid, kind="repasse_caucao").first_or_404()
        c = get_contract(t, e.contract_id)
        Vehicle.query.filter_by(tenant_id=t, investor_id=i, id=c.vehicle_id).first_or_404()
        return download(e.receipt_key, e.receipt_name)

    @app.route("/portal-motorista/multas-caucao/anexo/<kind>/<int:rid>")
    @driver_required
    def driver_fine_document(kind, rid):
        t, d = g.portal_access.tenant_id, g.portal_access.driver_id
        if kind == "multa":
            f = TrafficFine.query.filter_by(tenant_id=t, driver_id=d, id=rid).first_or_404()
            return download(f.notification_key, f.notification_name)
        if kind != "movimento":
            abort(404)
        e = DepositEvent.query.filter_by(tenant_id=t, id=rid).first_or_404()
        Contract.query.filter_by(tenant_id=t, driver_id=d, id=e.contract_id).first_or_404()
        if e.kind not in ("recebimento", "abatimento", "devolucao", "cobranca_multa", "quitacao_multa", "identificacao"):
            abort(404)
        return download(e.receipt_key, e.receipt_name)

    return TrafficFine, DepositEvent
