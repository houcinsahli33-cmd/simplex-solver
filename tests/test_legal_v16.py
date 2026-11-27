import os
import unittest
from unittest.mock import patch, MagicMock
from app import create_app
from models.securite import reset_limits

class TestLegalV16(unittest.TestCase):
    def setUp(self):
        reset_limits()
        self.sent=[]
        self.app=create_app({'SECRET_KEY':'v'*64,'TESTING':True,'CONTACT_TRANSPORT':self.sent.append})
        self.c=self.app.test_client()
        self.token=self.c.get('/api/auth/csrf').json['csrf_token']
        self.data={'nom':'Étudiant','email':'etudiant@example.org','sujet':'Exercice','message':'Question sur le pivot.'}
    def post(self,data=None):
        return self.c.post('/api/contact',json=self.data if data is None else data,headers={'X-CSRF-Token':self.token})
    def test_dialogs_and_assets(self):
        html=self.c.get('/').get_data(as_text=True)
        for name in ('privacy','terms','contact'):
            self.assertIn('data-legal="'+name+'"',html)
            self.assertIn('id="legal-'+name+'"',html)
        self.assertIn('transmis au serveur Flask',html)
        for url in ('/static/css/legal-v16.css','/static/js/legal-v16.js'):
            with self.c.get(url) as r:self.assertEqual(r.status_code,200)
        self.assertNotIn('legal-v16.css',self.c.get('/a-propos').get_data(as_text=True))
    def test_csrf(self):
        self.assertEqual(self.c.post('/api/contact',json=self.data).status_code,403)
        self.assertFalse(self.sent)
    def test_validation(self):
        for invalid in ({**self.data,'email':'invalid'}, {**self.data,'message':'court'}, {**self.data,'sujet':'a\nb'}):
            self.assertEqual(self.post(invalid).status_code,400)
        self.assertFalse(self.sent)
    def test_delivery_and_limit(self):
        for _ in range(3):self.assertEqual(self.post().status_code,200)
        self.assertEqual(len(self.sent),3)
        self.assertEqual(self.post().status_code,429)
    def test_no_config(self):
        self.app.config.pop('CONTACT_TRANSPORT')
        with patch.dict(os.environ,{'BREVO_API_KEY':'','BREVO_SENDER_EMAIL':'','CONTACT_RECEIVER_EMAIL':''}):
            self.assertEqual(self.post().status_code,503)
    def test_brevo_payload_and_error(self):
        self.app.config.pop('CONTACT_TRANSPORT')
        import json
        with patch.dict(os.environ,{'BREVO_API_KEY':'test-key','BREVO_SENDER_EMAIL':'sender@example.org','CONTACT_RECEIVER_EMAIL':'team@example.org'}), patch('models.contact.urlopen') as send:
            send.return_value.__enter__.return_value.status=201
            self.assertEqual(self.post({**self.data,'to':'other@example.org'}).status_code,200)
            payload=json.loads(send.call_args.args[0].data)
            self.assertEqual(payload['to'],[{'email':'team@example.org'}])
            self.assertEqual(payload['replyTo'],{'email':self.data['email']})
            send.side_effect=OSError('secret')
            r=self.post();self.assertEqual(r.status_code,503);self.assertNotIn('secret',r.json['message'])
