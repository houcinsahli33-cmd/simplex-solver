import unittest
from app import create_app
from models.securite import reset_limits

class TestDesignV3(unittest.TestCase):
    def setUp(self):
        reset_limits()
        self.client=create_app({'SECRET_KEY':'v'*64,'TESTING':True}).test_client()
    def solve(self,C,A,b,signes):
        token=self.client.get('/api/auth/csrf').json['csrf_token']
        r=self.client.post('/api/simplex/resoudre',json={'C':C,'A':A,'b':b,'signes':signes},headers={'X-CSRF-Token':token})
        self.assertEqual(r.status_code,200)
        return r.json
    def test_vues_graphiques_deux_variables(self):
        r=self.solve([800,600],[[1,1],[15,10]],[50,600],['<=','<='])
        self.assertEqual(r['z'],34000)
        for key in ['domaine','evolution']:
            self.assertTrue(r['vues_graphiques'][key].startswith('data:image/png;base64,'))
        self.assertTrue(r['graphique'].startswith('data:image/png;base64,'))
        self.assertGreaterEqual(len(r['vues_graphiques']['legende']),4)
    def test_vues_graphiques_trois_variables(self):
        r=self.solve([1,2,3],[[1,1,1]],[5],['<='])
        self.assertEqual(r['z'],15)
        self.assertNotIn('domaine',r['vues_graphiques'])
        self.assertTrue(r['vues_graphiques']['evolution'].startswith('data:image/png;base64,'))
    def test_vues_graphiques_irrealisable(self):
        r=self.solve([1,1],[[1,1],[1,1]],[1,2],['<=','>='])
        self.assertEqual(r['statut'],'irrealisable')
        self.assertIn('domaine',r['vues_graphiques'])
    def test_css_v3_chargee(self):
        self.assertIn(b'catalogue-v3.css',self.client.get('/nouveau').data)
        with self.client.get('/static/css/catalogue-v3.css') as response:
            self.assertEqual(response.status_code,200)
