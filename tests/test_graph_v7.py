import unittest
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from models.simplex import resoudre, graphique
from models.presentation import style_graphique
from app import create_app
from models.securite import reset_limits

class TestGraphV7(unittest.TestCase):
    def setUp(self):
        reset_limits()
        self.client=create_app({'SECRET_KEY':'v'*64,'TESTING':True}).test_client()
        self.headers={'X-CSRF-Token':self.client.get('/api/auth/csrf').json['csrf_token']}
    def solve(self,p):
        response=self.client.post('/api/simplex/resoudre',json=p,headers=self.headers)
        self.assertEqual(response.status_code,200)
        return response.json
    def test_equality_segment(self):
        r=self.solve(dict(C=[1,120],A=[[12,8],[14,34],[67,30]],b=[20,50,50],signes=['<=','>=','=']))
        self.assertEqual(r['statut'],'optimal');self.assertAlmostEqual(r['z'],200)
        types=[v['type'] for v in r['vues_graphiques']['legende'] if v['label'].startswith('Domaine')]
        self.assertEqual(types,['segment'])
    def test_polygon_is_colored(self):
        c=[800,600];a=[[1,1],[15,10]];b=[50,600];s=['<=','<=']
        r=resoudre(c,a,b,s);f=graphique(c,a,b,s,r,afficher=False)
        try:
            style_graphique(f,c,r)
            p=next(p for p in f.axes[0].patches if p.get_label().startswith('Domaine'))
            self.assertAlmostEqual(p.get_facecolor()[-1],.32)
            self.assertAlmostEqual(r.z,34000)
        finally:plt.close(f)
    def test_no_fake_domain(self):
        r=self.solve(dict(C=[1,1],A=[[1,1],[1,1]],b=[1,2],signes=['<=','>=']))
        self.assertEqual(r['statut'],'irrealisable')
        self.assertFalse(any(v['type'] in ('zone','segment') for v in r['vues_graphiques']['legende']))
    def test_single_point(self):
        r=self.solve(dict(C=[1,1],A=[[1,0],[0,1]],b=[1,2],signes=['=','=']))
        self.assertTrue(any(v['label'].startswith('Point admissible') and v['type']=='point' for v in r['vues_graphiques']['legende']))
    def test_modal_hooks(self):
        js=self.client.get('/static/js/public-v4.js').get_data(as_text=True)
        self.assertIn('dialog.showModal()',js);self.assertIn('dialog.close()',js)
        self.assertIn('initialMode:selected',js);self.assertIn('enlarge.focus({preventScroll:true})',js)
