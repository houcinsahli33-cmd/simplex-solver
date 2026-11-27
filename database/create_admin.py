
import pymysql

from getpass import getpass
from werkzeug.security import generate_password_hash
from database.connexion import get_connection


def creer_admin():

    print("=== CREATION ADMINISTRATEUR ===")

    # Saisie des informations
    nom = input("Nom : ").strip()
    prenom = input("Prenom : ").strip()
    email = input("Email : ").strip().lower()

    mot_de_passe = getpass("Mot de passe : ")
    confirmation = getpass("Confirmer le mot de passe : ")

    # Verification des informations
    if not nom or not prenom or "@" not in email:
        print("Informations invalides.")
        return

    if len(mot_de_passe) < 12:
        print("Minimum 12 caracteres pour le mot de passe.")
        return

    if mot_de_passe != confirmation:
        print("Les mots de passe sont differents.")
        return

    # Hachage du mot de passe
    mot_de_passe_hash = generate_password_hash(mot_de_passe)

    connexion = get_connection()

    try:

        with connexion.cursor() as cursor:

            # Verifier si le compte existe
            cursor.execute(
                "SELECT id FROM utilisateurs WHERE email = %s",
                (email,)
            )

            if cursor.fetchone():
                print("Ce compte existe deja.")
                return

            # Creer le compte administrateur
            cursor.execute(
                """
                INSERT INTO utilisateurs
                (nom, prenom, email, mot_de_passe, role, statut)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    nom,
                    prenom,
                    email,
                    mot_de_passe_hash,
                    "administrateur",
                    "actif"
                )
            )

            admin_id = cursor.lastrowid

            # Creer les parametres du compte
            cursor.execute(
                """
                INSERT INTO parametres (utilisateur_id)
                VALUES (%s)
                """,
                (admin_id,)
            )

        connexion.commit()

        print("\nAdministrateur cree avec succes !")

    except pymysql.MySQLError:
        connexion.rollback()
        print("Erreur lors de la creation du compte.")

    finally:
        connexion.close()


if __name__ == "__main__":
    creer_admin()
