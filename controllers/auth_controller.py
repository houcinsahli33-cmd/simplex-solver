import secrets, hmac, hashlib, time
from flask import Blueprint, request, jsonify, session, g, current_app
from werkzeug.security import generate_password_hash
from models.utilisateur import authentifier, rechercher_par_id, rechercher_par_email, actualiser_connexion, rechercher_session
from models.codes import email_valide,mot_valide,creer_code,consommer,CodeErreur,MailErreur,verifier_reset,consommer_reset
from models.securite import limite,journal,configuration
from database.connexion import get_connection
import pymysql
from models.sessions_privees import role_attendu, contexte_admin

auth_bp=Blueprint('auth',__name__)
@auth_bp.before_app_request
def charger_utilisateur():
    g.utilisateur=None
    uid=session.get('utilisateur_id')
    if uid is not None:
        u=rechercher_session(uid)
        if u and u['statut']=='actif' and hmac.compare_digest(session.get('auth_stamp',''),stamp(u['mot_de_passe'])):
            if u.get('role')==role_attendu():
                u.pop('mot_de_passe'); g.utilisateur=u
            else: session.clear()
        else: session.clear()
    if request.method not in ('GET','HEAD','OPTIONS'):
        a=session.get('csrf_token',''); b=request.headers.get('X-CSRF-Token','')
        if not a or not hmac.compare_digest(a.encode(),b.encode()): return jsonify(message='Requête non autorisée (CSRF).'),403

@auth_bp.get('/api/auth/csrf')
def csrf():
    session.setdefault('csrf_token',secrets.token_hex(32))
    return jsonify(csrf_token=session['csrf_token'])

def data():
    d=request.get_json(silent=True)
    if not isinstance(d,dict): raise ValueError('Données invalides.')
    return d

def stamp(password_hash):
    return hmac.new(current_app.config['SECRET_KEY'].encode(),password_hash.encode(),hashlib.sha256).hexdigest()

def connexion_ok(u):
    current=rechercher_session(u['id'])
    if not current or current['statut']!='actif' or current.get('role')!=role_attendu():return jsonify(message='Compte indisponible.'),401
    auth_stamp=stamp(current['mot_de_passe'])
    actualiser_connexion(u['id']); session.clear(); session['utilisateur_id']=u['id']; session['auth_stamp']=auth_stamp; session['csrf_token']=secrets.token_hex(32); session.permanent=True
    journal('Connexion',u['id'])
    return jsonify(message='Connexion réussie.',utilisateur=u,csrf_token=session['csrf_token'])

def erreur(e): return jsonify(message=str(e)),503 if isinstance(e,MailErreur) else 400

def debut_verification(email,usage,nonce,issued):
    session.pop('reset_grant',None); session.pop('auth_success',None)
    session['verification']={'email':email,'usage':usage,'nonce':nonce,'issued':issued}

def limite_mail(email,usage):
    return limite('mail_ip',10,3600) and limite('mail_'+usage,5,3600,email)

@auth_bp.post('/api/auth/connexion')
def connexion():
    if not limite('login',10,900): return jsonify(message='Trop de tentatives. Réessayez dans 15 minutes.'),429
    try:
        d=data(); email=email_valide(d.get('email')); p=d.get('mot_de_passe')
        if not isinstance(p,str) or not 1<=len(p)<=128: raise ValueError('Identifiants invalides.')
        if not limite('login_email',8,900,email): return jsonify(message='Trop de tentatives.'),429
        u=authentifier(email,p)
        if not u or u.get('role')!=role_attendu(): journal('Échec de connexion'); return jsonify(message='Identifiants incorrects ou compte indisponible.'),401
        if configuration()['double_auth'] or (contexte_admin() and current_app.config.get('SIMPLEX_PRODUCTION')):
            if not limite_mail(email,'connexion'): return jsonify(message='Trop de demandes.'),429
            issued=time.time(); nonce=creer_code(email,'connexion',{'id':u['id'],'auth_stamp':stamp(rechercher_session(u['id'])['mot_de_passe'])}); debut_verification(email,'connexion',nonce,issued)
            return jsonify(message='Code envoyé.',verification=True)
        return connexion_ok(u)
    except (ValueError,MailErreur) as e: return erreur(e)

@auth_bp.post('/api/auth/inscription')
def inscription():
    try:
        d=data(); email=email_valide(d.get('email')); p=mot_valide(d.get('mot_de_passe'),d.get('confirmation'))
        nom=d.get('nom'); prenom=d.get('prenom')
        if not all(isinstance(v,str) and 1<=len(v.strip())<=100 for v in (nom,prenom)): raise ValueError('Nom et prénom requis.')
        if not limite_mail(email,'inscription'): return jsonify(message='Trop de demandes.'),429
        issued=time.time()
        nonce=secrets.token_hex(16) if rechercher_par_email(email) else creer_code(email,'inscription',{'nom':nom.strip(),'prenom':prenom.strip(),'hash':generate_password_hash(p)})
        debut_verification(email,'inscription',nonce,issued)
        return jsonify(message='Si cette adresse est disponible, un code sera envoyé. Sinon, connectez-vous ou réinitialisez votre mot de passe.')
    except (ValueError,MailErreur) as e: return erreur(e)

