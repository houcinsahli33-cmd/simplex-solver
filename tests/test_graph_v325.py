import unittest
from types import SimpleNamespace
import numpy as np
from models.graphique3d import geometry, render

class TestGraphV325(unittest.TestCase):
    def test_example(self):
        A=[[3,3,2],[4,3,3],[4,3,4]];b=[5,7,10];r=SimpleNamespace(statut='optimal',x=[0,5/3,0],z=35/3)
        g,png=render(A,b,['<=']*3,r)
        self.assertEqual(g['rank'],3);self.assertEqual(len(g['planes']),3)
        p=np.array(g['vertices'])*g['scale'];self.assertTrue(np.all(p@np.array(A).T<=np.array(b)+1e-7))
        np.testing.assert_allclose(np.array(g['optimum'])*g['scale'],r.x)
        self.assertEqual([i+1 for i,x in enumerate(np.array(A)@r.x-np.array(b)) if abs(x)<1e-8],[1])
        self.assertTrue(png.startswith('data:image/png;base64,'))
        for plane,row,rhs in zip(g['planes'],A,b):
            np.testing.assert_allclose((np.array(plane['points'])*g['scale'])@row,rhs,atol=1e-7)
    def test_infeasible(self):
        g=geometry([[1,0,0],[1,0,0]],[1,2],['<=','>='],SimpleNamespace(statut='irrealisable',x=None))
        self.assertFalse(g['vertices']);self.assertIsNone(g['optimum'])
    def test_segment(self):
        g=geometry([[1,0,0],[0,1,0],[0,0,1]],[1,1,2],['=','=','<='],SimpleNamespace(statut='optimal',x=[1,1,2],z=2))
        self.assertEqual(g['rank'],1);self.assertEqual(len(g['faces'][0]),2)
    def test_unbounded_clipped(self):
        g=geometry([[1,0,0]],[1],['>='],SimpleNamespace(statut='non_borne',x=None,point_admissible=[1,0,0]))
        self.assertEqual(g['rank'],3);self.assertIsNone(g['optimum'])
