import unittest
import re
from app import create_app

class TestAboutV15(unittest.TestCase):
    def setUp(self):
        self.c=create_app({'SECRET_KEY':'v'*64,'TESTING':True}).test_client()
    def test_public_content_and_assets(self):
        with self.c.get('/a-propos') as r:
            self.assertEqual(r.status_code,200)
            html=r.get_data(as_text=True)
        for t in ('Notre mission','À propos de Simplex Solver','Nos atouts','Grand M','deux phases','sans compte','Sept cours','trois séries de TD'):
            self.assertIn(t,html)
        self.assertEqual(html.count('class="about-card '),3)
        for url in re.findall(r'(?:src|href)="(/static/[^" ]*about[^" ]*)"',html):
            with self.c.get(url) as r: self.assertEqual(r.status_code,200,url)
    def test_header_and_footer_unchanged(self):
        about=self.c.get('/a-propos').get_data(as_text=True)
        for route in ('/cours','/exercices'):
            with self.c.get(route) as r: other=r.get_data(as_text=True)
            for tag in ('header','footer'):
                def part(s):
                    a=re.search(r'<'+tag+r' class="v4-'+tag+r'".*?</'+tag+r'>',s,re.S).group()
                    return re.sub(r'class="selected"','class=""',a)
                self.assertEqual(part(about),part(other))
            self.assertNotIn('about-v15.css',other)
    def test_css_only_about(self):
        for route in ('/','/nouveau','/modelisation','/standard','/resolution','/resultats','/graphique','/connexion'):
            with self.c.get(route) as r:
                self.assertNotIn(b'about-v15.css',r.data)
