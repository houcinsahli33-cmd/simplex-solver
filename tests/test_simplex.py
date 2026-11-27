import unittest
import tempfile
from pathlib import Path
import numpy as np
from models.simplex import resoudre, graphique


class TestSimplexe(unittest.TestCase):
    def test_boucherie(self):
        r=resoudre([800,600],[[1,1],[15,10]],[50,600],['<=']*2)
        self.assertEqual(r.statut,'optimal'); np.testing.assert_allclose(r.x,[20,30]); self.assertAlmostEqual(r.z,34000)
        self.assertFalse(r.solutions_multiples)

    def test_min_grand_m_et_deux_phases(self):
        for methode in ('grand_m','deux_phases','auto'):
            with self.subTest(methode=methode):
                r=resoudre([800,600],[[1,1],[15,10],[1,1]],[50,600,40],['<=','<=','>='],'MIN',methode)
                self.assertEqual(r.statut,'optimal'); np.testing.assert_allclose(r.x,[0,40]); self.assertAlmostEqual(r.z,24000)

    def test_quatre_variables(self):
        r=resoudre([2,3,5,6],[[5,8,4,3],[6,8,3,4],[8,7,5,2]],[7,6,8],['<=']*3)
        self.assertEqual(r.statut,'optimal'); np.testing.assert_allclose(r.x,[0,0,10/7,3/7]); self.assertAlmostEqual(r.z,68/7)

    def test_dernier_terminal(self):
        r=resoudre([800,600],[[15,10],[20,40]],[30,8],['<=']*2)
        np.testing.assert_allclose(r.x,[.4,0]); self.assertAlmostEqual(r.z,320); self.assertEqual(r.pivots,1)

    def test_irrealisable(self):
        for m in ('grand_m','deux_phases'):
            r=resoudre([1],[[1],[1]],[2,1],['>=','<='],'MAX',m)
            self.assertEqual(r.statut,'irrealisable')

    def test_non_borne(self):
        for m in ('grand_m','deux_phases'):
            r=resoudre([1],[[1]],[2],['>='],'MAX',m)
            self.assertEqual(r.statut,'non_borne'); self.assertGreater(r.rayon[0],0)
        self.assertEqual(resoudre([1],[[-1]],[0],['<=']).statut,'non_borne')
        self.assertEqual(resoudre([-1],[[1]],[2],['>='],'MIN').statut,'non_borne')

    def test_multiples(self):
        r=resoudre([1,1],[[1,1]],[2],['<=']); self.assertTrue(r.solutions_multiples)
        self.assertFalse(np.allclose(r.x,r.autre_solution)); self.assertAlmostEqual(sum(r.autre_solution),2)

    def test_cout_reduit_nul_mais_unique(self):
        r=resoudre([1,0],[[1,1],[0,1]],[1,0],['<=','<='])
        self.assertEqual(r.statut,'optimal'); self.assertFalse(r.solutions_multiples); self.assertTrue(r.degenerescence)

    def test_degenerescence(self):
        r=resoudre([1,1],[[1,0],[0,1],[1,1]],[1,1,1],['<=']*3)
        self.assertTrue(r.degenerescence); self.assertAlmostEqual(r.z,1)

    def test_egalites_redondantes(self):
        for m in ('grand_m','deux_phases'):
            r=resoudre([1],[[1],[2]],[1,2],['=','='],'MIN',m)
            self.assertEqual(r.statut,'optimal'); self.assertEqual(r.contraintes_redondantes,1); self.assertAlmostEqual(r.z,1)

    def test_b_negatif(self):
        r=resoudre([1],[[-1],[1]],[-2,4],['<=','<='],'MIN'); self.assertAlmostEqual(r.z,2)

    def test_min_classique(self):
        r=resoudre([-2,-1],[[1,1]],[3],['<='],'MIN','classique'); self.assertAlmostEqual(r.z,-6)

    def test_optimal_initial(self):
        r=resoudre([-1,-2],[[1,1]],[5],['<=']); self.assertEqual(r.pivots,0); self.assertEqual(r.z,0)

    def test_objectif_nul_domaine_non_borne(self):
        r=resoudre([0],np.empty((0,1)),[],[]); self.assertEqual(r.statut,'optimal'); self.assertTrue(r.solutions_multiples)

    def test_sans_contrainte(self):
        r=resoudre([1],np.empty((0,1)),[],[]); self.assertEqual(r.statut,'non_borne')

    def test_incompatibilite(self):
        r=resoudre([1],[[1]],[1],['='],'MAX','classique'); self.assertEqual(r.statut,'methode_incompatible')

    def test_validation(self):
        with self.assertRaises(ValueError): resoudre([float('nan')],[[1]],[1],['<='])
        with self.assertRaises(ValueError): resoudre([1],[[1,2]],[1],['<='])

    def test_limite(self):
        r=resoudre([1],[[1]],[1],['<='],max_iterations=0); self.assertEqual(r.statut,'limite_iterations')

    def test_cycle_beale(self):
        r=resoudre([10,-57,-9,-24],[[.5,-5.5,-2.5,9],[.5,-1.5,-.5,1],[1,0,0,0]],[0,0,1],['<=']*3)
        self.assertEqual(r.statut,'optimal'); self.assertAlmostEqual(r.z,1); self.assertTrue(r.degenerescence)

    def test_graphiques(self):
        import matplotlib
        matplotlib.use('Agg',force=True)
        import matplotlib.pyplot as plt
        with tempfile.TemporaryDirectory() as dossier:
            for k,(C,A,b,s) in enumerate([([1,1],[[1,1]],[2],['<=']),([1,1],[[1,1]],[2],['=']),([1,1],[[1,0]],[1],['>=']),([1,1],[[1,0],[1,0]],[2,1],['>=','<=']),([1,1,1],[[1,1,1]],[1],['<='])]):
                r=resoudre(C,A,b,s)
                f=Path(dossier)/f'{k}.png'; fig=graphique(C,A,b,s,r,fichier=f,afficher=False)
                self.assertGreater(f.stat().st_size,1000); plt.close(fig)

if __name__=='__main__': unittest.main()
