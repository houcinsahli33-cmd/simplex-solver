import hashlib
from pathlib import Path
from unittest.mock import patch
from app import create_app
from models.exercices_pedagogiques import SERIES
ROOT=Path(__file__).resolve().parents[1]
FR={'td1-corrige.pdf': 'b9600f715eaa99bae5068c0085aeba844597981bc79e113e9c23564e88a606d9', 'td1-enonce.pdf': '8f84abfc06a2779d44bd7f33b73646ce7626b0bd6134050087eda9e225385e76', 'td2-corrige.pdf': '4f4ac509202187660bb2614b8a664bb628a887533a5a7081aee935c1908cf027', 'td2-enonce.pdf': '919a340c79be70bce133ff2f5e3d1658ad5b356c410c6820336699d7e952a634', 'td3-corrige.pdf': '399db25ff94627cdb197f48f87111f721808b2900017ee4c810db62769895515', 'td3-enonce.pdf': '8c25c54f5255764f6b9bbfe074287dcf219e2242954f83d5a7ff6ff53f7deb4e'}
EN={'td1-corrige.pdf': '09d4ef53eacad33831c96fd8657c11f0ac343eeb2de4bba919dbef2c281f7980', 'td1-enonce.pdf': 'da259a709ffa18563a2dc7f45bf514f2e2ff174f4f91a6cffeecd20304ca6072', 'td2-corrige.pdf': '0112dd51124dfa36e811743c744c92912577fb2da82cd1b9c043a6204f4f4ead', 'td2-enonce.pdf': 'eb8f414cfa707dfd99b9d34699e6f11f8cdc61a2e781ef2ac4cb349d55173f51', 'td3-corrige.pdf': '3c49d0a3f1bc56ed9458edc90eea1d4ed70c584a0ca8d7ceddee2f831bbaa8c4', 'td3-enonce.pdf': 'a50a6e7ac3fdf5cab969d243f65f5c33e5d306dea931e135c29103b60dc23434'}
NAMES={'td1-corrige.pdf': 'td1-solutions-en.pdf', 'td1-enonce.pdf': 'td1-problem-sheet-en.pdf', 'td2-corrige.pdf': 'td2-solutions-en.pdf', 'td2-enonce.pdf': 'td2-problem-sheet-en.pdf', 'td3-corrige.pdf': 'td3-solutions-en.pdf', 'td3-enonce.pdf': 'td3-problem-sheet-en.pdf'}
def sha(b):return hashlib.sha256(b).hexdigest()
def test_td_files_and_routes():
    client=create_app({'SECRET_KEY':'v'*64,'TESTING':True}).test_client()
    with patch('controllers.pages.published',return_value=SERIES):
        for name in FR:
            assert sha((ROOT/'static/td'/name).read_bytes())==FR[name]
            for lang,hashes in [('fr',FR),('en',EN)]:
                r=client.get('/exercices/td/'+name+'?lang='+lang)
                assert r.status_code==200
                assert sha(r.data)==hashes[name]
                assert r.headers['Content-Language']==lang
                assert (NAMES[name] if lang=='en' else name) in r.headers['Content-Disposition']
        name=next(iter(FR));client.set_cookie('simplex_lang','en')
        assert sha(client.get('/exercices/td/'+name).data)==EN[name]
        assert sha(client.get('/exercices/td/'+name+'?lang=fr').data)==FR[name]
        assert client.get('/exercices/td/td9-enonce.pdf?lang=en').status_code==404
