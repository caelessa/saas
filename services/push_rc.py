"""Opt-in Web Push: test only, authenticated portal recipients."""
import os, json, secrets, hmac, hashlib, base64
from datetime import datetime, timedelta
from urllib.parse import urlsplit
from flask import request, session, jsonify, abort
from pywebpush import webpush, WebPushException

def valid_subscription(s):
    try:
        u = urlsplit(s['endpoint'])
        host = u.hostname or ''
        allowed = host in ('fcm.googleapis.com', 'updates.push.services.mozilla.com', 'web.push.apple.com') or host.endswith('.push.apple.com') or host.endswith('.notify.windows.com')
        if not (allowed and u.scheme == 'https' and not u.username and not u.password and u.port in (None,443) and not u.fragment and len(s['endpoint']) <= 2048): return False
        for key, size in [('p256dh',65),('auth',16)]:
            v=s['keys'][key]; raw=base64.urlsafe_b64decode(v+'='*(-len(v)%4))
            if len(raw)!=size: return False
        return True
    except (KeyError,TypeError,ValueError,AttributeError): return False

def register_push(app, db, driver_required, owner_required, latest_km):
    class PushDevice(db.Model):
        __tablename__='ff_push_device'
        id=db.Column(db.Integer,primary_key=True)
        endpoint_hash=db.Column(db.String(64),unique=True,nullable=False)
        tenant_id=db.Column(db.Integer,nullable=False,index=True)
        role=db.Column(db.String(20),nullable=False)
        recipient=db.Column(db.Integer,nullable=False)
        access_id=db.Column(db.Integer,nullable=False)
        subscription=db.Column(db.Text,nullable=False)
        last_test=db.Column(db.DateTime)
        status=db.Column(db.String(30))
    def handler(role):
        prefix='driver_portal' if role=='motorista' else 'owner'
        tenant=int(session[prefix+'_tenant_id'])
        recipient=int(session['driver_portal_driver_id' if role=='motorista' else 'owner_investor_id'])
        access=int(session['driver_access_id' if role=='motorista' else 'owner_access_id'])
        token_key='ff_push_csrf_'+role
        public=os.getenv('VAPID_PUBLIC_KEY',''); private=os.getenv('VAPID_PRIVATE_KEY',''); subject=os.getenv('VAPID_SUBJECT','')
        if request.method=='GET':
            session.setdefault(token_key,secrets.token_urlsafe(32))
            r=jsonify(public=public,ready=bool(public and private and subject),csrf=session[token_key]); r.headers['Cache-Control']='no-store'; return r
        if not session.get(token_key) or not hmac.compare_digest(session[token_key],request.headers.get('X-Push-CSRF','')): abort(403)
        if request.content_length is None or request.content_length>8192: abort(413)
        data=request.get_json(silent=True) or {}; sub=data.get('subscription')
        if not valid_subscription(sub): return jsonify(error='Dispositivo incompatível.'),400
        digest=hashlib.sha256(sub['endpoint'].encode()).hexdigest()
        row=PushDevice.query.filter_by(endpoint_hash=digest).first()
        action=data.get('action')
        own=row and (row.tenant_id,row.role,row.recipient,row.access_id)==(tenant,role,recipient,access)
        if action=='status':
            return jsonify(active=bool(own))
        if action=='disable':
            if own: db.session.delete(row); db.session.commit()
            return jsonify(ok=True)
        if not (public and private and subject): return jsonify(error='VAPID não configurado.'),503
        if action=='enable':
            if row and not own: return jsonify(error='Dispositivo vinculado a outro acesso. Desative a inscrição no navegador e tente novamente.'),409
            if not row:
                row=PushDevice(endpoint_hash=digest,tenant_id=tenant,role=role,recipient=recipient,access_id=access); db.session.add(row)
            row.subscription=json.dumps(sub); row.status='ativo'; db.session.commit(); return jsonify(ok=True)
        if action not in ('test','test_km') or not own or (action=='test_km' and role!='motorista'): abort(403)
        rid=latest_km(tenant,recipient) if action=='test_km' else None
        if action=='test_km' and not rid: return jsonify(error='Nenhuma solicitação pendente. Gere pelo administrativo.'),409
        now=datetime.utcnow()
        if row.last_test and now-row.last_test<timedelta(seconds=60): return jsonify(error='Aguarde 60 segundos.'),429
        row.last_test=now; row.status='enviando'; db.session.commit()
        try:
            # Fixed, non-sensitive payload. No user-supplied URLs or message text.
            webpush(subscription_info=json.loads(row.subscription),data=json.dumps({'title':'Frota Fácil','body':'Teste: abra a solicitação de foto do painel.' if action=='test_km' else 'Notificações ativadas com sucesso!','url':f'/portal-motorista/push-painel/{rid}' if action=='test_km' else '/portal-'+('motorista' if role=='motorista' else 'proprietario')}),vapid_private_key=private,vapid_claims={'sub':subject},ttl=86400,timeout=10)
            row.status='aceito'; db.session.commit(); return jsonify(ok=True)
        except WebPushException as exc:
            code=exc.response.status_code if exc.response is not None else 0
            if code in (404,410): db.session.delete(row)
            else: row.status='falha'
            db.session.commit(); return jsonify(error='Serviço push recusou o envio. Verifique a configuração ou reinscreva o dispositivo.'),502
        except Exception:
            row.status='falha'; db.session.commit(); return jsonify(error='Falha no envio push.'),502
    app.add_url_rule('/portal-motorista/push','ff_driver_push',driver_required(lambda:handler('motorista')),methods=['GET','POST'])
    app.add_url_rule('/portal-proprietario/push','ff_owner_push',owner_required(lambda:handler('proprietario')),methods=['GET','POST'])

    def send_driver_push(tenant, recipient, access, rid):
        rows=PushDevice.query.filter_by(tenant_id=tenant,role='motorista',recipient=recipient,access_id=access).all()
        private=os.getenv('VAPID_PRIVATE_KEY',''); subject=os.getenv('VAPID_SUBJECT','')
        accepted=failed=0
        for row in rows:
            try:
                if not private or not subject: raise ValueError('VAPID')
                webpush(subscription_info=json.loads(row.subscription),data=json.dumps({'body':'Envie a foto do painel e a quilometragem.','url':f'/portal-motorista/push-painel/{rid}'}),vapid_private_key=private,vapid_claims={'sub':subject},ttl=86400,timeout=5)
                row.status='aceito'; accepted+=1
            except WebPushException as exc:
                failed+=1
                if exc.response is not None and exc.response.status_code in (404,410): db.session.delete(row)
                else: row.status='falha'
            except Exception:
                failed+=1; row.status='falha'
        db.session.commit()
        app.logger.info('Push KM tenant=%s request=%s accepted=%s failed=%s',tenant,rid,accepted,failed)
        return accepted,failed
    return send_driver_push
