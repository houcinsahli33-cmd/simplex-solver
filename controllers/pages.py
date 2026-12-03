from models.cache_accueil_v32 import render_home_cached
from flask import Blueprint, render_template, g, redirect, url_for, abort, request, send_from_directory, session, make_response
from pathlib import Path
import time
from models.cours_academiques import CHAPITRES, supports
from models.contenu import COURS
from models.exercices_pedagogiques import EXERCICES_GUIDES, SERIES, PDF_AUTORISES
from models.catalogue_v27 import published, library
from controllers.admin_v27 import serve_asset
import re
pages_bp=Blueprint('pages',__name__)
PAGES={
'accueil':('Accueil','⌂'), 'nouveau':('Nouveau problème','＋'), 'modelisation':('Modélisation','▤'), 'standard':('Forme standard','▧'), 'resolution':('Résolution','▦'), 'graphique':('Graphique','▥'), 'resultats':('Résultats','✓'), 'cours':('Cours','▣'), 'exercices':('Exercices','☷'), 'a-propos':('À propos','ⓘ'),
'connexion':('Connexion','♙'),'inscription':('Créer un compte','＋'),'verification':('Vérification par code','◇'),'mot-de-passe-oublie':('Mot de passe oublié','⌕'),'reinitialisation':('Réinitialisation du mot de passe','◇'),
'inscription-confirmee':('Compte créé','✓'),'reinitialisation-confirmee':('Réinitialisation confirmée','✓'),
'compte':('Mon compte','♙'),'historique':('Historique des calculs','◷'),'admin':('Tableau de bord','▥'),'admin/utilisateurs':('Gestion des utilisateurs','♙'),'admin/contenus':('Cours et exercices','▣'),'admin/journaux':('Journaux de sécurité','▤'),'admin/parametres':('Paramètres de la plateforme','⚙')}
@pages_bp.get('/')
def index():return page('accueil')
@pages_bp.get('/<path:nom>')
def page(nom):
    if nom not in PAGES:abort(404)
    if nom.startswith('admin'):
        abort(403 if g.utilisateur else 404)
    if nom in ('compte','historique'):
        if not g.utilisateur:return redirect('/connexion')
        return render_template('espace_v20.html',mode='user',vue='history' if nom=='historique' else 'home',uid=g.utilisateur['id'],exercices=published('exercice'),series=published('td'))
    if nom in ('connexion','inscription','verification','mot-de-passe-oublie','reinitialisation','inscription-confirmee','reinitialisation-confirmee'):
        v=session.get('verification') or {}; grant=session.get('reset_grant') or {}
        age=max(0,time.time()-v.get('issued',0)); remaining=max(0,180-int(age)) if v else 0
        grant_remaining=max(0,180-int(max(0,time.time()-grant.get('issued',0)))) if grant else 0
        success=session.get('auth_success')
        if nom=='inscription-confirmee' and success!='inscription':return redirect('/connexion')
        if nom=='reinitialisation-confirmee' and success!='reset':return redirect('/connexion')
        response=make_response(render_template('auth_v17.html',page=nom,titre=PAGES[nom][0],verification=bool(v),usage=v.get('usage',''),remaining=remaining,resend_after=max(0,60-int(age)) if v else 0,grant_remaining=grant_remaining))
        response.headers['Cache-Control']='no-store'
        return response
    if nom=='cours':
        numero=request.args.get('chapitre',1,type=int)
        chapitres=published('cours')
        if not 1<=numero<=len(chapitres):abort(404)
        fichiers=library(chapitres)
        return render_template('cours_v8.html',page=nom,titre=PAGES[nom][0],pages=PAGES,chapitres=chapitres,chapitre=chapitres[numero-1],numero=numero,fichiers=fichiers,cours_initiaux=COURS,taille=round(sum(f['taille'] for f in fichiers)/1024))
    if nom=='exercices':
        return render_template('exercices_v12.html',page=nom,titre=PAGES[nom][0],pages=PAGES,exercices=published('exercice'),series=published('td'))
    template = 'public_v4.html'  if nom in ('accueil','nouveau','modelisation','standard','resolution','graphique','resultats','cours','exercices','a-propos') else 'page.html'
    return render_home_cached(template,page=nom,titre=PAGES[nom][0],pages=PAGES)

