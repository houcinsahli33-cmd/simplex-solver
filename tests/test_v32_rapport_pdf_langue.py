import numpy as np
import pytest
from models.simplex import resoudre, forme_standard
from models.rapport_academique import rapport_pdf as fr
from models.rapport_en_v32 import rapport_pdf as en, display

def plain(v):
    if isinstance(v,np.ndarray):return plain(v.tolist())
    if isinstance(v,np.generic):return plain(v.item())
    if isinstance(v,(tuple,list)):return [plain(x) for x in v]
    if isinstance(v,dict):return {k:plain(x) for k,x in v.items()}
    if isinstance(v,float) and not np.isfinite(v):return None
    return v

@pytest.mark.parametrize('p,expected',[
    (dict(C=[3,2],A=[[1,1],[1,2]],b=[4,6],signes=['<=','<='],type_optimisation='MAX',methode='classique'),'optimal'),
    (dict(C=[2,3],A=[[1,1]],b=[4],signes=['>='],type_optimisation='MIN',methode='deux_phases'),'optimal'),
    (dict(C=[2,3],A=[[1,1]],b=[4],signes=['>='],type_optimisation='MIN',methode='grand_m'),'optimal'),
    (dict(C=[1,1],A=[[1,1],[1,1]],b=[2,3],signes=['<=','>='],type_optimisation='MAX',methode='deux_phases'),'irrealisable'),
    (dict(C=[1],A=[[1]],b=[1],signes=['>='],type_optimisation='MAX',methode='deux_phases'),'non_borne'),
    (dict(C=[1,1],A=[[1,1]],b=[4],signes=['<='],type_optimisation='MAX',methode='classique'),'optimal'),
])
def test_real_reports(p,expected):
    R=resoudre(p['C'],p['A'],p['b'],p['signes'],p['type_optimisation'],p['methode'])
    assert R.statut==expected
    T,B,N,A=forme_standard(np.array(p['A'],float),np.array(p['b'],float),p['signes'])
    r=plain(vars(R));r['historique']=[plain(vars(e)) for e in R.historique];r['standard']=plain(dict(tableau=T,base=B,noms=N,artificielles=A))
    before=repr(r)
    for generator in (fr,en):
        pdf=generator(p,r).getvalue();assert pdf.startswith(b'%PDF-');assert len(pdf)>10000
    assert repr(r)==before

def test_dynamic_labels():
    assert display('Grand M : objectif final')=='Big M: final objective'
    assert display('Ligne 2 redondante')=='Redundant row 2'
    assert display('Aucun coefficient positif')=='No positive coefficient'
