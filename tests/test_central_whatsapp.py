import unittest
from unittest.mock import patch, Mock
from types import SimpleNamespace
from services.communication_service import CommunicationService, CommunicationError

class CentralTests(unittest.TestCase):
    def test_shared_sender_and_legacy(self):
        env={'FF_WA_TENANTS':'2,3','FF_WA_ACCESS_TOKEN':'test-token','FF_WA_PHONE_NUMBER_ID':'123','META_APP_SECRET':'secret','FF_WA_VERIFY_TOKEN':'verify'}
        with patch.dict('os.environ',env,clear=True), patch('services.communication_service.requests.post') as post:
            post.return_value=Mock(ok=True); post.return_value.json.return_value={'messages':[{'id':'wamid.test'}]}
            for tenant in (2,3):
                integration=SimpleNamespace(tenant_id=tenant,tipo='whatsapp',configuracao='{"provider":"web"}')
                self.assertNotIn('access_token',CommunicationService.parse_config(integration))
                result=CommunicationService().send_whatsapp(phone='5511999999999',message='test',integration=integration,purpose='acesso_portal_motorista',template_name='acesso_portal_motorista',template_parameters=[str(tenant),'Locadora','https://app.frotafaciltech.com.br/portal-motorista/ativar/test'])
                self.assertEqual(result.status,'ACEITA_META')
                self.assertIn('/123/messages',post.call_args.args[0]); self.assertEqual(post.call_args.kwargs['json']['template']['components'][0]['parameters'][0]['text'],str(tenant))
                with self.assertRaises(CommunicationError): CommunicationService().send_whatsapp(phone='55',message='test',integration=integration)
            other=SimpleNamespace(tenant_id=4,tipo='whatsapp',configuracao='{}')
            self.assertEqual(CommunicationService().send_whatsapp(phone='55',message='test',integration=other).provider,'whatsapp_web')
            self.assertEqual(post.call_count,2)

    def test_new_tenant_without_integration(self):
        env={'FF_WA_TENANTS':'7','FF_WA_ACCESS_TOKEN':'test-token','FF_WA_PHONE_NUMBER_ID':'123','META_APP_SECRET':'secret','FF_WA_VERIFY_TOKEN':'verify'}
        with patch.dict('os.environ',env,clear=True), patch('services.communication_service.requests.post') as post:
            post.return_value=Mock(ok=True); post.return_value.json.return_value={'messages':[{'id':'wamid.new'}]}
            for tenant,mode in [(7,None),(8,'central')]:
                effective=CommunicationService.effective_integration(None,tenant,mode)
                cfg=CommunicationService.parse_config(effective)
                self.assertEqual(cfg['provider'],'business')
                self.assertEqual(cfg['contract_template_name'],'envio_contrato')
                self.assertNotIn('access_token',cfg)
                result=CommunicationService().send_whatsapp(phone='5511999999999',message='test',integration=effective,purpose='contrato',template_name=cfg['contract_template_name'],template_parameters=['nome','ctr','carro','placa','https://app.frotafaciltech.com.br/contrato-publico/test'])
                self.assertEqual(result.status,'ACEITA_META')
            off=CommunicationService.effective_integration(None,7,'off')
            with self.assertRaises(CommunicationError):
                CommunicationService().send_whatsapp(phone='55',message='test',integration=off,template_name='approved')
            own=CommunicationService.effective_integration(None,7,'own')
            self.assertEqual(CommunicationService().send_whatsapp(phone='55',message='test',integration=own).provider,'whatsapp_web')
            self.assertIsNone(CommunicationService.effective_integration(None,9))
            self.assertEqual(post.call_count,2)

    def test_central_template_override_and_legacy(self):
        with patch.dict('os.environ',{'FF_WA_TENANTS':'2','FF_WA_CONTRACT_TEMPLATE_NAME':'central_contract'},clear=True):
            original=SimpleNamespace(tenant_id=2,tipo='whatsapp',ativo=True,configuracao='{"contract_template_name":"legacy","provider":"business"}')
            self.assertEqual(CommunicationService.parse_config(original)['contract_template_name'],'central_contract')
            own=CommunicationService.effective_integration(original,2,'own')
            self.assertEqual(CommunicationService.parse_config(own)['contract_template_name'],'legacy')
            self.assertNotIn('central_contract',original.configuracao)