@pages_bp.get('/cours/pdf/<nom>')
def telecharger_cours(nom):
    match=re.fullmatch(r'v27-([a-f0-9]{32})\.pdf',nom)
    if match:return serve_asset(match.group(1))
    autorises={f['nom'] for f in library(published('cours'))}|{'cours-complet.pdf'}
    if nom not in autorises:abort(404)
    dossier=Path(__file__).resolve().parents[1]/'static'/'cours'
    # V32_COURS_PDF_BILINGUES: preserve the original allowlist and French files.
    noms_anglais = {'01-programmation-lineaire.pdf': '01-linear-programming-en.pdf', '02-principe-simplexe.pdf': '02-simplex-principles-en.pdf', '03-tableau-simplexe.pdf': '03-simplex-tableau-en.pdf', '04-regles-pivot.pdf': '04-pivot-rules-en.pdf', '05-cas-particuliers.pdf': '05-special-cases-en.pdf', '06-grand-m.pdf': '06-big-m-en.pdf', '07-deux-phases.pdf': '07-two-phase-method-en.pdf', 'cours-complet.pdf': 'complete-course-en.pdf'}
    langue = request.args.get('lang', request.cookies.get('simplex_lang', 'fr'))
    anglais = langue == 'en' and nom in noms_anglais
    if anglais:
        response = send_from_directory(dossier/'en', nom, as_attachment=True,
                                       download_name=noms_anglais[nom], mimetype='application/pdf')
    else:
        response = send_from_directory(dossier, nom, as_attachment=True,
                                       download_name=nom, mimetype='application/pdf')
    response.headers['Content-Language'] = 'en' if anglais else 'fr'
    response.vary.add('Cookie')
    response.headers['Cache-Control'] = 'private, no-store'
    return response

@pages_bp.get('/exercices/td/<nom>')
def telecharger_td(nom):
    match=re.fullmatch(r'(.+)-(enonce|corrige)\.pdf',nom)
    if not match:abort(404)
    td=next((s for s in published('td') if s['slug']==match.group(1)),None)
    if not td:abort(404)
    if td.get(match.group(2)+'_id'):return serve_asset(td[match.group(2)+'_id'])
    if nom not in PDF_AUTORISES:abort(404)
    # V32_TD_PDF_BILINGUES
    dossier = Path(__file__).resolve().parents[1]/'static'/'td'
    noms_anglais = {'td1-corrige.pdf': 'td1-solutions-en.pdf', 'td1-enonce.pdf': 'td1-problem-sheet-en.pdf', 'td2-corrige.pdf': 'td2-solutions-en.pdf', 'td2-enonce.pdf': 'td2-problem-sheet-en.pdf', 'td3-corrige.pdf': 'td3-solutions-en.pdf', 'td3-enonce.pdf': 'td3-problem-sheet-en.pdf'}
    langue = request.args.get('lang', request.cookies.get('simplex_lang', 'fr'))
    anglais = langue == 'en' and nom in noms_anglais
    response = send_from_directory(dossier/'en' if anglais else dossier, nom, as_attachment=True,
                                   download_name=noms_anglais[nom] if anglais else nom, mimetype='application/pdf')
    response.headers['Content-Language'] = 'en' if anglais else 'fr'
    response.vary.add('Cookie')
    response.headers['Cache-Control'] = 'private, no-store'
    return response

@pages_bp.post('/api/contact')
def contact():
    from flask import jsonify
    from models.contact import valider_contact, envoyer_contact
    from models.codes import MailErreur
    from models.securite import limite
    if not limite('contact_ip', 5, 3600):
        return jsonify(message='Trop de demandes. Réessayez dans une heure.'), 429
    try:
        donnees = valider_contact(request.get_json(silent=True))
        if not limite('contact_email', 3, 3600, donnees['email']):
            return jsonify(message='Trop de demandes. Réessayez dans une heure.'), 429
        envoyer_contact(donnees)
        return jsonify(message='Votre message a été transmis au service de messagerie.')
    except ValueError as e:
        return jsonify(message=str(e)), 400
    except MailErreur as e:
        return jsonify(message=str(e)), 503


def administration_privee():
    return render_template('espace_v20.html',mode='admin',vue='dashboard' if g.utilisateur else 'login',uid=g.utilisateur['id'] if g.utilisateur else '',exercices=[],series=SERIES)
