import unittest
import numpy as np
from models.simplex import resoudre

class TestPivotV18(unittest.TestCase):
    def test_max_plus_negatif(self):
        r = resoudre([3,5], [[1,1]], [4], ['<='], 'MAX', 'classique')
        self.assertEqual(r.historique[0].entrante, 1)
        np.testing.assert_allclose(r.historique[0].tableau[-1,:2], [-3,-5])
        np.testing.assert_allclose(r.x,[0,4]); self.assertEqual(r.z,20)
        self.assertEqual(r.pivots,1)

    def test_min_plus_positif_convention_directe(self):
        r = resoudre([-3,-5], [[1,1]], [4], ['<='], 'MIN', 'classique')
        self.assertEqual(r.historique[0].entrante,1)
        np.testing.assert_allclose(r.historique[0].tableau[-1,:2],[-3,-5])
        np.testing.assert_allclose(r.x,[0,4]); self.assertEqual(r.z,-20)

    def test_grand_m_priorite_sur_constante(self):
        r = resoudre([100,5], [[1,2],[1,1]], [2,4], ['>=','<='], 'MAX','grand_m')
        self.assertEqual(r.historique[0].entrante,1)
        self.assertEqual(r.statut,'optimal'); self.assertAlmostEqual(r.z,400)

    def test_grand_m_egalite_departage_constante(self):
        r = resoudre([3,5], [[1,1],[1,1]], [2,4], ['>=','<='], 'MAX','grand_m')
        self.assertEqual(r.historique[0].entrante,1)
        self.assertEqual(r.statut,'optimal'); self.assertAlmostEqual(r.z,20)

    def test_deux_phases(self):
        r = resoudre([3,5], [[1,2],[1,1]], [2,4], ['>=','<='], 'MAX','deux_phases')
        self.assertEqual(r.historique[0].phase,'Phase I')
        self.assertEqual(r.historique[0].entrante,1)
        self.assertEqual(r.statut,'optimal'); self.assertAlmostEqual(r.z,20)

    def test_egalite_choix_deterministe(self):
        r = resoudre([5,5], [[1,1]], [4], ['<='])
        self.assertEqual(r.historique[0].entrante,0)
        self.assertTrue(r.solutions_multiples)

    def test_cycle_bland_secours(self):
        r = resoudre([10,-57,-9,-24], [[.5,-5.5,-2.5,9],[.5,-1.5,-.5,1],[1,0,0,0]], [0,0,1], ['<=']*3)
        self.assertEqual(r.statut,'optimal'); self.assertAlmostEqual(r.z,1)
        self.assertTrue(any('Bland' in e.note for e in r.historique))
        self.assertTrue(r.degenerescence)

    def test_boucherie_min_deux_methodes(self):
        for m in ('grand_m','deux_phases'):
            r=resoudre([800,600],[[1,1],[15,10],[1,1]],[50,600,40],['<=','<=','>='],'MIN',m)
            self.assertEqual(r.statut,'optimal'); np.testing.assert_allclose(r.x,[0,40]); self.assertAlmostEqual(r.z,24000)

    def test_api_choisit_x2(self):
        from app import create_app
        from models.securite import reset_limits
        reset_limits()
        c=create_app({'SECRET_KEY':'t'*64,'TESTING':True}).test_client()
        token=c.get('/api/auth/csrf').json['csrf_token']
        r=c.post('/api/simplex/resoudre',json={'C':[3,5],'A':[[1,1]],'b':[4],'signes':['<='],'type_optimisation':'MAX','methode':'classique'},headers={'X-CSRF-Token':token})
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json['historique'][0]['entrante'],1)
        self.assertEqual(r.json['z'],20)
