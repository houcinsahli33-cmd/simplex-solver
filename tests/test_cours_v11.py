import unittest
from app import create_app
from models.cours_academiques import CHAPITRES

class TestCoursV11(unittest.TestCase):
    def setUp(self):
        self.client=create_app({'SECRET_KEY':'v'*64,'TESTING':True}).test_client()
    def test_download_icons(self):
        html=self.client.get('/cours').get_data(as_text=True)
        self.assertEqual(html.count('class="course-download-icon"'),8)
        self.assertNotIn('>⇩</span>',html)
        self.assertNotIn('>↓</span>',html)
    def test_dialog_all_chapters(self):
        for i,chapter in enumerate(CHAPITRES,1):
            with self.subTest(chapter=i):
                html=self.client.get(f'/cours?chapitre={i}').get_data(as_text=True)
                self.assertIn('aria-controls="course-more-dialog"',html)
                self.assertIn('<dialog id="course-more-dialog"',html)
                self.assertIn(f'{i:02d} — {chapter["titre"]}',html)
                self.assertEqual(html.count('data-course-close'),2)
                self.assertIn('Afficher la correction',html)
                self.assertNotIn('<details class="course-more">',html)
    def test_versioned_assets(self):
        html=self.client.get('/cours').get_data(as_text=True)
        self.assertIn('cours-v8.css?v=11',html)
        self.assertIn('cours-v8.js?v=11',html)
        with self.client.get('/static/css/cours-v8.css?v=11') as r:
            self.assertEqual(r.status_code,200)
            self.assertIn(b'backdrop-filter:none',r.data)
        with self.client.get('/static/js/cours-v8.js?v=11') as r:
            self.assertEqual(r.status_code,200)
            self.assertIn(b'dialog.showModal()',r.data)
if __name__=='__main__':unittest.main()
