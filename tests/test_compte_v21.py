import unittest, os, io, base64
from unittest.mock import patch, MagicMock
from PIL import Image
from werkzeug.security import generate_password_hash
from app import create_app
from controllers.auth_controller import stamp
from controllers.compte_v21 import exercice_hash
from models.exercices_pedagogiques import EXERCICES_GUIDES
from models.securite import reset_limits, limite

class CompteV21(unittest.TestCase):
    def setUp(self):
        reset_limits();self.app=create_app({'SECRET_KEY':'z'*64,'TESTING':True});self.c=self.app.test_client()
        self.password='long-password-123';self.hash=generate_password_hash(self.password,method='pbkdf2:sha256:1000');self.user={'id':7,'role':'utilisateur','statut':'actif','email':'old@example.org','nom':'Test','prenom':'User','mot_de_passe':self.hash}
        self.addCleanup(patch.stopall)
        patch('controllers.auth_controller.rechercher_session',side_effect=lambda id:self.user.copy()).start()
        with self.app.app_context(): st=stamp(self.hash)
        with self.c.session_transaction() as s:s.update(utilisateur_id=7,auth_stamp=st,csrf_token='token')
        self.headers={'X-CSRF-Token':'token'}
    def post(self,path,data):return self.c.post(path,json=data,headers=self.headers)
    def test_protected(self):
        c=self.app.test_client();self.assertEqual(c.get('/api/progression').status_code,401);self.assertEqual(c.get('/api/admin/support').status_code,401)
        self.assertEqual(self.c.post('/api/support',json={}).status_code,403)
        self.assertEqual(self.c.get('/api/admin/support').status_code,401)
    def test_progression(self):
        p=EXERCICES_GUIDES[0];k=exercice_hash(p)
        with patch('controllers.compte_v21.lire',return_value=[]),patch('controllers.compte_v21.ecrire') as w:
            self.assertEqual(self.post('/api/progression',{'exercice':p,'termine':True}).status_code,200);self.assertEqual(w.call_args.args[1],(7,k))
            self.assertEqual(self.post('/api/progression',{'exercice':{**p,'C':[4,5]},'termine':True}).status_code,400)
            self.assertEqual(self.post('/api/progression',{'exercice':p,'termine':False}).status_code,200);self.assertIn('DELETE',w.call_args.args[0])
        with patch('controllers.compte_v21.lire',side_effect=[[{'exercice_hash':k}],[]]):self.assertEqual(len(self.c.get('/api/progression').json),1)
    def test_photo(self):
        b=io.BytesIO();Image.new('RGB',(300,200),'red').save(b,'PNG')
        with patch('controllers.compte_v21.ecrire') as w:
            self.assertEqual(self.post('/api/profil/photo',{'image':base64.b64encode(b.getvalue()).decode()}).status_code,200)
            data=w.call_args.args[1][1];im=Image.open(io.BytesIO(data));self.assertEqual(im.format,'JPEG');self.assertEqual(im.size,(256,171))
            self.assertEqual(self.post('/api/profil/photo',{'image':'not base64'}).status_code,400)
    def test_email_request(self):
        with patch('controllers.compte_v21.lire',side_effect=[self.user,None]),patch('controllers.compte_v21.creer_code',return_value='nonce') as mail:
            self.assertEqual(self.post('/api/profil/email',{'email':'new@example.org','mot_de_passe':self.password}).status_code,200);self.assertEqual(mail.call_args.args[:2],('new@example.org','email_change'))
        with self.c.session_transaction() as s:self.assertEqual(s['email_change']['nonce'],'nonce')
    def test_email_requires_code(self):
        self.assertEqual(self.post('/api/profil/email/verifier',{'code':'123456','mot_de_passe':self.password}).status_code,400)
    def test_email_consumption(self):
        with self.c.session_transaction() as s:s['email_change']={'email':'new@example.org','nonce':'nonce'}
        with self.app.app_context(): st=stamp(self.hash)
        cur=MagicMock();cur.rowcount=1
        def consume(email,usage,code,action,nonce):
            self.assertEqual((email,usage,code,nonce),('new@example.org','email_change','123456','nonce'));action(cur,{'id':7,'ancien':self.user['email'],'stamp':st})
        with patch('controllers.compte_v21.lire',return_value=self.user),patch('controllers.compte_v21.consommer',side_effect=consume),patch('controllers.compte_v21.journal'):
            self.assertEqual(self.post('/api/profil/email/verifier',{'code':'123456','mot_de_passe':self.password}).status_code,200)
        self.assertIn('UPDATE utilisateurs',cur.execute.call_args.args[0]);self.assertEqual(self.c.get('/api/auth/session').status_code,401)
    def test_delete_confirmation(self):
        self.assertEqual(self.c.delete('/api/profil',json={'confirmation':'no'},headers=self.headers).status_code,400)
        with patch('controllers.compte_v21.lire',return_value=self.user),patch('controllers.compte_v21.get_connection') as db:
            cur=db.return_value.cursor.return_value.__enter__.return_value;cur.rowcount=1
            self.assertEqual(self.c.delete('/api/profil',json={'confirmation':'SUPPRIMER','mot_de_passe':self.password},headers=self.headers).status_code,200)
            self.assertIn('DELETE FROM utilisateurs',cur.execute.call_args_list[0].args[0]);db.return_value.commit.assert_called_once()
    def test_support(self):
        with patch('controllers.compte_v21.ecrire') as w:
            self.assertEqual(self.post('/api/support',{'sujet':'Question','message':'Une question pédagogique.'}).status_code,201);self.assertEqual(w.call_args.args[1][0],7)
            self.assertEqual(self.post('/api/support',{'sujet':'','message':'court'}).status_code,400)
    def test_sql_limit(self):
        self.app.config['RATE_LIMIT_SQL']=True
        with self.app.test_request_context('/'):
            with patch('models.securite.get_connection') as db:
                cur=db.return_value.cursor.return_value.__enter__.return_value
                import time
                cur.fetchone.return_value={'debut':int(time.time()),'compteur':2}
                self.assertFalse(limite('test',2,60));self.assertTrue(limite('test',3,60))
                self.assertTrue(any('FOR UPDATE' in c.args[0] for c in cur.execute.call_args_list))
    def test_prod_config(self):
        with patch.dict(os.environ,{'SIMPLEX_PRODUCTION':'1','SESSION_COOKIE_SECURE':'0'}):
            with self.assertRaises(RuntimeError):create_app({'SECRET_KEY':'x'*64})
    def test_health(self):
        with patch('database.connexion.get_connection') as db:
            db.return_value.cursor.return_value.__enter__.return_value.fetchone.return_value={'nom':'v21'}
            self.assertEqual(self.app.test_client().get('/healthz').status_code,200)
