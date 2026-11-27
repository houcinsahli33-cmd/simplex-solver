"""Separate public/admin signed sessions, selected by server-side request path."""
import re
from flask import request, has_request_context, current_app
from flask.sessions import SecureCookieSessionInterface


def verifier_chemin(path):
    if not isinstance(path, str) or not re.fullmatch(r'/administration-[a-zA-Z0-9_-]{3,80}', path):
        raise RuntimeError('ADMIN_ENTRY_PATH doit suivre /administration-<identifiant> (3 a 80 caracteres).')
    return path


def contexte_admin():
    return has_request_context() and (request.path == current_app.config['ADMIN_ENTRY_PATH'] or request.path.startswith('/api/admin/'))


def role_attendu():
    return 'administrateur' if contexte_admin() else 'utilisateur'


class SessionsPrivees(SecureCookieSessionInterface):
    def get_cookie_name(self, app):
        return 'simplex_admin_v20' if contexte_admin() else super().get_cookie_name(app)

    def get_signing_serializer(self, app):
        serializer = super().get_signing_serializer(app)
        if serializer is not None and contexte_admin():
            serializer.salt = b'simplex-admin-session-v20'
        return serializer
