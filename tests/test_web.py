import unittest
from unittest.mock import patch
from app import create_app
from models.securite import reset_limits
from models.codes import digest
from controllers.auth_controller import stamp

class TestWeb(unittest.TestCase):
    def setUp(self):
        reset_limits(); self.app=create_app({'SECRET_KEY':'a'*64,'TESTING':True});self.c=self.app.test_client()
        self.p={'C':[800,600],'A':[[1,1],[15,10]],'b':[50,600],'signes':['<=','<='],'type_optimisation':'MAX'}
    def post(self,url,data):
        token=self.c.get('/api/auth/csrf').json['csrf_token'];return self.c.post(url,json=data,headers={'X-CSRF-Token':token})
    def test_public_pages(self):
        for p in ('/','/nouveau','/modelisation','/standard','/resolution','/graphique','/resultats','/cours','/exercices','/a-propos','/connexion','/inscription','/verification','/mot-de-passe-oublie','/reinitialisation'):
            self.assertEqual(self.c.get(p).status_code,200,p)
    def test_csrf(self):self.assertEqual(self.c.post('/api/simplex/resoudre',json=self.p).status_code,403)
    def test_calcul_public(self):
        r=self.post('/api/simplex/resoudre',self.p);self.assertEqual(r.status_code,200);self.assertEqual(r.json['z'],34000);self.assertTrue(r.json['graphique'].startswith('data:image/png;base64,'));self.assertGreater(len(r.json['historique']),1)
    def test_grand_m(self):
        p={**self.p,'A':self.p['A']+[[1,1]],'b':[50,600,40],'signes':['<=','<=','>='],'methode':'grand_m','type_optimisation':'MIN'};r=self.post('/api/simplex/resoudre',p);self.assertAlmostEqual(r.json['z'],24000)
    def test_deux_phases(self):
        p={**self.p,'A':self.p['A']+[[1,1]],'b':[50,600,40],'signes':['<=','<=','>='],'methode':'deux_phases'};self.assertAlmostEqual(self.post('/api/simplex/resoudre',p).json['z'],34000)
    def test_validation(self):self.assertEqual(self.post('/api/simplex/resoudre',{**self.p,'C':[True,2]}).status_code,400)
    def test_protection_anonyme(self):
        for p in ('/api/historique','/api/profil','/api/admin/stats','/api/admin/utilisateurs','/api/admin/contenus','/api/admin/journaux','/api/admin/parametres'):self.assertEqual(self.c.get(p).status_code,401,p)
        self.assertEqual(self.c.get('/compte').status_code,302)
    def test_non_admin(self):
        u={'id':9,'nom':'Test','prenom':'Test','email':'test@example.org','role':'utilisateur','statut':'actif','mot_de_passe':'hash'}
        with self.app.app_context(): fingerprint=stamp('hash')
        with self.c.session_transaction() as s:s['utilisateur_id']=9;s['auth_stamp']=fingerprint
        with patch('controllers.auth_controller.rechercher_session',side_effect=lambda *_:u.copy()):
            self.assertEqual(self.c.get('/admin').status_code,403);self.assertEqual(self.c.get('/api/admin/stats').status_code,401);self.assertEqual(self.c.get('/compte').status_code,200)
    def test_session_revoquee(self):
        with self.c.session_transaction() as s:s['utilisateur_id']=9;s['auth_stamp']='ancien'
        with patch('controllers.auth_controller.rechercher_session',return_value={'statut':'actif','mot_de_passe':'nouveau'}):self.assertEqual(self.c.get('/api/auth/session').status_code,401)
    def test_inscription_validation(self):self.assertEqual(self.post('/api/auth/inscription',{'email':'test@example.org','mot_de_passe':'court','confirmation':'court'}).status_code,400)
    def test_code_session(self):
        with self.app.app_context():self.assertNotEqual(digest('a@example.org','reset','123456'),digest('a@example.org','inscription','123456'))
        self.assertEqual(self.post('/api/auth/verifier',{'code':'123456'}).status_code,400)
    def test_connexion_simulee(self):
        u={'id':2,'nom':'Test','prenom':'Test','email':'test@example.org','role':'utilisateur','statut':'actif'}
        with patch('controllers.auth_controller.authentifier',return_value=u),patch('controllers.auth_controller.rechercher_session',side_effect=lambda *_:{**u,'mot_de_passe':'hash'}),patch('controllers.auth_controller.actualiser_connexion'),patch('controllers.auth_controller.journal'),patch('controllers.auth_controller.configuration',return_value={'double_auth':False}):
            r=self.post('/api/auth/connexion',{'email':u['email'],'mot_de_passe':'exemple'});self.assertEqual(r.status_code,200);self.assertNotIn('mot_de_passe',r.json['utilisateur']);self.assertTrue(self.c.get('/api/auth/session').json['connecte']);self.assertEqual(self.post('/api/auth/deconnexion',{}).status_code,200);self.assertEqual(self.c.get('/api/auth/session').status_code,401)
    def test_inscription_mail_simule(self):
        with patch('controllers.auth_controller.rechercher_par_email',return_value=None),patch('controllers.auth_controller.creer_code',return_value='nonce') as send:
            r=self.post('/api/auth/inscription',{'email':'test@example.org','nom':'Nom','prenom':'Prénom','mot_de_passe':'mot-de-passe-long','confirmation':'mot-de-passe-long'});self.assertEqual(r.status_code,200);self.assertTrue(send.called);self.assertNotIn('mot-de-passe-long',str(send.call_args));
        with self.c.session_transaction() as s:self.assertEqual(s['verification']['nonce'],'nonce')
if __name__=='__main__':unittest.main()
