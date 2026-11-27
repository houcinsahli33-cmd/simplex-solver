"""Contact transactionnel : destinataire fixe, aucun secret transmis au navigateur."""
import json
import os
from urllib.request import Request, urlopen
from flask import current_app
from models.codes import email_valide, MailErreur


def valider_contact(d):
    if not isinstance(d, dict):
        raise ValueError('Données invalides.')
    result = {'email': email_valide(d.get('email'))}
    for key, minimum, maximum in (('nom', 1, 100), ('sujet', 1, 150), ('message', 10, 3000)):
        v = d.get(key)
        if not isinstance(v, str) or not minimum <= len(v.strip()) <= maximum:
            raise ValueError('Vérifiez le nom, le sujet et le message (10 à 3000 caractères).')
        v = v.strip()
        if key != 'message' and any(ord(c) < 32 or ord(c) == 127 for c in v):
            raise ValueError('Caractères non autorisés dans le nom ou le sujet.')
        result[key] = v
    return result


def envoyer_contact(d):
    transport = current_app.config.get('CONTACT_TRANSPORT')
    if transport:
        return transport(d)
    key, sender, recipient = (os.getenv(k) for k in ('BREVO_API_KEY', 'BREVO_SENDER_EMAIL', 'CONTACT_RECEIVER_EMAIL'))
    if not all((key, sender, recipient)):
        raise MailErreur('Le service de contact n’est pas encore configuré.')
    try:
        sender, recipient = email_valide(sender), email_valide(recipient)
        payload = {'sender': {'name': 'Simplex Solver', 'email': sender},
                   'to': [{'email': recipient}], 'replyTo': {'email': d['email']},
                   'subject': 'Simplex Solver — Nouveau message de contact',
                   'textContent': f"Nom : {d['nom']}\nE-mail : {d['email']}\nSujet : {d['sujet']}\n\n{d['message']}"}
        req = Request('https://api.brevo.com/v3/smtp/email', data=json.dumps(payload).encode(),
                      headers={'api-key': key, 'Content-Type': 'application/json', 'Accept': 'application/json'}, method='POST')
        with urlopen(req, timeout=12) as response:
            if not 200 <= response.status < 300:
                raise RuntimeError('Envoi refusé')
    except Exception as e:
        raise MailErreur('Impossible d’envoyer le message. Réessayez plus tard.') from e
