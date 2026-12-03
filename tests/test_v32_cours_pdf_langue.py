"""V32: all seven course PDFs and the complete collection follow FR/EN."""
import hashlib
from pathlib import Path
from unittest.mock import patch
from app import create_app
from models.cours_academiques import supports

ROOT = Path(__file__).resolve().parents[1]
FRENCH = {'01-programmation-lineaire.pdf': 'ff895d2e0cdba7db9aede7569924285d91c100bcd69111daa69eeea825b1fbbd', '02-principe-simplexe.pdf': 'e6d8e545c6878de7c7bcf6db6cac1df6d453135d0fc4e2756f8041b5eef13be6', '03-tableau-simplexe.pdf': 'fc88a766cbadf207a3b8829fc7d84ff4f51e4cc64f1c2afbf0eeb9e28dbb0fc0', '04-regles-pivot.pdf': '246684a66e55b705ec38bb37bb745a08e1b5b45b40d0717b753b9244e524e5c3', '05-cas-particuliers.pdf': 'ad6bb59d68e370486dc0774e75e1c8f570b074b01759e324a129fbab9b0ded42', '06-grand-m.pdf': '58045549cbb8dae6ff052c27d09d7203136e3ce5ffb027b79801a7c08c495e1c', '07-deux-phases.pdf': 'ecca45585367a4f522641acaf6c50f65075044ff424015466867f635c9336d6c', 'cours-complet.pdf': '517a342c560f785914c17704ed7ea3e2f9a0ab0c501d39ee1f974fb0ca999c89'}
ENGLISH = {'01-programmation-lineaire.pdf': '62864d7ab23364bc71dabff5b0dc673008ca86b6bd15f3636f6c1b4680665baf', '02-principe-simplexe.pdf': '8d4593774a809d0c1205c1a5bd2a4dfa197985cd2fff464a18f09b6f31d9192d', '03-tableau-simplexe.pdf': 'e3db78eefe659919c771338c14019bb289592c85589d8c4945632b7736c651e3', '04-regles-pivot.pdf': 'd8e4a12b2a212c36ec388810a9f7cf11cf8c87648ea7b2a2dfe619fc92e112e0', '05-cas-particuliers.pdf': '27075de779a8ba79917aa1b86629a9bf5b02b9a0548b7579f72113848802ce36', '06-grand-m.pdf': '6cca7ab80a6f118080266069c36a85ad563106a332ff509ccd84eeb64d95f42d', '07-deux-phases.pdf': 'c3f64147e45af04c28d3dbdaca536396ebcdcbbe48416f9528cf7d0eb1cd574d', 'cours-complet.pdf': 'accad2c4f5e4f3f682f532b5c2aaac0e74dc9e8fa14f00e1726fa7ff0f726c36'}
NAMES_EN = {'01-programmation-lineaire.pdf': '01-linear-programming-en.pdf', '02-principe-simplexe.pdf': '02-simplex-principles-en.pdf', '03-tableau-simplexe.pdf': '03-simplex-tableau-en.pdf', '04-regles-pivot.pdf': '04-pivot-rules-en.pdf', '05-cas-particuliers.pdf': '05-special-cases-en.pdf', '06-grand-m.pdf': '06-big-m-en.pdf', '07-deux-phases.pdf': '07-two-phase-method-en.pdf', 'cours-complet.pdf': 'complete-course-en.pdf'}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def test_original_files_unchanged():
    for name, expected in FRENCH.items():
        assert sha((ROOT/'static/cours'/name).read_bytes()) == expected

def test_all_course_downloads_bilingual():
    client = create_app({'SECRET_KEY':'v'*64,'TESTING':True}).test_client()
    with patch('controllers.pages.published', return_value=[]), patch('controllers.pages.library', return_value=supports()):
        for name in FRENCH:
            for lang, expected, filename in [('fr',FRENCH[name],name),('en',ENGLISH[name],NAMES_EN[name])]:
                with client.get('/cours/pdf/'+name+'?lang='+lang) as r:
                    assert r.status_code == 200, (name,lang,r.status_code)
                    assert r.mimetype == 'application/pdf'
                    assert r.data.startswith(b'%PDF')
                    assert sha(r.data) == expected
                    assert r.headers['Content-Language'] == lang
                    assert 'attachment' in r.headers['Content-Disposition']
                    assert filename in r.headers['Content-Disposition']
                    assert 'no-store' in r.headers['Cache-Control']

def test_cookie_and_language_override():
    client = create_app({'SECRET_KEY':'v'*64,'TESTING':True}).test_client()
    name = next(iter(FRENCH))
    with patch('controllers.pages.published', return_value=[]), patch('controllers.pages.library', return_value=supports()):
        with client.get('/cours/pdf/'+name) as r:
            assert sha(r.data) == FRENCH[name]
        client.set_cookie('simplex_lang','en')
        with client.get('/cours/pdf/'+name) as r:
            assert sha(r.data) == ENGLISH[name]
        with client.get('/cours/pdf/'+name+'?lang=fr') as r:
            assert sha(r.data) == FRENCH[name]
        with client.get('/cours/pdf/'+name+'?lang=invalid') as r:
            assert sha(r.data) == FRENCH[name]
        client.set_cookie('simplex_lang','fr')
        with client.get('/cours/pdf/'+name+'?lang=en') as r:
            assert sha(r.data) == ENGLISH[name]

def test_existing_allowlist_and_custom_asset_preserved():
    client = create_app({'SECRET_KEY':'v'*64,'TESTING':True}).test_client()
    with patch('controllers.pages.published', return_value=[]), patch('controllers.pages.library', return_value=supports()):
        assert client.get('/cours/pdf/unknown.pdf?lang=en').status_code == 404
        assert client.get('/cours/pdf/06-grand-m-deux-phases.pdf?lang=en').status_code == 404
        with patch('controllers.pages.serve_asset', return_value=('asset',200)) as serve:
            assert client.get('/cours/pdf/v27-'+'a'*32+'.pdf?lang=en').status_code == 200
            serve.assert_called_once_with('a'*32)
