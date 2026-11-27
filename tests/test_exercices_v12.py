import unittest
from app import create_app
from models.exercices_pedagogiques import EXERCICES_GUIDES,PDF_AUTORISES
from models.simplex import resoudre
class TestExercicesV12(unittest.TestCase):
    def setUp(self): self.client=create_app({'SECRET_KEY':'v'*64,'TESTING':True}).test_client()
    def test_page(self):
        r=self.client.get('/exercices');self.assertEqual(r.status_code,200);s=r.get_data(as_text=True)
        for item in ('Séries de TD','exercices-v12.css?v=14','exercices-v12.js?v=14','Solution détaillée','ex-dialog'):
            self.assertIn(item,s)
        for f in PDF_AUTORISES:self.assertIn('/exercices/td/'+f,s)
    def test_pdf(self):
        for f in PDF_AUTORISES:
            with self.subTest(f=f),self.client.get('/exercices/td/'+f) as r:
                self.assertEqual(r.status_code,200);self.assertEqual(r.mimetype,'application/pdf');self.assertTrue(r.data.startswith(b'%PDF'));self.assertIn('attachment',r.headers['Content-Disposition'])
        self.assertEqual(self.client.get('/exercices/td/inconnu.pdf').status_code,404)
    def test_models(self):
        for p,z in zip(EXERCICES_GUIDES,[34000,24000,3800,4]):
            r=resoudre(p['C'],p['A'],p['b'],p['signes'],p['type_optimisation'],p['methode']);self.assertEqual(r.statut,'optimal');self.assertAlmostEqual(r.z,z)
if __name__=='__main__':unittest.main()
