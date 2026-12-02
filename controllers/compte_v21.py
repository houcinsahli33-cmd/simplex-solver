"""Fonctions personnelles persistantes. Toutes les mutations utilisent le CSRF global."""
import base64, binascii, hashlib, io, json, time
from flask import Blueprint, g, jsonify, request, session, send_file
from werkzeug.security import check_password_hash, generate_password_hash
from PIL import Image, ImageOps, UnidentifiedImageError
import pymysql
from controllers.espace import lire, ecrire, body
from controllers.auth_controller import stamp, limite_mail
from controllers.simplex_controller import _valider
from database.connexion import get_connection
from models.codes import email_valide, creer_code, consommer, CodeErreur, MailErreur
from models.securite import requis, limite, journal
from models.exercices_pedagogiques import EXERCICES_GUIDES

compte_bp=Blueprint('compte_v21',__name__)

def uid(): return g.utilisateur['id']
def error(message,status=400): return jsonify(message=message),status

def exercice_hash(p):
    C,A,b,s,sens,m=_valider(p)
    data=[list(map(float,C)),[list(map(float,row)) for row in A],list(map(float,b)),[v.replace('≤','<=').replace('≥','>=') for v in s],sens,m]
    return hashlib.sha256(json.dumps(data,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()

def exercices_autorises():
    from models.catalogue_v27 import published, legacy_exercise
    all_ex=published('exercice')
    for r in lire("SELECT donnees FROM contenus WHERE categorie='exercice' AND statut='publie' AND donnees IS NOT NULL"):
        try:
            p=json.loads(r['donnees'])
            if legacy_exercise(p):all_ex.append(p)
        except (ValueError,TypeError): continue
    result={}
    for p in all_ex:
        try: result[exercice_hash(p)]=p
        except (ValueError,KeyError,TypeError,OverflowError): continue
    return result

@compte_bp.get('/api/progression')
@requis()
def progression():
    rows=lire('SELECT exercice_hash FROM progression_exercices WHERE utilisateur_id=%s',(uid(),))
    # Return canonical problem keys to the existing exercise UI, not arbitrary client keys.
    done={r['exercice_hash'] for r in rows}
    return jsonify([ [p['C'],p['A'],p['b'],p['signes'],p['type_optimisation'],p.get('methode','auto')] for k,p in exercices_autorises().items() if k in done])

@compte_bp.post('/api/progression')
@requis()
def progression_update():
    if not limite('progression',60,60): return error('Trop de demandes.',429)
    d=body(); val=d.get('termine')
    try: k=exercice_hash(d.get('exercice'))
    except (ValueError,KeyError,TypeError,OverflowError): return error('Exercice invalide.')
    if type(val)!=bool or k not in exercices_autorises(): return error('Exercice inconnu.')
    if val: ecrire('INSERT IGNORE INTO progression_exercices(utilisateur_id,exercice_hash) VALUES(%s,%s)',(uid(),k))
    else: ecrire('DELETE FROM progression_exercices WHERE utilisateur_id=%s AND exercice_hash=%s',(uid(),k))
    return jsonify(message='Progression enregistrée.')

@compte_bp.get('/api/profil/photo')
@requis()
def photo():
    r=lire('SELECT image FROM photos_profil WHERE utilisateur_id=%s',(uid(),),True)
    if not r:return error('Aucune photo.',404)
    return send_file(io.BytesIO(r['image']),mimetype='image/jpeg',max_age=0)

@compte_bp.post('/api/profil/photo')
@requis()
def photo_update():
    if not limite('photo',10,3600): return error('Trop de demandes.',429)
    raw=body().get('image')
    try:
        if not isinstance(raw,str) or len(raw)>60000:raise ValueError()
        data=base64.b64decode(raw,validate=True)
        with Image.open(io.BytesIO(data)) as im:
            if im.format not in ('JPEG','PNG','WEBP') or max(im.size)>1024 or getattr(im,'n_frames',1)!=1: raise ValueError()
            im=ImageOps.exif_transpose(im).convert('RGB'); im.thumbnail((256,256)); out=io.BytesIO();im.save(out,'JPEG',quality=85)
    except (ValueError,TypeError,OSError,binascii.Error,Image.DecompressionBombError):return error('Image invalide ou trop grande.')
    ecrire('INSERT INTO photos_profil(utilisateur_id,image) VALUES(%s,%s) ON DUPLICATE KEY UPDATE image=VALUES(image)',(uid(),out.getvalue()))
    return jsonify(message='Photo enregistrée.')

@compte_bp.delete('/api/profil/photo')
@requis()
def photo_delete():
    ecrire('DELETE FROM photos_profil WHERE utilisateur_id=%s',(uid(),));return jsonify(message='Photo supprimée.')

def verifier_mot(d):
    p=d.get('mot_de_passe'); row=lire("SELECT mot_de_passe,email FROM utilisateurs WHERE id=%s AND statut='actif' AND role='utilisateur'",(uid(),),True)
    if not row or not isinstance(p,str) or not 1<=len(p)<=128 or not check_password_hash(row['mot_de_passe'],p):raise ValueError('Mot de passe incorrect.')
    return row

@compte_bp.post('/api/profil/email')
@requis()
def email_request():
    if not limite('email_change',5,3600,str(uid())):return error('Trop de demandes.',429)
    try:
        d=body(); row=verifier_mot(d); email=email_valide(d.get('email'))
        if email==row['email']:raise ValueError('Choisissez une nouvelle adresse.')
        if lire('SELECT id FROM utilisateurs WHERE email=%s',(email,),True):raise ValueError('Adresse indisponible.')
        if not limite_mail(email,'email_change'):return error('Trop de demandes.',429)
        nonce=creer_code(email,'email_change',{'id':uid(),'ancien':row['email'],'stamp':stamp(row['mot_de_passe'])})
        session['email_change']={'email':email,'nonce':nonce}
        return jsonify(message='Code envoyé. Il expire dans 3 minutes.')
    except MailErreur as e:return error(str(e),503)
    except ValueError as e:return error(str(e))

@compte_bp.post('/api/profil/email/verifier')
@requis()
def email_verify():
    if not limite('email_verify',15,900,str(uid())):return error('Trop de demandes.',429)
    v=session.get('email_change')
    if not v:return error('Recommencez la demande.')
    try:
        d=body(); row=verifier_mot(d); nouveau_hash=generate_password_hash(d['mot_de_passe'])
        def action(cur,info):
            if info.get('id')!=uid() or info.get('ancien')!=row['email'] or info.get('stamp')!=stamp(row['mot_de_passe']):raise CodeErreur('Demande invalide.')
            cur.execute("UPDATE utilisateurs SET email=%s,mot_de_passe=%s WHERE id=%s AND email=%s AND mot_de_passe=%s AND role='utilisateur' AND statut='actif'",(v['email'],nouveau_hash,uid(),row['email'],row['mot_de_passe']))
            if cur.rowcount!=1:raise CodeErreur('Compte indisponible.')
        consommer(v['email'],'email_change',d.get('code'),action,v['nonce'])
        journal('Changement e-mail',uid()); session.clear()
        return jsonify(message='Adresse modifiée. Reconnectez-vous.')
    except pymysql.IntegrityError:return error('Adresse indisponible.',409)
    except ValueError as e:return error(str(e))

@compte_bp.delete('/api/profil')
@requis()
def compte_delete():
    if not limite('delete_account',5,3600,str(uid())):return error('Trop de demandes.',429)
    d=body()
    if d.get('confirmation')!='SUPPRIMER':return error('Confirmation requise.')
    try:row=verifier_mot(d)
    except ValueError as e:return error(str(e))
    c=get_connection()
    try:
        with c.cursor() as cur:
            cur.execute("DELETE FROM utilisateurs WHERE id=%s AND role='utilisateur' AND statut='actif' AND mot_de_passe=%s",(uid(),row['mot_de_passe']))
            if cur.rowcount!=1:raise ValueError('Compte indisponible.')
            cur.execute('DELETE FROM codes_verification WHERE email=%s',(row['email'],))
        c.commit()
    except ValueError as e:c.rollback();return error(str(e))
    except Exception:c.rollback();raise
    finally:c.close()
    session.clear();return jsonify(message='Compte supprimé.')

@compte_bp.get('/api/support')
@requis()
def support_list():return jsonify(lire('SELECT id,sujet,message,reponse,statut,cree FROM support_demandes WHERE utilisateur_id=%s ORDER BY id DESC LIMIT 100',(uid(),)))

@compte_bp.post('/api/support')
@requis()
def support_create():
    if not limite('support',5,3600,str(uid())):return error('Trop de demandes.',429)
    d=body(); s=d.get('sujet'); m=d.get('message')
    if not isinstance(s,str) or not 1<=len(s.strip())<=150 or not isinstance(m,str) or not 10<=len(m.strip())<=3000:return error('Sujet ou message invalide.')
    ecrire('INSERT INTO support_demandes(utilisateur_id,sujet,message) VALUES(%s,%s,%s)',(uid(),s.strip(),m.strip()));return jsonify(message='Demande transmise.'),201

@compte_bp.get('/api/admin/support')
@requis(True)
def support_admin():return jsonify(lire('SELECT s.id,s.sujet,s.message,s.reponse,s.statut,s.cree,u.email FROM support_demandes s JOIN utilisateurs u ON u.id=s.utilisateur_id ORDER BY s.id DESC LIMIT 300'))

@compte_bp.patch('/api/admin/support/<int:id>')
@requis(True)
def support_reply(id):
    m=body().get('reponse')
    if not isinstance(m,str) or not 1<=len(m.strip())<=3000:return error('Réponse invalide.')
    n=ecrire("UPDATE support_demandes SET reponse=%s,statut='traite' WHERE id=%s AND statut='ouvert'",(m.strip(),id))
    if not n:return error('Demande introuvable ou déjà traitée.',404)
    journal('Réponse support',uid());return jsonify(message='Réponse enregistrée.')
