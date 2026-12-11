"""Première passerelle HTTP vers le moteur, sans changement des calculs."""
import math
import io, base64, threading, time
import numpy as np
from flask import g
from models.securite import limite, configuration
from models.simplex import graphique, forme_standard
_lock=threading.Lock()
from flask import Blueprint, jsonify, request, send_file
from models.presentation import style_graphique, rapport_pdf
from models.simplex import resoudre

bp = Blueprint('simplex', __name__)


def _nombre(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('Les coefficients doivent être des nombres JSON.')
    if not math.isfinite(value) or abs(value)>1e12:
        raise ValueError('Les coefficients doivent être finis.')
    return value


def _liste(values, longueur):
    if not isinstance(values, list) or len(values) != longueur:
        raise ValueError('Dimensions incompatibles.')
    return [_nombre(v) for v in values]


def _valider(d):
    if not isinstance(d, dict):
        raise ValueError('Un objet JSON est attendu.')
    C, A, b, signes = (d[k] for k in ('C', 'A', 'b', 'signes'))
    if not isinstance(C, list) or not isinstance(b, list) or not 1 <= len(C) <= 50 or not 1 <= len(b) <= 50:
        raise ValueError('Entre 1 et 50 variables et contraintes.')
    n, m = len(C), len(b)
    if not isinstance(A, list) or len(A) != m or not isinstance(signes, list) or len(signes) != m:
        raise ValueError('Dimensions incompatibles.')
    if any(not isinstance(s, str) or s not in ('<=', '>=', '=', '≤', '≥') for s in signes):
        raise ValueError('Signes autorisés : <=, >=, =.')
    sens = d.get('type_optimisation', 'MAX')
    methode = d.get('methode', 'auto')
    if not isinstance(sens, str) or sens not in ('MAX', 'MIN'):
        raise ValueError('Type : MAX ou MIN.')
    if not isinstance(methode, str) or methode not in ('auto', 'classique', 'grand_m', 'deux_phases'):
        raise ValueError('Méthode inconnue.')
    return _liste(C, n), [_liste(r, n) for r in A], _liste(b, m), signes, sens, methode


def propre(v):
    if isinstance(v,np.ndarray):
        # Fast path: native lists already contain Python numbers. Nonfinite values remain JSON null.
        if v.dtype.kind in 'iub':return v.tolist()
        if v.dtype.kind == 'f' and v.dtype.itemsize <= 8:
            if np.isfinite(v).all():return v.tolist()
        return propre(v.tolist())
    if isinstance(v,(list,tuple)):return [propre(x) for x in v]
    if isinstance(v,dict):return {k:propre(x) for k,x in v.items()}
    if isinstance(v,np.generic):return propre(v.item())
    if isinstance(v,float) and not math.isfinite(v):return None
    return v

def calcul(d, avec_graphique=True, langue="fr"):
    C,A,b,signes,sens,methode=_valider(d)
    cfg=configuration()
    if cfg['maintenance']:raise ValueError('Plateforme en maintenance.')
    if max(len(C),len(b))>cfg['max_dimension']:raise ValueError('Dimensions supérieures à la limite configurée.')
    debut=time.perf_counter()
    R=resoudre(C,A,b,signes,sens,methode,max_iterations=cfg['max_iterations'],garder_historique=True)
    standard,base,noms,art=forme_standard(np.array(A,dtype=float),np.array(b,dtype=float),[s.replace('≤','<=').replace('≥','>=') for s in signes])
    result=propre({k:getattr(R,k) for k in ('statut','methode','type_optimisation','x','z','ecarts','pivots','degenerescence','solutions_multiples','message','autre_solution','rayon','point_admissible','contraintes_redondantes')})
    result['standard']=propre({'tableau':standard,'base':base,'noms':noms,'artificielles':art})
    result['historique']=[propre(vars(e)) for e in R.historique]
    result['temps_execution']=time.perf_counter()-debut
    if avec_graphique:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        with _lock:
            f=None
            try:
                f=graphique(C,A,b,signes,R,afficher=False)
                style_graphique(f,C,R)
                if langue == "en":
                    from models.graphique_en_v32 import traduire_figure
                    traduire_figure(f)
                result["graphique_langue"] = "en" if langue == "en" else "fr"
                def image(**options):
                    buf=io.BytesIO()
                    f.savefig(buf,format='png',dpi=150,facecolor=f.get_facecolor(),**options)
                    return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
                # Conserver le graphique original pour le téléchargement.
                result['graphique']=image(bbox_inches='tight')
                # Deux vues issues de la même figure Matplotlib pour le catalogue.
                from matplotlib.colors import to_hex
                from matplotlib.lines import Line2D
                from matplotlib.collections import PathCollection
                def vue(ax):
                    f.canvas.draw()
                    cadre=ax.get_tightbbox(f.canvas.get_renderer()).transformed(f.dpi_scale_trans.inverted()).padded(.14)
                    return image(bbox_inches=cadre)
                vues={}
                if len(C)==2:
                    ax=f.axes[0]
                    handles,labels=ax.get_legend_handles_labels()
                    legende=[]
                    for h,label in zip(handles,labels):
                        if isinstance(h,Line2D):
                            couleur=to_hex(h.get_color()); type_ligne='segment' if label.startswith('Domaine') else ('tirets' if h.get_linestyle()=='--' else 'ligne')
                        else:
                            couleur=to_hex(h.get_facecolor()[0] if isinstance(h,PathCollection) else h.get_facecolor()); type_ligne='point' if isinstance(h,PathCollection) else 'zone'
                        legende.append({'label':label,'couleur':couleur,'type':type_ligne})
                    if ax.get_legend() is not None: ax.get_legend().remove()
                    ax.set_title('')
                    vues['domaine']=vue(ax)
                    # Same accurate plot in both views; no distorted aspect ratio.
                    vues['domaine_compact']=vues['domaine']
                    vues['legende']=legende
                vues['evolution']=vue(f.axes[-1])
                if len(C)==3:
                    from models.graphique3d import render as render_3d
                    try:
                        donnees3d,png3d=render_3d(A,b,signes,R,langue)
                        vues['domaine3d']=png3d
                        vues['geometrie3d']=donnees3d
                    except (ValueError, OverflowError, ArithmeticError, np.linalg.LinAlgError):
                        # Keep the solver result and Z chart if numerical visualization is unavailable.
                        vues['erreur3d']=True
                result['vues_graphiques']=vues
                result['graphique_version']=11
            finally:
                if f is not None:plt.close(f)
    return result

@bp.post('/api/simplex/resoudre')
def calculer():
    if not limite('calcul',15,60):return jsonify(message='Trop de calculs. Réessayez dans une minute.'),429
    if not request.is_json:return jsonify(message='Content-Type application/json requis.'),415
    try:return jsonify(calcul(request.get_json(silent=True), langue=request.headers.get("X-Simplex-Language", "fr")))
    except (KeyError,TypeError,ValueError,OverflowError) as e:return jsonify(message=str(e)),400


@bp.post('/api/simplex/export-pdf')
def exporter_pdf():
    if not limite('export_pdf', 6, 60):
        return jsonify(message='Trop d’exports. Réessayez dans une minute.'), 429
    if not request.is_json:
        return jsonify(message='Content-Type application/json requis.'), 415
    try:
        p=request.get_json(silent=True)
        langue = "en" if request.headers.get("X-Simplex-Language") == "en" else "fr"
        r=calcul(p, langue=langue)
        with _lock:
            if langue == "en":
                from models.rapport_en_v32 import rapport_pdf as rapport_en
                fichier=rapport_en(p,r)
            else:
                fichier=rapport_pdf(p,r)
        return send_file(fichier, mimetype='application/pdf', as_attachment=True,
                         download_name='simplex-resultats.pdf', max_age=0)
    except (KeyError, TypeError, ValueError, OverflowError) as e:
        return jsonify(message=str(e)), 400

@bp.post('/api/simplex/export-enonce')
def exporter_enonce():
    if not limite('export_enonce', 6, 60):
        return jsonify(message='Trop d’exports. Réessayez dans une minute.'),429
    if not request.is_json:
        return jsonify(message='Content-Type application/json requis.'),415
    try:
        p=request.get_json(silent=True)
        C,A,b,signes,sens,_=_valider(p)
        titre=p.get('titre','Exercice de programmation linéaire')
        description=p.get('description','')
        if not isinstance(titre,str) or not isinstance(description,str) or len(titre)>200 or len(description)>2000:
            raise ValueError('Titre ou description invalide.')
        if request.headers.get("X-Simplex-Language") == "en":
            from models.enonce_en_v32 import generer_enonce
        else:
            from models.enonce_pdf import generer_enonce
        with _lock:
            fichier=generer_enonce(C,A,b,signes,sens,titre,description)
        return send_file(fichier,mimetype='application/pdf',as_attachment=True,download_name='simplex-enonce.pdf',max_age=0)
    except (KeyError,TypeError,ValueError,OverflowError) as e:
        return jsonify(message=str(e)),400


# V32_GENERAL_INPUT: standard form without solving or rendering PNGs.
@bp.post('/api/simplex/standard-v32')
def standard_v32():
    if not limite('standard_v32',30,60):
        return jsonify(message='Trop de requêtes.'),429
    try:
        C,A,b,signes,sens,methode=_valider(request.get_json(silent=True))
        cfg=configuration()
        if cfg['maintenance'] or max(len(C),len(b))>cfg['max_dimension']:
            raise ValueError('Maintenance ou dimensions supérieures à la limite configurée.')
        debut_standard=time.perf_counter()
        T,base,noms,art=forme_standard(np.array(A,dtype=float),np.array(b,dtype=float),[s.replace('≤','<=').replace('≥','>=') for s in signes])
        return jsonify(standard=propre(dict(tableau=T,base=base,noms=noms,artificielles=art)),temps_standard=time.perf_counter()-debut_standard)
    except (KeyError,TypeError,ValueError,OverflowError) as e:
        return jsonify(message=str(e)),400

@bp.post('/api/simplex/analyser-v32')
def analyser_v32():
    from models.v32_providers import analyze, AnalysisUnavailable
    en=request.headers.get('X-Simplex-Language')=='en'
    def message(fr,english,status):return jsonify(message=english if en else fr),status
    d=request.get_json(silent=True)
    if not isinstance(d,dict) or not isinstance(d.get('texte'),str) or not 1<=len(d['texte'].strip())<=12000:return message('Énoncé invalide ou trop long.','Invalid or overly long statement.',400)
    cfg=configuration()
    if cfg['maintenance']:return message('Maintenance.','Maintenance.',503)
    # V32_PUBLIC_AI: anonymous users share the same protected endpoint.
    user=getattr(g,'utilisateur',None)
    # IP limits also apply to authenticated users; no trust in client-provided IDs.
    if not limite('analyse_v32_ip',8,60):return message('Trop de demandes.','Too many requests.',429)
    if not limite('analyse_v32_ip_day',80,86400):return message('Limite quotidienne atteinte.','Daily limit reached.',429)
    if user and not limite('analyse_v32_user',8,60,cle=str(user['id'])):return message('Trop de demandes.','Too many requests.',429)
    if not limite('analyse_v32_global',30,60,cle='global') or not limite('analyse_v32_global_day',500,86400,cle='global'):return message('Limite temporaire atteinte.','Temporary limit reached.',429)
    try:
        model=analyze(d['texte'],en,cfg['max_dimension'],_valider)
        if model.get('erreur'):return jsonify(message=model['erreur']),422
        return jsonify(model)
    except AnalysisUnavailable:
        return message('Services IA indisponibles. Réessayez ou utilisez la saisie du programme linéaire.','AI services unavailable. Retry or use linear program input.',503)
