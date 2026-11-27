"""Codes e-mail, stockage HMAC, consommation atomique et expiration côté SQL."""
import os, json, secrets, hmac, hashlib, re
from urllib.request import Request, urlopen
from flask import current_app
from database.connexion import get_connection

class CodeErreur(ValueError): pass
class MailErreur(RuntimeError): pass

def email_valide(email):
    if not isinstance(email,str): raise ValueError('E-mail invalide.')
    email=email.strip().lower()
    if len(email)>255 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email): raise ValueError('E-mail invalide.')
    return email

def mot_valide(p, confirmation):
    if not isinstance(p,str) or not 12<=len(p)<=128 or p!=confirmation: raise ValueError('Mot de passe : 12 à 128 caractères, confirmation identique.')
    return p

def digest(email,usage,code):
    return hmac.new(current_app.config['SECRET_KEY'].encode(),f'{email}\0{usage}\0{code}'.encode(),hashlib.sha256).hexdigest()

def envoyer(email,code,usage):
    # Aucun affichage de code dans les logs ; injecter un transport uniquement en tests.
    transport=current_app.config.get('MAIL_TRANSPORT')
    if transport: return transport(email,code,usage)
    key=os.getenv('BREVO_API_KEY'); sender=os.getenv('BREVO_SENDER_EMAIL')
    if not key or not sender: raise MailErreur('Envoi e-mail non configuré. Les calculs publics restent disponibles.')
    sujet={'inscription':'Vérification de votre adresse','reset':'Réinitialisation du mot de passe','connexion':'Code de connexion','email_change':'Confirmation de votre nouvelle adresse'}[usage]
    data={'sender':{'name':'Simplex Solver','email':sender},'to':[{'email':email}], 'subject':sujet,
          'textContent':f'Bonjour,\n\nVotre code Simplex Solver : {code}\nIl expire dans 3 minutes. Ne le communiquez à personne. Si vous n’êtes pas à l’origine de cette demande, ignorez cet e-mail.'}
    try:
        with urlopen(Request('https://api.brevo.com/v3/smtp/email',data=json.dumps(data).encode(),headers={'api-key':key,'Content-Type':'application/json','Accept':'application/json'},method='POST'),timeout=12) as r:
            if not 200<=r.status<300: raise MailErreur('Envoi indisponible.')
    except Exception as e: raise MailErreur('Impossible d’envoyer le code. Réessayez plus tard.') from e

def creer_code(email,usage,donnees=None,renvoi=False,nonce=None):
    new_nonce=secrets.token_hex(16)
    code=f'{secrets.randbelow(1000000):06d}'; ch=digest(email,usage,code)
    c=get_connection()
    try:
        with c.cursor() as cur:
            cur.execute('SELECT donnees, TIMESTAMPDIFF(SECOND,cree,NOW()) AS age FROM codes_verification WHERE email=%s AND usage_code=%s FOR UPDATE',(email,usage))
            row=cur.fetchone()
            if row and row['age']<60: raise CodeErreur('Patientez 60 secondes avant un nouvel envoi.')
            if renvoi:
                if not row: raise CodeErreur('Recommencez la demande.')
                donnees=json.loads(row['donnees']) if row['donnees'] else {}
                if not nonce or donnees.get('_nonce')!=nonce or donnees.get('_reset_verified'): raise CodeErreur('Recommencez la demande.')
            donnees={**(donnees or {}),'_nonce':new_nonce}
            cur.execute('''INSERT INTO codes_verification(email,usage_code,code_hash,donnees,expiration)
                VALUES (%s,%s,%s,%s,DATE_ADD(NOW(),INTERVAL 3 MINUTE))
                ON DUPLICATE KEY UPDATE code_hash=VALUES(code_hash),donnees=VALUES(donnees),expiration=VALUES(expiration),tentatives=0,cree=NOW()''',(email,usage,ch,json.dumps(donnees) if donnees else None))
        c.commit()
    except Exception: c.rollback(); raise
    finally: c.close()
    try: envoyer(email,code,usage)
    except MailErreur:
        c=get_connection()
        try:
            with c.cursor() as cur: cur.execute('DELETE FROM codes_verification WHERE email=%s AND usage_code=%s AND code_hash=%s',(email,usage,ch))
            c.commit()
        finally:c.close()
        raise
    return new_nonce

def consommer(email,usage,code,action,nonce=None,conserver=False):
    if not isinstance(code,str) or not re.fullmatch(r'[0-9]{6}',code): raise CodeErreur('Code invalide.')
    c=get_connection()
    try:
        with c.cursor() as cur:
            cur.execute('SELECT *, expiration>NOW() AS valide FROM codes_verification WHERE email=%s AND usage_code=%s FOR UPDATE',(email,usage))
            r=cur.fetchone()
            if not r or not r['valide'] or r['tentatives']>=3: raise CodeErreur('Code expiré, invalide ou épuisé. Demandez un nouveau code.')
            data=json.loads(r['donnees']) if r['donnees'] else {}
            if not nonce or data.get('_nonce')!=nonce or data.get('_reset_verified'): raise CodeErreur('Code invalide pour cette session.')
            if not hmac.compare_digest(r['code_hash'],digest(email,usage,code)):
                cur.execute('UPDATE codes_verification SET tentatives=tentatives+1 WHERE id=%s',(r['id'],)); c.commit()
                raise CodeErreur('Code incorrect.')
            result=action(cur,data)
            if not conserver: cur.execute('DELETE FROM codes_verification WHERE id=%s',(r['id'],))
        c.commit(); return result
    except Exception: c.rollback(); raise
    finally:c.close()


def verifier_reset(email,code,nonce):
    """Échange atomique du code contre une autorisation à usage unique de 3 minutes."""
    grant=secrets.token_hex(32)
    def action(cur,d):
        cur.execute("SELECT id FROM utilisateurs WHERE id=%s AND statut='actif' AND email=%s FOR UPDATE",(d['id'],email))
        if not cur.fetchone(): raise CodeErreur('Compte indisponible.')
        payload={'id':d['id'],'_nonce':grant,'_reset_verified':True}
        cur.execute("UPDATE codes_verification SET code_hash=%s, donnees=%s, expiration=DATE_ADD(NOW(),INTERVAL 3 MINUTE), tentatives=3 WHERE email=%s AND usage_code='reset'",(digest(email,'reset',grant),json.dumps(payload),email))
        return grant
    return consommer(email,'reset',code,action,nonce,conserver=True)


def consommer_reset(email,grant,action):
    """Vérifie et consomme l'autorisation dans la même transaction que le changement."""
    c=get_connection()
    try:
        with c.cursor() as cur:
            cur.execute("SELECT *, expiration>NOW() AS valide FROM codes_verification WHERE email=%s AND usage_code='reset' FOR UPDATE",(email,))
            r=cur.fetchone()
            d=json.loads(r['donnees']) if r and r['donnees'] else {}
            if not r or not r['valide'] or not d.get('_reset_verified') or not grant or not hmac.compare_digest(str(d.get('_nonce','')),grant) or not hmac.compare_digest(r['code_hash'],digest(email,'reset',grant)):
                raise CodeErreur('Autorisation expirée ou invalide. Recommencez la demande.')
            result=action(cur,d)
            cur.execute('DELETE FROM codes_verification WHERE id=%s',(r['id'],))
        c.commit(); return result
    except Exception: c.rollback(); raise
    finally:c.close()
