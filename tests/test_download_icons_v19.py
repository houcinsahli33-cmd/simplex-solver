import unittest
from xml.etree import ElementTree as ET
from html.parser import HTMLParser
from app import create_app

class DownloadIcons(HTMLParser):
    def __init__(self, text):
        super().__init__(); self.count=0; self.feed(text)
    def handle_starttag(self, tag, attrs):
        if tag=='use' and dict(attrs).get('href')=='/static/images/icons.svg#download':
            self.count+=1

class TestDownloadIconsV19(unittest.TestCase):
    def setUp(self):
        self.c=create_app({'SECRET_KEY':'v'*64,'TESTING':True}).test_client()
    def test_exact_course_shape(self):
        with self.c.get('/static/images/icons.svg') as r:
            root=ET.fromstring(r.data)
        ns={'s':'http://www.w3.org/2000/svg'}
        symbols=root.findall("s:symbol[@id='download']",ns)
        self.assertEqual(len(symbols),1)
        path=symbols[0].find('s:path',ns)
        self.assertEqual(path.attrib['d'],'M12 3v12m-5-5 5 5 5-5M4 16v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4')
        self.assertEqual(path.attrib['stroke'],'currentColor')
        self.assertEqual(path.attrib['stroke-width'],'2')
    def test_course_icons(self):
        with self.c.get('/cours') as r: self.assertEqual(DownloadIcons(r.get_data(as_text=True)).count,8)
    def test_exercise_icons(self):
        with self.c.get('/exercices') as r: self.assertEqual(DownloadIcons(r.get_data(as_text=True)).count,9)
    def test_results_and_graph_icons(self):
        with self.c.get('/resultats') as r:
            self.assertEqual(DownloadIcons(r.get_data(as_text=True)).count,1)
            self.assertIn(b'id="export-pdf"',r.data)
        with self.c.get('/static/js/public-v4.js') as r:
            self.assertIn(b"dl.prepend(icon('download'))",r.data)
            self.assertIn(b"dl.download='simplex-graphique.png'",r.data)
            self.assertIn(b'renderPremiumGraph(content,r,false,{initialMode:selected,modal:true})',r.data)
        with self.c.get('/static/js/app.js') as r:
            self.assertIn(b"a.prepend(icon('download'));a.href=r.graphique;a.download",r.data)
