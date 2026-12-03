from pathlib import Path
import subprocess, shutil, json
import pytest
ROOT=Path(__file__).resolve().parents[1]
@pytest.mark.skipif(not shutil.which('node'),reason='Node.js unavailable')
def test_translations_and_original_french():
    source=(ROOT/'static/js/langue-v32.js').read_text(encoding='utf-8')
    checks={"Mes résolutions":"My solutions","Photo de profil":"Profile photo","Tapez SUPPRIMER":"Type SUPPRIMER","Bonjour, Alice":"Hello, Alice","Itération 12":"Iteration 12","x₁ + x₂ ≤ 4":"x₁ + x₂ ≤ 4"}
    js="""const vm=require('vm'),assert=require('assert');let lang='en';const ctx={window:{addEventListener(){}},document:{readyState:'loading',addEventListener(){}},localStorage:{getItem(){return lang}}};vm.runInNewContext(SOURCE,ctx);for(const [fr,en] of Object.entries(CHECKS))assert.strictEqual(ctx.window.SimplexLanguage.translate(fr),en);lang='fr';vm.runInNewContext(SOURCE,ctx);for(const fr of Object.keys(CHECKS))assert.strictEqual(ctx.window.SimplexLanguage.translate(fr),fr);"""
    js=js.replace('SOURCE',json.dumps(source,ensure_ascii=False),1) if False else 'const SOURCE='+json.dumps(source,ensure_ascii=False)+';const CHECKS='+json.dumps(checks,ensure_ascii=False)+';'+js
    subprocess.run(['node','-'],input=js,text=True,encoding='utf-8',check=True)
def test_react_preserves_form_values():
    s=(ROOT/'static/react-v20/espace.js').read_text(encoding='utf-8')
    assert "['placeholder','title','aria-label','alt']" in s
    assert 'children.map(tr)' in s
