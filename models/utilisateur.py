
from database.connexion import get_connection
from werkzeug.security import check_password_hash


# Rechercher un utilisateur par son email
def rechercher_par_email(email):

    connexion = get_connection()

    try:
        with connexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT id, nom, prenom, email,
                       mot_de_passe, role, statut
                FROM utilisateurs
                WHERE email = %s
                """,
                (email.strip().lower(),)
            )

            return cursor.fetchone()

    finally:
        connexion.close()


# Rechercher un utilisateur par son identifiant
def rechercher_par_id(utilisateur_id):

    connexion = get_connection()

    try:
        with connexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT id, nom, prenom, email,
                       role, statut
                FROM utilisateurs
                WHERE id = %s
                """,
                (utilisateur_id,)
            )

            return cursor.fetchone()

    finally:
        connexion.close()


# Verifier les identifiants de connexion
def authentifier(email, mot_de_passe):

    utilisateur = rechercher_par_email(email)

    if utilisateur is None:
        return None

    if not check_password_hash(
        utilisateur["mot_de_passe"],
        mot_de_passe
    ):
        return None

    if utilisateur["statut"] != "actif":
        return None

    # Ne jamais retourner le mot de passe
    utilisateur.pop("mot_de_passe")

    return utilisateur


# Enregistrer la derniere connexion
def actualiser_connexion(utilisateur_id):

    connexion = get_connection()

    try:
        with connexion.cursor() as cursor:

            cursor.execute(
                """
                UPDATE utilisateurs
                SET derniere_connexion = NOW()
                WHERE id = %s
                """,
                (utilisateur_id,)
            )

        connexion.commit()

    except Exception:
        connexion.rollback()
        raise

    finally:
        connexion.close()


def rechercher_session(utilisateur_id):
    connexion=get_connection()
    try:
        with connexion.cursor() as cursor:
            cursor.execute("SELECT id,nom,prenom,email,role,statut,mot_de_passe,date_creation FROM utilisateurs WHERE id=%s",(utilisateur_id,))
            return cursor.fetchone()
    finally: connexion.close()
