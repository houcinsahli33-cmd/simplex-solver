import unittest
from unittest.mock import patch, MagicMock
from flask import g, jsonify
from app import create_app
from database.connexion import get_connection, read_scope


class PerformanceV31(unittest.TestCase):
    def test_read_scope_reuses_and_closes(self):
        connection = MagicMock()
        with patch('database.connexion._connect', return_value=connection) as connect:
            with read_scope():
                a = get_connection()
                b = get_connection()
                a.close()
                b.close()
                connection.close.assert_not_called()
                self.assertIs(a.cursor(), b.cursor())
            connect.assert_called_once()
            connection.autocommit.assert_called_once_with(True)
            connection.close.assert_called_once()

    def test_scope_closes_on_failure(self):
        connection = MagicMock()
        with patch('database.connexion._connect', return_value=connection):
            with self.assertRaises(ValueError):
                with read_scope():
                    get_connection()
                    raise ValueError('test')
            connection.close.assert_called_once()
            self.assertIs(get_connection(), connection)

    def test_dashboard_access_and_payload(self):
        app = create_app({'SECRET_KEY': 'x'*64, 'TESTING': True,
                          'ADMIN_ENTRY_PATH': '/administration-test-v31'})
        role = [None]
        @app.before_request
        def identity():
            g.utilisateur = {'id': 1, 'role': role[0]} if role[0] else None
        client = app.test_client()
        url = '/api/admin/v31/dashboard'
        self.assertEqual(client.get(url).status_code, 401)
        role[0] = 'utilisateur'
        self.assertEqual(client.get(url).status_code, 403)
        role[0] = 'administrateur'
        from contextlib import ExitStack
        views = {
            'controllers.espace.stats': {'utilisateurs': 2},
            'controllers.espace.users': [],
            'controllers.espace.admin_contents': [],
            'controllers.espace.logs': [],
            'controllers.espace.settings': {},
            'controllers.compte_v21.support_admin': [],
            'controllers.admin_v27.catalogue': [],
            'controllers.admin_v27.moderation': [],
        }
        with ExitStack() as stack:
            for name, value in views.items():
                stack.enter_context(patch(name, side_effect=lambda value=value: jsonify(value)))
            response = client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['stats']['utilisateurs'], 2)
        self.assertEqual(set(response.json), {'stats', 'users', 'contents', 'logs', 'settings', 'tickets', 'resources', 'moderation'})
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
