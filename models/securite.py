"""Limites locales en mémoire ; à remplacer par un stockage partagé en production."""
import time, threading, hashlib
from collections import OrderedDict, deque
from flask import request, g, jsonify, current_app
from functools import wraps
from database.connexion import get_connection
import pymysql

_lock=threading.Lock(); _buckets=OrderedDict()
def reset_limits():
    with _lock: _buckets.clear()
def limite(action, maximum, duree, cle=None):
    if current_app.config.get('RATE_LIMIT_SQL'):
        # Fixed window, atomically shared across all workers; fail closed on DB error.
        key=hashlib.sha256((action+'\0'+(cle or request.remote_addr or 'local')).encode()).hexdigest()
        now=int(time.time()); c=get_connection()
        try:
            with c.cursor() as cur:
                cur.execute('INSERT IGNORE INTO limites_requetes(cle,debut,compteur) VALUES(%s,%s,0)',(key,now))
                cur.execute('SELECT debut,compteur FROM limites_requetes WHERE cle=%s FOR UPDATE',(key,))
                r=cur.fetchone(); debut,n=(now,0) if now-r['debut']>=duree else (r['debut'],r['compteur'])
                if n>=maximum: c.commit();return False
                cur.execute('UPDATE limites_requetes SET debut=%s,compteur=%s WHERE cle=%s',(debut,n+1,key))
                # Expired windows older than a day are safe to discard; bounded cleanup.
                if now%97==0:cur.execute('DELETE FROM limites_requetes WHERE debut < %s LIMIT 500',(now-86400,))
            c.commit();return True
        except Exception:c.rollback();raise
        finally:c.close()
    k=(action, cle or request.remote_addr or 'local'); now=time.monotonic()
    with _lock:
        q=_buckets.setdefault(k,deque()); _buckets.move_to_end(k)
        while q and q[0]<=now-duree: q.popleft()
        if len(q)>=maximum: return False
        q.append(now)
        while len(_buckets)>10000: _buckets.popitem(last=False)
        return True

def requis(admin=False):
    def dec(fn):
        @wraps(fn)
        def wrapper(*args,**kwargs):
            u=getattr(g,'utilisateur',None)
            if not u: return jsonify(message='Connexion obligatoire.'),401
            if admin and u['role']!='administrateur': return jsonify(message='Accès refusé.'),403
            return fn(*args,**kwargs)
        return wrapper
    return dec

def journal(action, uid=None):
    try:
        c=get_connection()
        try:
            with c.cursor() as cur:
                cur.execute('SELECT journalisation FROM plateforme WHERE id=1')
                row=cur.fetchone()
                if row and row['journalisation']:
                    cur.execute('INSERT INTO journaux (utilisateur_id,action,adresse_ip) VALUES (%s,%s,%s)',(uid,action,request.remote_addr))
            c.commit()
        finally:c.close()
    except pymysql.MySQLError: pass

def configuration():
    default={'max_iterations':1000,'max_dimension':20,'maintenance':0,'journalisation':1,'double_auth':0}
    try:
        c=get_connection()
        try:
            with c.cursor() as cur:
                cur.execute('SELECT max_iterations,max_dimension,maintenance,journalisation,double_auth FROM plateforme WHERE id=1')
                return cur.fetchone() or default
        finally:c.close()
    except (pymysql.MySQLError,KeyError,ValueError):
        if current_app.config.get("SIMPLEX_PRODUCTION"): raise
        return default
