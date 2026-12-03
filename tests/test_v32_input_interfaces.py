from pathlib import Path
from types import SimpleNamespace
from jinja2 import Environment, FileSystemLoader
import shutil, subprocess
import pytest
ROOT=Path(__file__).resolve().parents[1]
def render(mode=None,page='nouveau'):
    env=Environment(loader=FileSystemLoader(ROOT/'templates'))
    args={} if mode is None else {'mode':mode}
    return env.get_template('public_v4.html').render(page=page,titre='Nouveau probleme',utilisateur=None,request=SimpleNamespace(args=args),url_for=lambda *a,**k:'/')
def test_choice_and_manual():
    choice=render(); manual=render('manuel')
    assert 'data-mode="choix"' in choice and '/nouveau?mode=manuel' in choice
    assert 'id="new-form"' in manual and 'id="v32-input"' not in manual
    assert 'data-page="nouveau"' in manual
    assert choice.split('<header class="v4-header">')[1].split('</header>')[0]==manual.split('<header class="v4-header">')[1].split('</header>')[0]
def test_automatic_tabs():
    for mode in ('texte','pl'):
        html=render(mode)
        assert 'data-mode="'+mode+'"' in html
        assert 'id="v32-source"' in html and 'id="v32-submit" disabled' in html
        assert 'data-page="v32-import"' in html and 'id="new-form"' not in html
        assert 'langue-v32.js' in html and 'v4-footer' in html
        assert '/nouveau?mode=texte' in html and '/nouveau?mode=pl' in html
    assert 'id="v32-lines"' in render('pl')
    assert 'id="v32-objective"' in render('texte')
def test_other_pages():
    home=render(page='accueil'); assert 'id="v32-input"' not in home and 'v32-input.css' not in home
    model=render(page='modelisation'); assert '/nouveau?mode=manuel' in model and 'id="model-form"' in model
@pytest.mark.skipif(not shutil.which('node'),reason='Node unavailable')
def test_parser():
    code=r"""const assert=require('node:assert/strict');const {parsePL,PL}=require(process.argv[1]);assert.deepEqual(parsePL(PL),{n:2,m:2,C:[40,30],A:[[2,1],[1,1]],b:[100,80],signes:['<=','<='],type_optimisation:'MAX',methode:'auto'});assert.equal(parsePL('Min Z = 4x1 + 3x2\n2x1+x2>=8\nx1+2x2>=10\nx1,x2>=0').type_optimisation,'MIN');for(const s of ['Max Z = x1*x2\nx1<=2','Max Z = x21\nx21<=2','Max Z = x1\nx1<=2 junk','Max Z = x1+x3\nx1<=2'])assert.throws(()=>parsePL(s));"""
    subprocess.run(['node','-e',code,str(ROOT/'static/js/v32-input.js')],check=True)
