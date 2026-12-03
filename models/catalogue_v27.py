"""Overlay persistent de ressources académiques; les originaux sont préservés."""
import copy, json, re
from flask import g, has_request_context, request
from pathlib import Path
import pymysql
from database.connexion import get_connection
from models.cours_academiques import CHAPITRES, supports as supports_initiaux
from models.exercices_pedagogiques import EXERCICES_GUIDES, SERIES

ASSET = re.compile(r'[a-f0-9]{32}')
KINDS = ('cours','exercice','td')

def initial():
    out=[]
    for i,c in enumerate(CHAPITRES,1):
        d=copy.deepcopy(c); d['pdf_initial']=f'{i:02d}-{c["slug"]}.pdf'
        out.append(dict(categorie='cours',cle='cours-'+c['slug'],ordre=i,statut='publie',donnees=d))
    for i,e in enumerate(EXERCICES_GUIDES,1):
        out.append(dict(categorie='exercice',cle='exercice-'+str(i),ordre=i,statut='publie',donnees=copy.deepcopy(e)))
    for i,s in enumerate(SERIES,1):
        out.append(dict(categorie='td',cle=s['slug'],ordre=i,statut='publie',donnees=copy.deepcopy(s)))
    return out

def resources(strict=False):
    rows={(x['categorie'],x['cle']):x for x in initial()}
    try:
        c=get_connection()
        try:
            with c.cursor() as cur:
                cur.execute('SELECT categorie,cle,ordre,statut,donnees FROM catalogue_v27'); db=cur.fetchall()
        finally:c.close()
    except (pymysql.MySQLError,KeyError):
        if strict:raise
        db=[]
    for r in db:
        r=dict(r); r['donnees']=json.loads(r['donnees']) if isinstance(r['donnees'],str) else r['donnees']; rows[(r['categorie'],r['cle'])]=r
    return sorted(rows.values(),key=lambda x:(x['categorie'],x['ordre'],x['cle']))

def published(kind):
    result=[]
    # Cache limited to one public page request: no cross-user cache or stale publication across requests.
    if has_request_context() and request.endpoint in ('pages.page','pages.index'):
        if not hasattr(g,'_simplex_catalogue_snapshot'):
            g._simplex_catalogue_snapshot=resources()
        rows=g._simplex_catalogue_snapshot
    else:
        rows=resources()
    for r in rows:
        if r['categorie']!=kind or r['statut']!='publie':continue
        d=copy.deepcopy(r['donnees']); d['cle']=r['cle']
        if kind=='td':d['numero']=r['ordre']; d['slug']=r['cle']
        if kind=='exercice' and d.get('image_id'):d['image_url']='/catalogue-fichier/'+d['image_id']
        result.append(d)
    return result

def library(chapters):
    base={r['nom']:r for r in supports_initiaux()}; result=[]
    for i,ch in enumerate(chapters,1):
        if ch.get('pdf_id'):
            result.append(dict(numero=i,titre=ch['titre'],nom='v27-'+ch['pdf_id']+'.pdf',taille=ch.get('pdf_taille',0),affichage=f"{ch.get('pdf_taille',0)/1024:.0f} Ko"))
        elif ch.get('pdf_initial') in base:
            result.append(dict(base[ch['pdf_initial']],numero=i,titre=ch['titre']))
    return result

def visible_asset(id):
    if not ASSET.fullmatch(id):return False
    return any(r['statut']=='publie' and id in [r['donnees'].get(k) for k in ('pdf_id','image_id','enonce_id','corrige_id')] for r in resources())


def legacy_exercise(p):
    # The old SQL seed copies must not reappear when a guided original is updated or archived.
    def key(x):return (x.get('C'),x.get('A'),x.get('b'),x.get('signes'),x.get('type_optimisation'),x.get('methode','auto'))
    return not any(key(p)==key(original) for original in EXERCICES_GUIDES)