@auth_bp.post('/api/auth/oubli')
def oubli():
    try:
        email=email_valide(data().get('email'))
        if not limite_mail(email,'reset'): return jsonify(message='Trop de demandes.'),429
        u=rechercher_par_email(email)
        issued=time.time()
        nonce=creer_code(email,'reset',{'id':u['id']}) if u and u['statut']=='actif' else secrets.token_hex(16)
        debut_verification(email,'reset',nonce,issued)
        return jsonify(message='Si le compte est actif, un code sera envoyé.')
    except (ValueError,MailErreur) as e:return erreur(e)

@auth_bp.post('/api/auth/renvoyer')
def renvoyer():
    v=session.get('verification')
    if not v or (contexte_admin() and v.get('usage')!='connexion'): return jsonify(message='Recommencez la demande.'),400
    if time.time()-v.get('issued',0)<60:return jsonify(message='Patientez 60 secondes avant un nouvel envoi.'),429
    if not limite_mail(v['email'],v['usage']):return jsonify(message='Trop de demandes.'),429
    try:
        issued=time.time()
        u=rechercher_par_email(v['email'])
        fictif=(v['usage']=='inscription' and u) or (v['usage']=='reset' and (not u or u['statut']!='actif'))
        nonce=secrets.token_hex(16) if fictif else creer_code(v['email'],v['usage'],renvoi=True,nonce=v.get('nonce'))
        debut_verification(v['email'],v['usage'],nonce,issued)
        return jsonify(message='Si la demande est valide, un nouveau code sera envoyé.',remaining=max(0,180-int(time.time()-issued)),resend_after=max(0,60-int(time.time()-issued)))
    except (ValueError,MailErreur) as e: return erreur(e)

@auth_bp.post('/api/auth/verifier')
def verifier():
    if not limite('code',15,900): return jsonify(message='Trop de tentatives.'),429
    v=session.get('verification')
    if not v or (contexte_admin() and v.get('usage')!='connexion'):return jsonify(message='Recommencez la demande.'),400
    try:
        if v['usage']=='reset':
            grant=verifier_reset(v['email'],data().get('code'),v.get('nonce'))
            session.pop('verification',None)
            session['reset_grant']={'email':v['email'],'nonce':grant,'issued':time.time()}
            return jsonify(message='Code vérifié.',reset_verified=True)
        def action(cur,d):
            if v['usage']=='inscription':
                cur.execute('INSERT INTO utilisateurs(nom,prenom,email,mot_de_passe,role,statut) VALUES (%s,%s,%s,%s,\'utilisateur\',\'actif\')',(d['nom'],d['prenom'],v['email'],d['hash']))
                uid=cur.lastrowid; cur.execute('INSERT INTO parametres(utilisateur_id) VALUES (%s)',(uid,)); cur.execute('INSERT INTO notifications(utilisateur_id,titre,message) VALUES (%s,%s,%s)',(uid,'Bienvenue','Votre compte Simplex Solver est activé.')); return uid
            cur.execute('SELECT id,email,mot_de_passe FROM utilisateurs WHERE id=%s AND statut=\'actif\' AND role=%s FOR UPDATE',(d['id'],role_attendu()))
            row=cur.fetchone()
            if not row or row['email']!=v['email'] or d.get('auth_stamp')!=stamp(row['mot_de_passe']):raise CodeErreur('Compte indisponible.')
            return d['id']
        uid=consommer(v['email'],v['usage'],data().get('code'),action,v.get('nonce'))
        if v['usage']=='inscription':
            journal('Inscription',uid); session.clear(); session['auth_success']='inscription'
            return jsonify(message='Compte créé avec succès.',inscription_confirmee=True)
        return connexion_ok(rechercher_par_id(uid))
    except pymysql.IntegrityError:return jsonify(message='Compte indisponible. Essayez la connexion.'),409
    except ValueError as e:return erreur(e)

@auth_bp.post('/api/auth/reset')
def reset():
    if not limite('code',15,900):return jsonify(message='Trop de tentatives.'),429
    v=session.get('reset_grant')
    if not v:return jsonify(message='Vérifiez d’abord le code reçu par e-mail.'),400
    try:
        d=data(); p=mot_valide(d.get('mot_de_passe'),d.get('confirmation')); hashed=generate_password_hash(p)
        def action(cur,info):
            cur.execute('UPDATE utilisateurs SET mot_de_passe=%s WHERE id=%s AND statut=\'actif\' AND email=%s',(hashed,info['id'],v['email']))
            if cur.rowcount!=1:raise CodeErreur('Compte indisponible.')
            return info['id']
        uid=consommer_reset(v['email'],v.get('nonce'),action); session.clear(); session['auth_success']='reset'; journal('Réinitialisation du mot de passe',uid)
        return jsonify(message='Mot de passe réinitialisé.')
    except ValueError as e:return erreur(e)

@auth_bp.get('/api/auth/session')
def session_active():
    return (jsonify(connecte=True,utilisateur=g.utilisateur) if g.utilisateur else (jsonify(connecte=False),401))
@auth_bp.post('/api/auth/deconnexion')
def deconnexion():
    if g.utilisateur:journal('Déconnexion',g.utilisateur['id'])
    session.clear();return jsonify(message='Déconnexion réussie.')
