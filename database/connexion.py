
import os
import pymysql

from pathlib import Path
from dotenv import load_dotenv

# Charger le fichier .env
racine = Path(__file__).resolve().parent.parent
load_dotenv(racine / ".env")


# Connexion a la base de donnees
def get_connection():

    return pymysql.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=5, read_timeout=15, write_timeout=15
    )


# Tester la connexion
if __name__ == "__main__":

    try:
        connexion = get_connection()

        try:
            print("Connexion MySQL reussie !")

            with connexion.cursor() as cursor:

                cursor.execute("SHOW TABLES")
                tables = cursor.fetchall()

                print("Nombre de tables :", len(tables))

                for table in tables:
                    print("-", list(table.values())[0])

        finally:
            connexion.close()

    except (pymysql.MySQLError, KeyError, ValueError) as erreur:
        print("Erreur de connexion :", erreur)
        raise SystemExit(1)
