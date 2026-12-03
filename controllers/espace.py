import json
from flask import Blueprint, request, jsonify, g, session
from database.connexion import get_connection
from models.securite import requis, journal, configuration, limite
from models.contenu import COURS,EXERCICES
from controllers.simplex_controller import calcul, _valider
from werkzeug.security import generate_password_hash, check_password_hash
espace_bp=Blueprint('espace',__name__)
def lire(sql,args=(),un=False):
    c=get_connection()
    try:
        with c.cursor() as cur:
            cur.execute(sql,args);return cur.fetchone() if un else cur.fetchall()
    finally:c.close()
def ecrire(sql,args=()):
    c=get_connection()
    try:
        with c.cursor() as cur:cur.execute(sql,args); n=cur.rowcount
        c.commit();return n
    except Exception:c.rollback();raise
    finally:c.close()
def body():
    d=request.get_json(silent=True)
    return d if isinstance(d,dict) else {}
@espace_bp.get('/api/contenus')
def contenus():
    import pymysql
    try: rows=lire("SELECT id,categorie,titre,contenu,donnees FROM contenus WHERE statut='publie' ORDER BY id")
    except (pymysql.MySQLError,KeyError):return jsonify(cours=[{'titre':a,'contenu':b} for a,b in COURS],exercices=EXERCICES)
    from models.catalogue_v27 import legacy_exercise
    exercices=[dict(json.loads(r['donnees']),titre=r['titre'],solution=r['contenu']) for r in rows if r['categorie']=='exercice' and r['donnees']]
    return jsonify(cours=[r for r in rows if r['categorie']=='cours'],exercices=[p for p in exercices if legacy_exercise(p)])
@espace_bp.get('/api/historique')
@requis()
def historique():return jsonify(lire('SELECT r.id,p.titre,p.type_optimisation,r.methode,r.statut,r.valeur_optimale,r.date_resolution, EXISTS(SELECT 1 FROM favoris f WHERE f.resolution_id=r.id AND f.utilisateur_id=p.utilisateur_id) AS favori FROM resolutions r JOIN problemes p ON p.id=r.probleme_id WHERE p.utilisateur_id=%s ORDER BY r.id DESC LIMIT 200',(g.utilisateur['id'],)))
@espace_bp.post('/api/historique')
@requis()
def enregistrer():
    if not limite('save',15,60):return jsonify(message='Trop de demandes.'),429
    d=body(); titre=d.get('titre','Mon problème')
    if not isinstance(titre,str) or not 1<=len(titre.strip())<=200:return jsonify(message='Titre invalide.'),400
    try:
        C,A,b,signes,sens,methode=_valider(d);r=calcul(d,False)
    except (ValueError,TypeError,KeyError,OverflowError) as e:return jsonify(message=str(e)),400
    c=get_connection(); uid=g.utilisateur['id']; dump=lambda v:json.dumps(v,ensure_ascii=False,allow_nan=False)
    try:
        with c.cursor() as cur:
            cur.execute('INSERT INTO problemes(utilisateur_id,titre,type_optimisation,nombre_variables,nombre_contraintes,coefficients_objectif) VALUES(%s,%s,%s,%s,%s,%s)',(uid,titre.strip(),sens,len(C),len(b),dump(C))); pid=cur.lastrowid
            cur.executemany('INSERT INTO contraintes(probleme_id,numero,coefficients,signe,second_membre) VALUES(%s,%s,%s,%s,%s)',[(pid,i,dump(a),s.replace('≤','<=').replace('≥','>='),v) for i,(a,v,s) in enumerate(zip(A,b,signes),1)])
            p={'C':C,'A':A,'b':b,'signes':signes,'type_optimisation':sens,'methode':methode,'titre':titre}
            cur.execute('INSERT INTO resolutions(probleme_id,methode,statut,valeur_optimale,solution,donnees_probleme,nombre_iterations,solution_multiple,degenerescence,temps_execution) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',(pid,r['methode'],r['statut'],r['z'],dump(r['x']),dump(p),r['pivots'],r['solutions_multiples'],r['degenerescence'],r['temps_execution']));rid=cur.lastrowid
            for i,e in enumerate(r['historique']):cur.execute('INSERT INTO iterations(resolution_id,numero,phase,tableau,variables_base,rapports,variable_entrante,variable_sortante,pivot) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)',(rid,i,e['phase'][:50],dump(e['tableau']),dump([e['noms'][j] for j in e['base']]),dump(e['rapports']),e['noms'][e['entrante']] if e['entrante'] is not None else None,e['noms'][e['base'][e['sortante']]] if e['sortante'] is not None else None,e['pivot']))
            cur.execute('INSERT INTO notifications(utilisateur_id,titre,message) SELECT %s,%s,%s FROM parametres WHERE utilisateur_id=%s AND notifications_actives=1',(uid,'Résolution enregistrée',titre.strip(),uid))
        c.commit()
    except Exception:c.rollback();raise
    finally:c.close()
    journal('Enregistrement résolution',uid);return jsonify(message='Résolution enregistrée.',id=rid),201
