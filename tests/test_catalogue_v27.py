import json, unittest
from unittest.mock import Mock, patch
from models.catalogue_v27 import initial, published, library, resources, legacy_exercise, visible_asset
from models.exercices_pedagogiques import EXERCICES_GUIDES

class CatalogueV27(unittest.TestCase):
    def test_originals_preserved(self):
        with patch('models.catalogue_v27.get_connection',side_effect=KeyError('DB_HOST')):
            self.assertEqual(len(initial()),14)
            self.assertEqual(len(published('cours')),7)
            self.assertEqual(len(published('exercice')),4)
            self.assertEqual(len(published('td')),3)
            self.assertEqual(len(library(published('cours'))),7)
    def test_legacy_seed_not_duplicated(self):
        self.assertFalse(legacy_exercise(EXERCICES_GUIDES[0]))
        self.assertTrue(legacy_exercise(dict(EXERCICES_GUIDES[0],C=[1,2])))
    def test_overlay_and_visibility(self):
        e=next(r for r in initial() if r['categorie']=='exercice')
        key='a'*32
        d=dict(e['donnees'],titre='Exercice modifié',image_id=key)
        c=Mock();c.cursor.return_value.__enter__=Mock();c.cursor.return_value.__exit__=Mock(return_value=False)
        cur=c.cursor.return_value.__enter__.return_value
        cur.fetchall.return_value=[dict(e,donnees=json.dumps(d))]
        with patch('models.catalogue_v27.get_connection',return_value=c):
            self.assertEqual(published('exercice')[0]['titre'],'Exercice modifié')
            self.assertEqual(published('exercice')[0]['image_url'],'/catalogue-fichier/'+key)
            self.assertTrue(visible_asset(key))
            cur.fetchall.return_value=[dict(e,statut='archive',donnees=json.dumps(d))]
            self.assertEqual(len(published('exercice')),3)
            self.assertFalse(visible_asset(key))
