import unittest
from app import create_app
from models.cours_academiques import CHAPITRES,supports
class TestCoursV8(unittest.TestCase):
    def setUp(self):
        self.app=create_app({'SECRET_KEY':'v'*64,'TESTING':True});self.c=self.app.test_client()
    def test_chapitres(self):
        for i,ch in enumerate(CHAPITRES,1):
            with self.c.get('/cours?chapitre='+str(i)) as r:
                self.assertEqual(r.status_code,200);self.assertIn(ch['titre'],r.get_data(as_text=True));self.assertIn('course-lesson-title',r.get_data(as_text=True));self.assertIn('Afficher la correction',r.get_data(as_text=True));self.assertNotIn('class="sidebar"',r.get_data(as_text=True))
    def test_sept_chapitres_distincts(self):
        self.assertEqual(len(CHAPITRES),7)
        self.assertEqual(len(supports()),7)
        for i,slug in [(6,'grand-m'),(7,'deux-phases')]:
            html=self.c.get('/cours?chapitre='+str(i)).get_data(as_text=True)
            self.assertIn(f'{i:02d}-{slug}.pdf',html)
            self.assertIn('7 chap.',html)
            self.assertIn('Fichiers PDF : 7',html)
            self.assertIn('Nombre de chapitres : 7',html)
    def test_pdf(self):
        for f in [x['nom'] for x in supports()]+['cours-complet.pdf']:
            with self.c.get('/cours/pdf/'+f) as r:
                self.assertEqual(r.status_code,200);self.assertEqual(r.mimetype,'application/pdf');self.assertTrue(r.data.startswith(b'%PDF'));self.assertIn('attachment',r.headers['Content-Disposition'])
    def test_invalid_chapter(self):
        self.assertEqual(self.c.get('/cours?chapitre=8').status_code,404)
    def test_pdf_allowlist(self):
        self.assertEqual(self.c.get('/cours/pdf/autre.pdf').status_code,404)
        self.assertEqual(self.c.get('/cours/pdf/../.env').status_code,404)
    def test_other_pages_unchanged(self):
        for p in ['/','/nouveau','/modelisation','/standard','/resolution','/resultats','/graphique','/exercices','/connexion']:
            self.assertNotIn(b'cours-v8.css',self.c.get(p).data)
if __name__=='__main__':unittest.main()