@espace_bp.get('/api/historique/<int:id>')
@requis()
def ouvrir(id):
    r=lire('SELECT r.donnees_probleme FROM resolutions r JOIN problemes p ON p.id=r.probleme_id WHERE r.id=%s AND p.utilisateur_id=%s',(id,g.utilisateur['id']),True)
    if not r:return jsonify(message='Introuvable.'),404
    return jsonify(json.loads(r['donnees_probleme']))
@espace_bp.delete('/api/historique/<int:id>')
@requis()
def supprimer(id):
    n=ecrire('DELETE p FROM problemes p JOIN resolutions r ON r.probleme_id=p.id WHERE r.id=%s AND p.utilisateur_id=%s',(id,g.utilisateur['id']))
    return (jsonify(message='Supprimé.'),200) if n else (jsonify(message='Introuvable.'),404)
@espace_bp.get('/api/profil')
@requis()
def profil():return jsonify(utilisateur=g.utilisateur,parametres=lire('SELECT theme,langue,notifications_actives,precision_decimale,methode_par_defaut FROM parametres WHERE utilisateur_id=%s',(g.utilisateur['id'],),True))
@espace_bp.patch('/api/profil')
@requis()
def modifier_profil():
    d=body(); nom=d.get('nom'); prenom=d.get('prenom')
    if not all(isinstance(v,str) and 1<=len(v.strip())<=100 for v in (nom,prenom)):return jsonify(message='Nom et prénom invalides.'),400
    ecrire('UPDATE utilisateurs SET nom=%s,prenom=%s WHERE id=%s',(nom.strip(),prenom.strip(),g.utilisateur['id']));return jsonify(message='Profil mis à jour.')
@espace_bp.patch('/api/preferences')
@requis()
def prefs():
    d=body(); p=d.get('precision_decimale'); m=d.get('methode_par_defaut'); notif=d.get('notifications_actives')
    if type(p)!=int or not 0<=p<=10 or m not in ('auto','classique','grand_m','deux_phases') or type(notif)!=bool:return jsonify(message='Préférences invalides.'),400
    ecrire('UPDATE parametres SET precision_decimale=%s,methode_par_defaut=%s,notifications_actives=%s WHERE utilisateur_id=%s',(p,m,notif,g.utilisateur['id']));return jsonify(message='Préférences enregistrées.')
@espace_bp.get('/api/admin/notifications')
@espace_bp.get('/api/notifications')
@requis()
def notifications():return jsonify(lire('SELECT id,titre,message,lu,date_creation FROM notifications WHERE utilisateur_id=%s ORDER BY id DESC LIMIT 100',(g.utilisateur['id'],)))
@espace_bp.post('/api/admin/notifications/lues')
@espace_bp.post('/api/notifications/lues')
@requis()
def lues():ecrire('UPDATE notifications SET lu=1 WHERE utilisateur_id=%s',(g.utilisateur['id'],));return jsonify(message='Notifications lues.')
@espace_bp.get('/api/admin/stats')
@requis(True)
def stats():
    r=lire('SELECT (SELECT COUNT(*) FROM utilisateurs WHERE role=\'utilisateur\') AS utilisateurs,(SELECT COUNT(*) FROM utilisateurs WHERE role=\'administrateur\') AS administrateurs,(SELECT COUNT(*) FROM resolutions) AS resolutions,(SELECT COUNT(*) FROM contenus WHERE categorie=\'cours\' AND statut=\'publie\') AS cours,(SELECT COUNT(*) FROM contenus WHERE categorie=\'exercice\' AND statut=\'publie\') AS exercices',un=True)
    r['jours']=lire('SELECT DATE(date_resolution) AS jour, COUNT(*) AS total FROM resolutions WHERE date_resolution>=DATE_SUB(CURDATE(),INTERVAL 6 DAY) GROUP BY DATE(date_resolution) ORDER BY jour');return jsonify(r)
@espace_bp.get('/api/admin/utilisateurs')
@requis(True)
def users():return jsonify(lire('SELECT id,nom,prenom,email,role,statut,date_creation FROM utilisateurs ORDER BY id DESC LIMIT 500'))
@espace_bp.patch('/api/admin/utilisateurs/<int:id>')
@requis(True)
def user_status(id):
    from controllers.admin_v27 import moderate
    return moderate(id)
