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
                result=CommunicationService().send_whatsapp(phone='5511999999999',message='test',integration=integration,template_name='approved',template_parameters=[str(tenant)])
                self.assertEqual(result.status,'ACEITA_META')
                self.assertIn('/123/messages',post.call_args.args[0]); self.assertEqual(post.call_args.kwargs['json']['template']['components'][0]['parameters'][0]['text'],str(tenant))
                with self.assertRaises(CommunicationError): CommunicationService().send_whatsapp(phone='55',message='test',integration=integration)
            other=SimpleNamespace(tenant_id=4,tipo='whatsapp',configuracao='{}')
            self.assertEqual(CommunicationService().send_whatsapp(phone='55',message='test',integration=other).provider,'whatsapp_web')
            self.assertEqual(post.call_count,2)
