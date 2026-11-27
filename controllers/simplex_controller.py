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
    if not isinstance(C, list) or not isinstance(b, list) or not 1 <= len(C) <= 20 or not 1 <= len(b) <= 20:
        raise ValueError('Entre 1 et 20 variables et contraintes pour cette première API.')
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
    if isinstance(v,np.ndarray):return propre(v.tolist())
    if isinstance(v,(list,tuple)):return [propre(x) for x in v]
    if isinstance(v,dict):return {k:propre(x) for k,x in v.items()}
    if isinstance(v,np.generic):return propre(v.item())
    if isinstance(v,float) and not math.isfinite(v):return None
    return v

def calcul(d, avec_graphique=True):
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
                result['vues_graphiques']=vues
                result['graphique_version']=7
            finally:
                if f is not None:plt.close(f)
    return result

@bp.post('/api/simplex/resoudre')
def calculer():
    if not limite('calcul',15,60):return jsonify(message='Trop de calculs. Réessayez dans une minute.'),429
    if not request.is_json:return jsonify(message='Content-Type application/json requis.'),415
    try:return jsonify(calcul(request.get_json(silent=True)))
    except (KeyError,TypeError,ValueError,OverflowError) as e:return jsonify(message=str(e)),400


@bp.post('/api/simplex/export-pdf')
def exporter_pdf():
    if not limite('export_pdf', 6, 60):
        return jsonify(message='Trop d’exports. Réessayez dans une minute.'), 429
    if not request.is_json:
        return jsonify(message='Content-Type application/json requis.'), 415
    try:
        p=request.get_json(silent=True)
        r=calcul(p)
        with _lock:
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
        from models.enonce_pdf import generer_enonce
        with _lock:
            fichier=generer_enonce(C,A,b,signes,sens,titre,description)
        return send_file(fichier,mimetype='application/pdf',as_attachment=True,download_name='simplex-enonce.pdf',max_age=0)
    except (KeyError,TypeError,ValueError,OverflowError) as e:
        return jsonify(message=str(e)),400