@espace_bp.get('/api/admin/contenus')
@requis(True)
def admin_contents():return jsonify(lire('SELECT * FROM contenus ORDER BY id DESC LIMIT 300'))
@espace_bp.post('/api/admin/contenus')
@requis(True)
def create_content():
    d=body(); cat=d.get('categorie'); titre=d.get('titre'); texte=d.get('contenu'); statut=d.get('statut'); donnees=d.get('donnees'); id=d.get('id')
    if cat not in ('cours','exercice') or statut not in ('publie','brouillon') or not isinstance(titre,str) or not 1<=len(titre.strip())<=200 or not isinstance(texte,str) or not 1<=len(texte)<=16000:return jsonify(message='Contenu invalide.'),400
    if cat=='exercice':
        try:_valider(donnees)
        except (KeyError,TypeError,ValueError,OverflowError):return jsonify(message='JSON mathématique invalide.'),400
    else:donnees=None
    args=(cat,titre.strip(),texte,json.dumps(donnees) if donnees else None,statut)
    if type(id)==int:ecrire('UPDATE contenus SET categorie=%s,titre=%s,contenu=%s,donnees=%s,statut=%s WHERE id=%s',args+(id,))
    else:ecrire('INSERT INTO contenus(categorie,titre,contenu,donnees,statut) VALUES(%s,%s,%s,%s,%s)',args)
    journal('Gestion contenus',g.utilisateur['id']);return jsonify(message='Contenu enregistré.')
@espace_bp.delete('/api/admin/contenus/<int:id>')
@requis(True)
def delete_content(id):ecrire('DELETE FROM contenus WHERE id=%s',(id,));journal('Suppression contenu',g.utilisateur['id']);return jsonify(message='Contenu supprimé.')
@espace_bp.get('/api/admin/journaux')
@requis(True)
def logs():return jsonify(lire('SELECT j.date_creation,j.action,j.adresse_ip,u.email FROM journaux j LEFT JOIN utilisateurs u ON u.id=j.utilisateur_id ORDER BY j.id DESC LIMIT 300'))
@espace_bp.get('/api/admin/parametres')
@requis(True)
def settings():return jsonify(configuration())
@espace_bp.patch('/api/admin/parametres')
@requis(True)
def settings_update():
    d=body(); a=d.get('max_iterations'); b=d.get('max_dimension'); flags=[d.get(k) for k in ('maintenance','journalisation','double_auth')]
    if type(a)!=int or not 1<=a<=1000 or type(b)!=int or not 1<=b<=50 or not all(type(x)==bool for x in flags):return jsonify(message='Valeurs invalides.'),400
    import os
    if flags[2] and not (os.getenv('BREVO_API_KEY') and os.getenv('BREVO_SENDER_EMAIL')):return jsonify(message='Configurez Brevo avant d’activer le code à la connexion.'),400
    ecrire('UPDATE plateforme SET max_iterations=%s,max_dimension=%s,maintenance=%s,journalisation=%s,double_auth=%s WHERE id=1',(a,b,*flags));journal('Modification paramètres',g.utilisateur['id']);return jsonify(message='Paramètres enregistrés.')

@espace_bp.patch('/api/historique/<int:id>/favori')
@requis()
def favori(id):
    uid=g.utilisateur['id']; val=body().get('favori')
    if type(val)!=bool:return jsonify(message='Valeur invalide.'),400
    if not lire('SELECT r.id FROM resolutions r JOIN problemes p ON p.id=r.probleme_id WHERE r.id=%s AND p.utilisateur_id=%s',(id,uid),True):return jsonify(message='Introuvable.'),404
    if val:ecrire('INSERT IGNORE INTO favoris(utilisateur_id,resolution_id) VALUES (%s,%s)',(uid,id))
    else:ecrire('DELETE FROM favoris WHERE utilisateur_id=%s AND resolution_id=%s',(uid,id))
    return jsonify(message='Favori mis à jour.')


@espace_bp.get('/api/admin/v31/dashboard')
@requis(True)
def dashboard_v31():
    from database.connexion import read_scope
    from controllers.admin_v27 import catalogue, moderation
    from controllers.compte_v21 import support_admin
    with read_scope():
        result = {name: view().get_json() for name, view in (
            ('stats', stats), ('users', users), ('contents', admin_contents),
            ('logs', logs), ('settings', settings), ('tickets', support_admin),
            ('resources', catalogue), ('moderation', moderation))}
    return jsonify(result)
