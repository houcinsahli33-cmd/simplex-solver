import unittest
from pathlib import Path
from unittest.mock import patch
from app import create_app
from controllers.auth_controller import stamp

class TestPublicDesignV4(unittest.TestCase):
    def setUp(self):
        self.app = create_app({'SECRET_KEY':'v'*64,'TESTING':True,'ADMIN_ENTRY_PATH':'/administration-privee'})
        self.c = self.app.test_client()
    def test_six_public_pages(self):
        for route in ('/','/nouveau','/modelisation','/standard','/resolution','/resultats'):
            with self.subTest(route=route):
                html=self.c.get(route)
                self.assertEqual(html.status_code,200)
                self.assertIn(b'public-v4.css',html.data)
                self.assertIn(b'public-v4.js',html.data)
                self.assertNotIn(b'class="sidebar"',html.data)
                self.assertIn(b'v4-header',html.data)
                self.assertIn(b'v4-footer',html.data)
    def test_other_public_no_sidebar(self):
        for route in ('/cours','/exercices','/a-propos','/graphique'):
            r=self.c.get(route); self.assertEqual(r.status_code,200)
            self.assertNotIn(b'class="sidebar"',r.data)
            self.assertIn(b'v4-header',r.data)
    def test_auth_template_retained(self):
        for route in ('/connexion','/inscription','/verification','/mot-de-passe-oublie','/reinitialisation'):
            r=self.c.get(route); self.assertIn(b'auth-form',r.data);self.assertNotIn(b'public-v4.js',r.data)
    def test_private_react_layout(self):
        user={'id':1,'nom':'Test','prenom':'Test','email':'test@example.org','role':'utilisateur','statut':'actif','mot_de_passe':'hash'}
        with self.app.app_context(): fingerprint=stamp('hash')
        with self.c.session_transaction() as s:s['utilisateur_id']=1;s['auth_stamp']=fingerprint
        with patch('controllers.auth_controller.rechercher_session',side_effect=lambda *_:user.copy()):
            for route in ('/compte','/historique'):
                r=self.c.get(route);self.assertEqual(r.status_code,200);self.assertIn(b'espace-v20.css',r.data);self.assertNotIn(b'class="sidebar"',r.data)
            self.assertEqual(self.c.get('/admin').status_code,403)
            self.assertIn(b'data-vue="login"',self.c.get('/administration-privee').data)
    def test_local_assets(self):
        root=Path(__file__).resolve().parents[1]
        for path in [root/'static/css/public-v4.css',root/'static/js/public-v4.js',*(root/'static/images/v4').glob('*')]:
            with self.c.get('/'+path.relative_to(root).as_posix()) as r:self.assertEqual(r.status_code,200,str(path))
    def test_math_reference_actual(self):
        csrf=self.c.get('/api/auth/csrf').json['csrf_token']
        r=self.c.post('/api/simplex/resoudre',json={'C':[12,8],'A':[[4,4],[6,3],[2,6]],'b':[1400,1800,1800],'signes':['<=']*3,'type_optimisation':'MAX'},headers={'X-CSRF-Token':csrf})
        self.assertEqual(r.status_code,200);self.assertEqual(r.json['statut'],'optimal');self.assertAlmostEqual(r.json['z'],3800);self.assertAlmostEqual(r.json['x'][0],250);self.assertAlmostEqual(r.json['x'][1],100)
