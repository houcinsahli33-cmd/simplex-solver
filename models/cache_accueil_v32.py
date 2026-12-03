"""Bounded per-app cache for the audited anonymous home HTML only."""
import hashlib
from threading import Lock
from flask import current_app, g, request, session, render_template

_EXPECTED = {'public_v4.html': '28413ce536b3da7346f7897409d57306cc3d658c2e50008977759c5d5168a09e', 'legal_v16.html': '8f9a02c5b748ff83fe9e663e1bcf85daff3f9010e30508db2f2431e1cc27e9d9'}
_LOCK = Lock()

def _digest(source):
    return hashlib.sha256(source.replace('\r\n', '\n').rstrip('\n').encode()).hexdigest()

def render_home_cached(template, **context):
    app = current_app._get_current_object()
    if (template != 'public_v4.html' or context.get('page') != 'accueil'
            or request.method != 'GET' or request.path != '/'
            or request.query_string or request.headers.get('Cookie')
            or request.headers.get('Authorization') or session
            or getattr(g, 'utilisateur', None) is not None
            or app.testing or app.debug or app.config.get('TEMPLATES_AUTO_RELOAD')
            or not app.config.get('V32_HOME_CACHE', False)):
        return render_template(template, **context)
    # Cache strings, never Flask responses, cookies or request headers.
    key = 'v32_audited_home_html'
    cached = app.extensions.get(key)
    if cached is not None:
        return cached
    with _LOCK:
        cached = app.extensions.get(key)
        if cached is not None:
            return cached
        for name, expected in _EXPECTED.items():
            source, _, _ = app.jinja_env.loader.get_source(app.jinja_env, name)
            if _digest(source) != expected:
                return render_template(template, **context)
        html = render_template(template, **context)
        if not session and not session.modified:
            app.extensions[key] = html
        return html
