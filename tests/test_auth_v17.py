import unittest, time, json
from unittest.mock import patch, MagicMock
from app import create_app
from models.securite import reset_limits
from models.codes import consommer, verifier_reset, consommer_reset, digest, CodeErreur, creer_code

class AuthV17(unittest.TestCase):
    def setUp(self):
        reset_limits(); self.app=create_app({'SECRET_KEY':'v'*64,'TESTING':True}); self.c=self.app.test_client()
    def post(self,url,d):
        csrf=self.c.get('/api/auth/csrf').json['csrf_token'];return self.c.post('/api/auth/'+url,json=d,headers={'X-CSRF-Token':csrf})
    def pending(self,usage='reset',age=0):
        with self.c.session_transaction() as s:s['verification']={'email':'test@example.org','usage':usage,'nonce':'nonce','issued':time.time()-age}
    def test_common_template(self):
        for p in ('connexion','inscription','verification','mot-de-passe-oublie','reinitialisation'):
            r=self.c.get('/'+p);self.assertIn(b'auth-v17.css',r.data);self.assertNotIn(b'class="sidebar"',r.data)
            if p in ('connexion','inscription','mot-de-passe-oublie','verification','reinitialisation'):
                self.assertIn(b'auth-v22.css',r.data);self.assertIn(b'auth-illustration-v22.webp',r.data)
                self.assertIn(b'id="auth-form"',r.data);self.assertIn(b'id="submit-auth"',r.data)
                if p in ('connexion','inscription','mot-de-passe-oublie'):self.assertIn(b'name="email"',r.data)
                if p in ('connexion','inscription'):self.assertIn(b'name="mot_de_passe"',r.data)
                if p=='mot-de-passe-oublie':self.assertIn(b'Recevoir un code',r.data)
                if p=='verification':
                    self.assertEqual(r.data.count(b'class="otp-digit"'),6)
                    for marker in (b'id="expiry"',b'id="expiry-bar"',b'id="resend"',b'Recommencer la demande'):self.assertIn(marker,r.data)
                if p=='inscription':
                    for name in ('nom','prenom','confirmation'):self.assertIn(f'name="{name}"'.encode(),r.data)
                if p=='reinitialisation':
                    for marker in (b'name="mot_de_passe"',b'name="confirmation"',b'id="rule-length"',b'id="rule-match"',b'minlength="12"',b'data-grant="0"'):self.assertIn(marker,r.data)
                    self.assertIn(b'disabled',r.data)
        self.pending();r=self.c.get('/verification');self.assertEqual(r.data.count(b'class="otp-digit"'),6);self.assertIn(b'3 minutes',r.data)
    def test_reset_requires_verified_code(self):
        self.pending();self.assertEqual(self.post('reset',{'code':'123456','mot_de_passe':'long-password-123','confirmation':'long-password-123'}).status_code,400)
    def test_recovery_flow(self):
        with patch('controllers.auth_controller.rechercher_par_email',return_value={'id':9,'statut':'actif'}),patch('controllers.auth_controller.creer_code',return_value='nonce'):
            self.assertEqual(self.post('oubli',{'email':'test@example.org'}).status_code,200)
        with patch('controllers.auth_controller.verifier_reset',return_value='grant') as v:
            self.assertTrue(self.post('verifier',{'code':'123456'}).json['reset_verified']);v.assert_called_once_with('test@example.org','123456','nonce')
        with self.c.session_transaction() as s:self.assertNotIn('verification',s);self.assertEqual(s['reset_grant']['nonce'],'grant')
        self.assertEqual(self.post('renvoyer',{}).status_code,400)
        r=self.c.get('/reinitialisation');self.assertEqual(r.status_code,200);self.assertNotIn(b'data-grant="0"',r.data)
        with patch('controllers.auth_controller.consommer_reset',return_value=9) as c,patch('controllers.auth_controller.journal'):
            self.assertEqual(self.post('reset',{'mot_de_passe':'new-password-123','confirmation':'new-password-123'}).status_code,200);self.assertEqual(c.call_args.args[:2],('test@example.org','grant'))
        r=self.c.get('/reinitialisation-confirmee');self.assertEqual(r.status_code,200)
        for marker in (b'auth-v22.css',b'auth-illustration-v22.webp',b'class="notice success"',b'class="primary" href="/connexion"'):self.assertIn(marker,r.data)
        self.assertNotIn(b'id="auth-form"',r.data)
        self.assertEqual(self.post('reset',{'mot_de_passe':'new-password-123','confirmation':'new-password-123'}).status_code,400)
    def test_signup_confirmation(self):
        self.pending('inscription')
        with patch('controllers.auth_controller.consommer',return_value=9),patch('controllers.auth_controller.rechercher_par_id',return_value={'id':9}),patch('controllers.auth_controller.journal'):
            self.assertTrue(self.post('verifier',{'code':'123456'}).json['inscription_confirmee'])
        self.assertEqual(self.c.get('/inscription-confirmee').status_code,200);self.assertEqual(self.c.get('/api/auth/session').status_code,401)
    def test_confirmation_not_accessible_directly(self):
        for p in ('inscription-confirmee','reinitialisation-confirmee'):self.assertEqual(self.c.get('/'+p).status_code,302)
    def test_resend_delay(self):
        self.pending();self.assertEqual(self.post('renvoyer',{}).status_code,429)
        self.pending(age=61)
        with patch('controllers.auth_controller.rechercher_par_email',return_value={'id':9,'statut':'actif'}),patch('controllers.auth_controller.creer_code',return_value='new'):
            r=self.post('renvoyer',{});self.assertEqual(r.status_code,200);self.assertGreaterEqual(r.json['remaining'],179)
        with self.c.session_transaction() as s:self.assertEqual(s['verification']['nonce'],'new')
    def test_expired_timer_after_reload(self):
        self.pending(age=181);self.assertIn(b'data-remaining="0"',self.c.get('/verification').data)
    def test_code_sql_expiration_and_limit(self):
        with self.app.app_context():
            for valid,attempts in ((0,0),(1,3)):
                db=MagicMock();cur=db.cursor.return_value.__enter__.return_value;cur.fetchone.return_value={'valide':valid,'tentatives':attempts}
                with patch('models.codes.get_connection',return_value=db),self.assertRaises(CodeErreur):consommer('test@example.org','reset','123456',MagicMock(),'nonce')
    def test_wrong_code_increments(self):
        with self.app.app_context():
            db=MagicMock();cur=db.cursor.return_value.__enter__.return_value;cur.fetchone.return_value={'valide':1,'tentatives':2,'id':1,'donnees':json.dumps({'_nonce':'nonce'}),'code_hash':digest('test@example.org','reset','111111')}
            with patch('models.codes.get_connection',return_value=db),self.assertRaises(CodeErreur):consommer('test@example.org','reset','123456',MagicMock(),'nonce')
            self.assertTrue(any('tentatives=tentatives+1' in c.args[0] for c in cur.execute.call_args_list));db.commit.assert_called_once()
    def test_reset_grant_exchange_and_consumption(self):
        with self.app.app_context():
            db=MagicMock();cur=db.cursor.return_value.__enter__.return_value;cur.fetchone.side_effect=[{'valide':1,'tentatives':0,'id':1,'donnees':json.dumps({'_nonce':'nonce','id':9}),'code_hash':digest('test@example.org','reset','123456')},{'id':9}]
            with patch('models.codes.get_connection',return_value=db):g=verifier_reset('test@example.org','123456','nonce')
            update=[c for c in cur.execute.call_args_list if 'UPDATE codes_verification SET code_hash' in c.args[0]][0];self.assertIn('INTERVAL 3 MINUTE',update.args[0]);payload=json.loads(update.args[1][1]);self.assertTrue(payload['_reset_verified']);self.assertNotEqual(g,'nonce');self.assertFalse(any('DELETE FROM' in c.args[0] for c in cur.execute.call_args_list))
            cur.reset_mock();cur.fetchone.side_effect=None;cur.fetchone.return_value={'valide':1,'id':1,'donnees':json.dumps(payload),'code_hash':digest('test@example.org','reset',g)}
            with patch('models.codes.get_connection',return_value=db):self.assertEqual(consommer_reset('test@example.org',g,lambda c,d:d['id']),9)
            self.assertTrue(any('DELETE FROM' in c.args[0] for c in cur.execute.call_args_list));cur.fetchone.return_value=None
            with patch('models.codes.get_connection',return_value=db),self.assertRaises(CodeErreur):consommer_reset('test@example.org',g,MagicMock())
    def test_code_creation_sql_three_minutes(self):
        with self.app.app_context():
            db=MagicMock();cur=db.cursor.return_value.__enter__.return_value;cur.fetchone.return_value=None
            with patch('models.codes.get_connection',return_value=db),patch('models.codes.envoyer') as mail:creer_code('test@example.org','inscription',{})
            self.assertTrue(any('INTERVAL 3 MINUTE' in c.args[0] for c in cur.execute.call_args_list));self.assertRegex(mail.call_args.args[1],r'^\d{6}$')
