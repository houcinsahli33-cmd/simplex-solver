import io,json,re,uuid
from flask import Blueprint,request,jsonify,g,send_file,abort
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash,check_password_hash
from PIL import Image,UnidentifiedImageError
from models.catalogue_v27 import resources,initial,visible_asset,ASSET,KINDS
from models.securite import requis,limite,journal
from models.codes import email_valide,mot_valide
from database.connexion import get_connection
from controllers.espace import lire,ecrire
from controllers.simplex_controller import _valider
import pymysql
bp27=Blueprint('admin_v27',__name__)
MAX_FILE=2*1024*1024

def text(d,k,maxlen=16000,required=True):
    v=d.get(k,'')
    if not isinstance(v,str) or len(v)>maxlen or (required and not v.strip()):raise ValueError('Champ invalide : '+k)
    return v.strip()
def lines(d,k):
    v=d.get(k)
    if not isinstance(v,list) or not 1<=len(v)<=100 or any(not isinstance(x,str) or not x.strip() or len(x)>4000 for x in v):raise ValueError('Liste invalide : '+k)
    return v

def asset(d,k,mime):
    v=d.get(k)
    if not v:return None
    if not isinstance(v,str) or not ASSET.fullmatch(v):raise ValueError('Fichier invalide.')
    r=lire('SELECT mime,taille FROM fichiers_v27 WHERE id=%s',(v,),True)
    if not r or not r['mime'].startswith(mime):raise ValueError('Type de fichier incorrect.')
    d[k]=v
    return r

@bp27.get('/api/admin/v27/catalogue')
@requis(True)
def catalogue():return jsonify(resources(strict=True))

@bp27.post('/api/admin/v27/catalogue')
@requis(True)
def save():
    body=request.get_json(silent=True) or {}; cat=body.get('categorie'); key=body.get('cle'); order=body.get('ordre'); status=body.get('statut'); d=body.get('donnees')
    if cat not in KINDS or type(order)!=int or not 1<=order<=999 or status not in ('publie','brouillon','archive') or not isinstance(d,dict):return jsonify(message='Données invalides.'),400
    old=resources(strict=True); row=next((r for r in old if r['categorie']==cat and r['cle']==key),None)
    if key is not None and row is None:return jsonify(message='Ressource introuvable.'),404
    key=key or (cat+'-'+uuid.uuid4().hex)
    # Prevent a catalogue with no usable chapters or guided exercises.
    if status!='publie' and row and row['statut']=='publie' and cat in ('cours','exercice') and sum(r['categorie']==cat and r['statut']=='publie' for r in old)<=1:return jsonify(message='Conservez au moins une ressource publiée.'),400
    try:
        clean={'titre':text(d,'titre',200)}
        if cat=='cours':
            for k in ('definition','objectif','exercice','corrige'):clean[k]=text(d,k)
            for k in ('formule','termes','exemple'):clean[k]=lines(d,k)
            sections=d.get('sections');
            if not isinstance(sections,list) or not 1<=len(sections)<=50 or any(not isinstance(x,list) or len(x)!=2 or any(not isinstance(t,str) or not t.strip() or len(t)>16000 for t in x) for x in sections):raise ValueError('Sections approfondies invalides.')
            clean['sections']=sections; clean['slug']=row['donnees'].get('slug',key) if row else key
            if row and row['donnees'].get('pdf_initial'):clean['pdf_initial']=row['donnees']['pdf_initial']
            r=asset(d,'pdf_id','application/pdf')
            if r:clean.update(pdf_id=d['pdf_id'],pdf_taille=r['taille'])
            if status=='publie' and not (clean.get('pdf_id') or clean.get('pdf_initial')):raise ValueError('Ajoutez le support PDF.')
        elif cat=='exercice':
            C,A,b,signes,sens,methode=_valider(d); clean.update(C=C,A=A,b=b,signes=signes,type_optimisation=sens,methode=methode)
            for k in ('description','theme','attendu'):clean[k]=text(d,k,12000)
            clean['solution']=text(d,'solution',16000,False)
            if row and row['donnees'].get('image'):clean['image']=row['donnees']['image']
            if asset(d,'image_id','image/'):clean['image_id']=d['image_id']
        else:
            clean['slug']=key;clean['numero']=order
            clean['description']=text(d,'description',16000,False)
            for k in ('enonce_id','corrige_id'):
                if asset(d,k,'application/pdf'):clean[k]=d[k]
                elif status=='publie' and not any(x['cle']==key and x['categorie']=='td' for x in initial()):raise ValueError('Ajoutez les deux PDF du TD.')
        payload=json.dumps(clean,ensure_ascii=False,allow_nan=False)
        if len(payload.encode())>60000:raise ValueError('Contenu trop long.')
    except (ValueError,TypeError,KeyError,OverflowError) as e:return jsonify(message=str(e)),400
    ecrire('INSERT INTO catalogue_v27(categorie,cle,ordre,statut,donnees) VALUES(%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE ordre=VALUES(ordre),statut=VALUES(statut),donnees=VALUES(donnees)',(cat,key,order,status,payload))
    journal('Catalogue V27 : '+cat,g.utilisateur['id']);return jsonify(message='Ressource enregistrée.',cle=key)

