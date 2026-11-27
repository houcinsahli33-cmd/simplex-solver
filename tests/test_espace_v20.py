import unittest
from unittest.mock import patch
from app import create_app
from models.securite import reset_limits

class EspacesV20(unittest.TestCase):
    def setUp(self):
        reset_limits()
        self.app=create_app({'SECRET_KEY':'x'*64,'TESTING':True,'ADMIN_ENTRY_PATH':'/administration-test-v20'})
        self.c=self.app.test_client()
        self.user={'id':1,'nom':'User','prenom':'Test','email':'user@example.org','role':'utilisateur','statut':'actif'}
        self.admin={'id':2,'nom':'Admin','prenom':'Test','email':'admin@example.org','role':'administrateur','statut':'actif'}
        self.db={1:self.user,2:self.admin}
        self.addCleanup(patch.stopall)
        patch('controllers.auth_controller.rechercher_session',side_effect=lambda id:{**self.db[id],'mot_de_passe':'hash'+str(id)}).start()
        patch('controllers.auth_controller.authentifier',side_effect=lambda email,p:next((u.copy() for u in self.db.values() if u['email']==email and p=='example-password'),None)).start()
        patch('controllers.auth_controller.actualiser_connexion').start()
        patch('controllers.auth_controller.journal').start()
        self.config=patch('controllers.auth_controller.configuration',return_value={'double_auth':False}).start()
    def post(self,mode,route,d,token=None):
        prefix='/api/admin/auth/' if mode=='admin' else '/api/auth/'
        if token is None:token=self.c.get(prefix+'csrf').json['csrf_token']
        return self.c.post(prefix+route,json=d,headers={'X-CSRF-Token':token})
    def login(self,mode,u):return self.post(mode,'connexion',{'email':u['email'],'mot_de_passe':'example-password'})
    def test_admin_private_route(self):
        self.assertEqual(self.c.get('/admin').status_code,404)
        r=self.c.get('/administration-test-v20');self.assertIn(b'data-vue="login"',r.data);self.assertEqual(r.headers['Cache-Control'],'no-store')
        self.assertNotIn(b'administration-test-v20',self.c.get('/').data)
        self.assertEqual(self.c.get('/administration-privee').status_code,404)
    def test_roles_at_login(self):
        self.assertEqual(self.login('user',self.admin).status_code,401)
        self.assertEqual(self.login('admin',self.user).status_code,401)
    def test_sessions_independent(self):
        self.assertEqual(self.login('user',self.user).status_code,200)
        self.assertEqual(self.c.get('/api/admin/stats').status_code,401)
        self.assertEqual(self.login('admin',self.admin).status_code,200)
        self.assertEqual(self.c.get('/api/auth/session').json['utilisateur']['id'],1)
        self.assertEqual(self.c.get('/api/admin/auth/session').json['utilisateur']['id'],2)
        self.assertIn(b'data-vue="dashboard"',self.c.get('/administration-test-v20').data)
        self.assertNotIn(b'href="/admin"',self.c.get('/').data)
        self.assertEqual(self.post('admin','deconnexion',{}).status_code,200)
        self.assertEqual(self.c.get('/api/admin/auth/session').status_code,401)
        self.assertEqual(self.c.get('/api/auth/session').status_code,200)
    def test_admin_only_session_not_user(self):
        self.assertEqual(self.login('admin',self.admin).status_code,200)
        self.assertEqual(self.c.get('/api/profil').status_code,401)
        self.assertEqual(self.c.get('/compte').status_code,302)
        self.assertEqual(self.c.get('/api/auth/session').status_code,401)
    def test_cookie_replay_rejected(self):
        self.login('user',self.user)
        self.c.set_cookie('simplex_admin_v20',self.c.get_cookie('session').value)
        self.assertEqual(self.c.get('/api/admin/auth/session').status_code,401)
        self.login('admin',self.admin)
        self.c.set_cookie('session',self.c.get_cookie('simplex_admin_v20').value)
        self.assertEqual(self.c.get('/api/auth/session').status_code,401)
    def test_csrf_separated(self):
        self.login('user',self.user);self.login('admin',self.admin)
        token=self.c.get('/api/auth/csrf').json['csrf_token']
        self.assertEqual(self.post('admin','deconnexion',{},token).status_code,403)
        self.assertEqual(self.c.get('/api/admin/auth/session').status_code,200)
    def test_admin_otp_respected(self):
        self.config.return_value={'double_auth':True}
        with patch('controllers.auth_controller.creer_code',return_value='nonce'):
            r=self.login('admin',self.admin);self.assertTrue(r.json['verification'])
        self.assertEqual(self.c.get('/api/admin/auth/session').status_code,401)
        with patch('controllers.auth_controller.consommer',return_value=2),patch('controllers.auth_controller.rechercher_par_id',return_value=self.admin):
            self.assertEqual(self.post('admin','verifier',{'code':'123456'}).status_code,200)
        self.assertEqual(self.c.get('/api/admin/auth/session').json['utilisateur']['id'],2)
        self.assertEqual(self.c.get('/api/auth/session').status_code,401)
    def test_blocked_admin_session_revoked(self):
        self.login('admin',self.admin);self.admin['statut']='bloque'
        self.assertEqual(self.c.get('/api/admin/auth/session').status_code,401)
    def test_reject_invalid_private_path(self):
        with self.assertRaises(RuntimeError):create_app({'SECRET_KEY':'x'*64,'ADMIN_ENTRY_PATH':'/connexion'})
    def test_real_stats_api(self):
        self.login('admin',self.admin)
        with patch('controllers.espace.lire',side_effect=[{'utilisateurs':12,'resolutions':3,'cours':7,'exercices':4},[]]):
            r=self.c.get('/api/admin/stats');self.assertEqual(r.status_code,200);self.assertEqual(r.json['utilisateurs'],12)
    def test_user_interface(self):
        self.login('user',self.user)
        r=self.c.get('/compte');self.assertIn(b'espace.js?v=210',r.data);self.assertIn(b'data-uid="1"',r.data)
        self.assertIn(b'data-uid="1"',self.c.get('/exercices').data)
        self.assertNotIn(b'data-mode="admin"',r.data)
