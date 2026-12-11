import base64
import io
import unittest
from app import create_app
from models.securite import reset_limits

class TestGraphV5(unittest.TestCase):
    def setUp(self):
        reset_limits()
        self.c=create_app({'SECRET_KEY':'v'*64,'TESTING':True}).test_client()
        self.p={'C':[5,6],'A':[[2,1],[23,4],[6,7]],'b':[10,6,12],'signes':['<=']*3,'type_optimisation':'MAX'}
        self.headers={'X-CSRF-Token':self.c.get('/api/auth/csrf').json['csrf_token']}
    def post(self,url,p=None):return self.c.post(url,json=self.p if p is None else p,headers=self.headers)
    def test_graph_theme_and_result(self):
        r=self.post('/api/simplex/resoudre').json
        self.assertEqual(r['graphique_version'],11);self.assertEqual(r['x'],[0,1.5]);self.assertEqual(r['z'],9)
        v=r['vues_graphiques'];self.assertEqual(v['legende'][0]['couleur'],'#7528ed')
        self.assertEqual(v['legende'][1]['couleur'],'#f28b22')
        for key in ['domaine','evolution']:
            self.assertTrue(base64.b64decode(v[key].split(',')[1]).startswith(b'\x89PNG'))
    def test_download_pdf(self):
        with self.post('/api/simplex/export-pdf') as r:
            self.assertEqual(r.status_code,200);self.assertEqual(r.mimetype,'application/pdf')
            self.assertIn('attachment',r.headers['Content-Disposition']);self.assertIn('simplex-resultats.pdf',r.headers['Content-Disposition']);self.assertTrue(r.data.startswith(b'%PDF-'))
    def test_pdf_csrf(self):self.assertEqual(self.c.post('/api/simplex/export-pdf',json=self.p).status_code,403)
    def test_pdf_invalid(self):self.assertEqual(self.post('/api/simplex/export-pdf',{**self.p,'C':[True,2]}).status_code,400)
    def test_pdf_infeasible(self):
        p={**self.p,'C':[1,1],'A':[[1,1],[1,1]],'b':[1,2],'signes':['<=','>=']}
        with self.post('/api/simplex/export-pdf',p) as r:self.assertEqual(r.status_code,200);self.assertTrue(r.data.startswith(b'%PDF-'))
    def test_graph_page_assets(self):
        for url in ('/resultats','/graphique'):
            data=self.c.get(url).data;self.assertIn(b'graph-v5.css',data);self.assertIn(b'public-v4.js',data)
        self.assertNotIn(b'graph-v5.css',self.c.get('/nouveau').data)
