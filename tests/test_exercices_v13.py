import unittest
from pathlib import Path
from app import create_app
from models.exercices_pedagogiques import EXERCICES_GUIDES
from models.securite import reset_limits

class TestExercicesV13(unittest.TestCase):
    def setUp(self):
        reset_limits();self.c=create_app({'SECRET_KEY':'t'*64,'TESTING':True}).test_client()
        self.headers={'X-CSRF-Token':self.c.get('/api/auth/csrf').json['csrf_token']}
    def test_photos(self):
        names=[p['image'] for p in EXERCICES_GUIDES]
        self.assertEqual(len(set(names)),4)
        for n in names:
            self.assertTrue((Path(__file__).resolve().parents[1]/'static/images/v4'/f'{n}.jpg').is_file())
    def test_modal(self):
        html=self.c.get('/exercices').get_data(as_text=True)
        self.assertIn('ex-statement-pdf',html);self.assertIn('Télécharger PDF',html);self.assertIn('data-close',html)
    def test_statement_exports(self):
        for p in EXERCICES_GUIDES:
            r=self.c.post('/api/simplex/export-enonce',json=p,headers=self.headers)
            self.assertEqual(r.status_code,200);self.assertTrue(r.data.startswith(b'%PDF'));self.assertIn('attachment',r.headers['Content-Disposition'])
    def test_statement_security(self):
        p=EXERCICES_GUIDES[0]
        self.assertEqual(self.c.post('/api/simplex/export-enonce',json=p).status_code,403)
        self.assertEqual(self.c.post('/api/simplex/export-enonce',json={**p,'C':[True,2]},headers=self.headers).status_code,400)
        self.assertEqual(self.c.post('/api/simplex/export-enonce',json={**p,'description':[]},headers=self.headers).status_code,400)