@bp27.post('/api/admin/v27/fichiers')
@requis(True)
def upload():
    if not limite('catalogue-upload',30,3600,str(g.utilisateur['id'])):return jsonify(message='Limite de téléversements atteinte.'),429
    request.max_content_length=MAX_FILE+65536
    f=request.files.get('fichier')
    if not f:return jsonify(message='Choisissez un fichier.'),400
    data=f.stream.read(MAX_FILE+1); name=secure_filename(f.filename or '')[:180]
    if not data or len(data)>MAX_FILE:return jsonify(message='Fichier de 2 Mo maximum.'),400
    if data.startswith(b'%PDF-') and b'%%EOF' in data[-2048:]:mime='application/pdf'
    else:
        try:
            im=Image.open(io.BytesIO(data)); fmt=im.format
            if fmt not in ('JPEG','PNG','WEBP') or im.width*im.height>16_000_000:raise ValueError()
            im.load(); out=io.BytesIO(); im.convert('RGB').save(out,'JPEG',quality=85); data=out.getvalue(); mime='image/jpeg'
            if len(data)>MAX_FILE:raise ValueError()
        except (ValueError,UnidentifiedImageError,OSError,Image.DecompressionBombError):return jsonify(message='PDF, JPEG, PNG ou WebP valide requis.'),400
    key=uuid.uuid4().hex;ecrire('INSERT INTO fichiers_v27(id,nom,mime,donnees,taille,cree_par) VALUES(%s,%s,%s,%s,%s,%s)',(key,name or 'document',mime,data,len(data),g.utilisateur['id']))
    return jsonify(id=key,nom=name,taille=len(data),mime=mime),201

def serve_asset(id,public=True):
    if not isinstance(id,str) or not ASSET.fullmatch(id) or (public and not visible_asset(id)):abort(404)
    r=lire('SELECT nom,mime,donnees FROM fichiers_v27 WHERE id=%s',(id,),True)
    if not r:abort(404)
    return send_file(io.BytesIO(r['donnees']),mimetype=r['mime'],as_attachment=r['mime']=='application/pdf',download_name=r['nom'],max_age=0)
@bp27.get('/catalogue-fichier/<id>')
def download_real(id):return serve_asset(id)

@bp27.get('/api/admin/v27/moderation')
@requis(True)
def moderation():
    return jsonify(lire('SELECT m.utilisateur_id,m.statut,m.motif,m.date_creation FROM moderation_v27 m JOIN (SELECT utilisateur_id,MAX(id) id FROM moderation_v27 GROUP BY utilisateur_id) last_m ON last_m.id=m.id'))

@bp27.patch('/api/admin/v27/utilisateurs/<int:id>')
@requis(True)
def moderate(id):
    d=request.get_json(silent=True) or {}; status=d.get('statut'); uid=g.utilisateur['id']
    if status not in ('actif','bloque') or id==uid:return jsonify(message='Action interdite.'),400
    try:motif=text(d,'motif',1000)
    except ValueError as e:return jsonify(message=str(e)),400
    c=get_connection()
    try:
        with c.cursor() as cur:
            cur.execute("SELECT statut FROM utilisateurs WHERE id=%s AND role='utilisateur' FOR UPDATE",(id,)); r=cur.fetchone()
            if not r:return jsonify(message='Utilisateur introuvable.'),404
            if r['statut']==status:return jsonify(message='Statut déjà appliqué.'),409
            cur.execute('UPDATE utilisateurs SET statut=%s WHERE id=%s',(status,id))
            cur.execute('INSERT INTO moderation_v27(utilisateur_id,administrateur_id,statut,motif) VALUES(%s,%s,%s,%s)',(id,uid,status,motif))
        c.commit()
    except Exception:c.rollback();raise
    finally:c.close()
    journal('Modération utilisateur',uid);return jsonify(message='Statut mis à jour.')

@bp27.post('/api/admin/v27/administrateurs')
@requis(True)
def new_admin():
    uid=g.utilisateur['id']; d=request.get_json(silent=True) or {}
    if not limite('creation-admin',5,3600,str(uid)):return jsonify(message='Trop de tentatives.'),429
    try:
        nom=text(d,'nom',100);prenom=text(d,'prenom',100);email=email_valide(d.get('email'));password=mot_valide(d.get('mot_de_passe'),d.get('confirmation'))
        current=d.get('mot_de_passe_actuel')
        if not isinstance(current,str) or len(current)>128:raise ValueError('Mot de passe actuel requis.')
    except ValueError as e:return jsonify(message=str(e)),400
    c=get_connection()
    try:
        with c.cursor() as cur:
            cur.execute("SELECT mot_de_passe FROM utilisateurs WHERE id=%s AND role='administrateur' AND statut='actif'",(uid,)); r=cur.fetchone()
            if not r or not check_password_hash(r['mot_de_passe'],current):return jsonify(message='Mot de passe administrateur incorrect.'),403
            cur.execute("INSERT INTO utilisateurs(nom,prenom,email,mot_de_passe,role,statut) VALUES(%s,%s,%s,%s,'administrateur','actif')",(nom,prenom,email,generate_password_hash(password)))
            cur.execute('INSERT INTO parametres(utilisateur_id) VALUES(%s)',(cur.lastrowid,))
        c.commit()
    except pymysql.IntegrityError:c.rollback();return jsonify(message='Adresse déjà utilisée.'),409
    except Exception:c.rollback();raise
    finally:c.close()
    journal('Création administrateur',uid);return jsonify(message='Administrateur créé.'),201
