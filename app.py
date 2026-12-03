import os
import time
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask, jsonify, request, render_template, g
from werkzeug.middleware.proxy_fix import ProxyFix
import pymysql
from controllers.simplex_controller import bp
from controllers.auth_controller import auth_bp
from controllers.pages import pages_bp
from controllers.espace import espace_bp
from controllers.admin_v27 import bp27
from controllers.compte_v21 import compte_bp
from models.securite import reset_limits
from models.sessions_privees import SessionsPrivees, verifier_chemin, contexte_admin
from controllers.auth_controller import csrf, connexion, verifier, renvoyer, session_active, deconnexion
from controllers.pages import administration_privee

load_dotenv(Path(__file__).resolve().parent / '.env')

def create_app(config=None):
    app = Flask(__name__)
    app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY',''),
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.environ.get('SESSION_COOKIE_SECURE')=='1',
        PERMANENT_SESSION_LIFETIME=timedelta(hours=2), SESSION_REFRESH_EACH_REQUEST=False,
        MAX_CONTENT_LENGTH=64*1024, RATE_LIMIT_SQL=os.getenv('RATE_LIMIT_SQL')=='1', ADMIN_ENTRY_PATH=os.getenv('ADMIN_ENTRY_PATH','/administration-privee'))
    if config: app.config.update(config)
    if len(app.config['SECRET_KEY']) < 32: raise RuntimeError('SECRET_KEY absente ou trop courte dans .env.')
    app.config['ADMIN_ENTRY_PATH']=verifier_chemin(app.config['ADMIN_ENTRY_PATH'])
    app.config['SIMPLEX_PRODUCTION']=os.getenv('SIMPLEX_PRODUCTION')=='1'
    app.config['V32_HOME_CACHE']=os.getenv('V32_HOME_CACHE')=='1'
    if app.config['SIMPLEX_PRODUCTION']:
        if not app.config['SESSION_COOKIE_SECURE'] or not app.config['RATE_LIMIT_SQL']:
            raise RuntimeError('Production : cookies HTTPS et limites SQL requis.')
        if not all(os.getenv(k) for k in ('DB_HOST','DB_PORT','DB_USER','DB_PASSWORD','DB_NAME','BREVO_API_KEY','BREVO_SENDER_EMAIL','CONTACT_RECEIVER_EMAIL')):
            raise RuntimeError('Production : variables MySQL et Brevo requises.')
        if app.config['ADMIN_ENTRY_PATH']=='/administration-privee':raise RuntimeError('Configurer le chemin admin de production.')
        host=os.getenv('PUBLIC_HOST','')
        if not host or '/' in host:raise RuntimeError('PUBLIC_HOST doit être le nom de domaine.')
        app.config['TRUSTED_HOSTS']=[host]
        # Only behind the single trusted reverse proxy; no direct app port published.
        app.wsgi_app=ProxyFix(app.wsgi_app,x_for=1,x_proto=1)
    app.session_interface=SessionsPrivees()
    @app.before_request
    def _charge_start():
        g._charge_started=time.perf_counter()
    @app.after_request
    def _charge_end(response):
        started=getattr(g,'_charge_started',None)
        if started is not None and os.getenv('SIMPLEX_TIMING')=='1':
            response.headers.add('Server-Timing',f'app;dur={(time.perf_counter()-started)*1000:.3f}')
        return response
    app.register_blueprint(auth_bp)
    app.register_blueprint(bp)
    app.register_blueprint(pages_bp)
    app.register_blueprint(espace_bp)
    app.register_blueprint(bp27)
    app.register_blueprint(compte_bp)
    app.add_url_rule(app.config['ADMIN_ENTRY_PATH'], 'administration_privee', administration_privee)
    for name, view, method in [('csrf',csrf,'GET'),('connexion',connexion,'POST'),('verifier',verifier,'POST'),('renvoyer',renvoyer,'POST'),('session',session_active,'GET'),('deconnexion',deconnexion,'POST')]:
        app.add_url_rule('/api/admin/auth/'+name, 'admin_auth_'+name, view, methods=[method])
    @app.get('/healthz')
    def healthz():
        from database.connexion import get_connection
        c=get_connection()
        try:
            with c.cursor() as cur:
                cur.execute("SELECT nom FROM migrations_app WHERE nom='v21'")
                ready=bool(cur.fetchone())
        finally:c.close()
        return jsonify(status='ok' if ready else 'migration_required'),200 if ready else 503
    @app.context_processor
    def contexte(): return {'utilisateur':getattr(g,'utilisateur',None)}
    @app.after_request
    def headers(r):
        r.headers['X-Content-Type-Options']='nosniff'
        if os.getenv('SIMPLEX_PRODUCTION')=='1' and request.is_secure:r.headers['Strict-Transport-Security']='max-age=31536000'
        r.headers['Permissions-Policy']='camera=(), microphone=(), geolocation=()'
        r.headers['X-Frame-Options']='DENY'
        r.headers['Referrer-Policy']='no-referrer'
        r.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' data: blob:; style-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        if request.path.startswith('/api/') or contexte_admin() or getattr(g,'utilisateur',None): r.headers['Cache-Control']='no-store'
        return r
    @app.errorhandler(pymysql.MySQLError)
    def db_error(e):
        app.logger.warning('Base de données indisponible (%s)',type(e).__name__)
        return jsonify(message='Base de données indisponible.' if app.config['SIMPLEX_PRODUCTION'] else 'Base de données indisponible. Vérifiez XAMPP et la migration.'),503
    @app.errorhandler(413)
    def too_large(e): return jsonify(message='Requête trop volumineuse.'),413
    return app

if __name__=='__main__': create_app().run(host='127.0.0.1',port=5000,debug=False)
