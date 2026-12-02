import unittest
from pathlib import Path
from app import create_app
class TestExercicesV14(unittest.TestCase):
    def test_controls(self):
        c=create_app({'SECRET_KEY':'t'*64,'TESTING':True}).test_client()
        html=c.get('/exercices').get_data(as_text=True)
        for text in ['ex-solution-pdf','ex-solution-statement','ex-solution-badge','exercices-v12.js?v=27']:
            self.assertIn(text,html)
    def test_scope(self):
        js=(Path(__file__).resolve().parents[1]/'static/js/exercices-v12.js').read_text(encoding='utf-8')
        self.assertIn('h.forEach((s,i)',js)
        self.assertIn('sec.append(iterationTable(s))',js)
        self.assertIn('await pdf(current())',js)
