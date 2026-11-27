SIMPLEX SOLVER V21 — CANDIDAT À LA RECETTE ET À L'HÉBERGEMENT

Installation locale (V20.2 deja installee, arreter Flask) :
1. Faire une sauvegarde SQL complete via phpMyAdmin ou mysqldump avant toute migration.
2. Activer le venv Python habituel. Executer INSTALLER-V21.ps1 -Projet "chemin".
3. Importer database/migration_v21.sql dans simplex_solver avec le compte SQL administrateur (pas simplex_app). Migration additive, ALTER ENUM et quatre nouvelles tables. Reexecutable. Aucun DROP ni TRUNCATE. Le compte applicatif n'a besoin que de SELECT INSERT UPDATE DELETE.
4. Relancer python app.py, puis TEST-REEL-V21.ps1. Garder le .env existant, completer Brevo. Si voulu, RATE_LIMIT_SQL=1 apres la migration, sinon limite locale en memoire. Ne pas activer cookies HTTPS en HTTP local.
5. Tester avec un compte jetable : inscription et mail reel, expiration 3 minutes, trois erreurs, renvoi 60 secondes, connexion, historique et PDF, changement nom, photo, progression dans un second navigateur, demande assistance et reponse admin, nouvelle adresse avec code, ancien email et anciens cookies refuses, mot de passe oublie, suppression compte jetable. Tester utilisateur bloque, refus API admin, deux sessions separees. Ne jamais supprimer un compte utile pour le test.

Hébergement : exemple portable VPS Linux, Docker Compose, domaine DNS pointant sur le VPS. Aucun hébergeur n'est imposé, aucun déploiement effectué. Ne pas publier le dossier de travail Windows ni les données réelles avant validation.
- Utiliser le ZIP source complet V21 (ou le projet V21 installé). Copier .env.production.example vers .env.production sur le VPS, remplir toutes les variables avec des secrets NOUVEAUX, indépendants du local. SECRET_KEY: python3 -c 'import secrets; print(secrets.token_hex(32))'. Choisir un chemin admin différent du défaut. chmod 600 .env.production. Ne jamais commiter ce fichier.
- Configurer le domaine dans PUBLIC_HOST (sans https://), autoriser 80/443 pour Caddy, SSH restreint. Ne pas ouvrir 3306 ni 8000. Configurer expéditeur Brevo vérifié et destinataire contact.
- docker compose --env-file .env.production up -d --build
- docker compose --env-file .env.production ps
- curl -fsS https://VOTRE-DOMAINE/healthz
- docker compose --env-file .env.production exec app python -m database.create_admin
- Le compte admin doit être créé avec une adresse accessible ; le code e-mail est obligatoire pour la connexion admin en production, même si le réglage global est désactivé.
- Les scripts init SQL s'exécutent seulement sur un volume DB neuf. Pour une base déjà existante : sauvegarder, appliquer les migrations nécessaires avec root, vérifier les privilèges. Ne jamais faire docker compose down -v sur une base utile.
- Backup de production (terminal Linux, hors dépôt) :
  umask 077
  docker compose --env-file .env.production exec -T db sh -c 'mariadb-dump --single-transaction -uroot -p"$MARIADB_ROOT_PASSWORD" simplex_solver' > backup-simplex.sql
  Vérifier le code retour, la taille, chiffrer la sauvegarde et tester une restauration sur une base séparée. Ne pas importer de données personnelles locales sans raison. Prévoir rotation et rétention des sauvegardes et journaux.
- Pour une mise à jour, sauvegarder, tester sur une instance de recette, puis appliquer les migrations et reconstruire l'image. Le TLS n'est validé qu'après DNS et démarrage réel.

Limites : les supports académiques PDF intégrés restent des fichiers versionnés, non modifiables depuis admin ; contenus complémentaires modifiables. Les demandes d'assistance authentifiées sont stockées et traitées dans l'espace privé. Le formulaire de contact public reste envoyé par Brevo ; ce n'est pas une boîte mail générale. L'indicateur de progression reflète la consultation/ résolution d'un exercice, pas une évaluation indépendante. Les anciennes progressions de session ne sont pas migrées automatiquement. Les journaux d'activité peuvent subsister anonymisés après suppression ; les sauvegardes ont leur propre durée de conservation. Vérifier les mentions légales (identité responsable, contact, rétention et règles applicables) avant publication.

Contrôle : 127 tests Python, base et transport e-mail simulés ; vérification syntaxe Node des deux JS modifiés. Docker, npm, PowerShell, MariaDB réelle, rendu navigateur des nouveaux formulaires et Brevo non testés dans cet environnement. Ce n'est pas une certification sécurité. Le moteur V18, les PDF et les pages publiques (hors texte de confidentialité et synchronisation d'exercices) sont conservés. Le code d'intégration n'est pas une preuve de bon fonctionnement en production. Recette réelle obligatoire.
