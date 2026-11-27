# Simplex Solver V4 — Six interfaces publiques officielles

La V4 remplace uniquement le parcours public : accueil sans barre latérale, configuration, modélisation, forme standard, résolution et résultats avec graphique. Le solveur reste accessible sans compte. Les écrans privés (compte, administration) et les écrans d’authentification restent ceux de V3. Les pages cours, exercices, à propos et graphique détaillé partagent le nouveau header/footer public sans refaire leur contenu.

## Mise à jour de V3

Préférer le correctif V4 accompagné de son script `INSTALLER-V4.ps1` : sauvegarde automatique des fichiers remplacés, aucune modification de `.env` ni du schéma SQL. Le ZIP complet est une alternative si V3 n’a pas été installé. Pour l’installation complète, utiliser les instructions ci-dessous et conserver l’ancien projet.

## Vérification V4

`python -m unittest discover -s tests -v` : 43 tests réussis, dont 6 tests V4. Les deux scripts JavaScript passent `node --check`. Le moteur `models/simplex.py` et les templates privés sont identiques à V3. Les six références PNG sont dans `docs/maquettes-v4`. Les illustrations et pictogrammes principaux sont extraits des références ; le texte et les éléments de saisie sont de vrais composants HTML/CSS/JS.

Les rendus Chromium sont réalisés par un banc de test hors réseau qui transmet les requêtes JavaScript au client Flask, sans serveur HTTP externe. Le parcours MAX de l’exemple des maquettes a été testé avec ce banc (Z=3800). La comparaison visuelle n’est pas une certification d’identité pixel à pixel. Les résultats numériques sont ceux du moteur ; la date du pied de page est 2026. L’export PDF utilise le dialogue d’impression du navigateur (« Enregistrer au format PDF »). L’enregistrement des exercices demande un compte. Voir `docs/CONTROLE_V4.md`.

---

# Simplex Solver — version de démonstration universitaire 1.0

Application Flask / NumPy / Matplotlib / MySQL-MariaDB avec architecture MVC. Les calculs sont publics, le compte est facultatif et l'inscription se fait par code e-mail. Le moteur `models/simplex.py` est conservé **octet pour octet** depuis l'archive fournie. Le catalogue de référence est dans `docs/`.

## Installation sur le PC actuel (Windows, XAMPP)

1. Conserver le dossier d'origine `Méthode simplexe` et son `.venv`. Décompresser le ZIP dans un **nouveau** dossier `SimplexSolver_Pro`, idéalement à côté du dossier d'origine (ne pas écraser l'ancien projet).
2. Démarrer MySQL dans XAMPP. Dans phpMyAdmin, sélectionner `simplex_solver`, exporter une sauvegarde, puis importer `database/migration_pro.sql` via l'onglet Importer (compte administrateur SQL). Le script ajoute 6 tables sans supprimer les 8 tables existantes et initialise 6 cours et 3 exercices une seule fois. Conserver le compte administrateur d'application existant. Le compte `simplex_app` a déjà les droits sur `simplex_solver.*`.
3. Copier **localement** le fichier `.env` de l'ancien dossier dans le nouveau (ne pas le publier). Le ZIP d'origine contenait `.env` : par précaution, renouveler le mot de passe SQL du compte dédié et la clé Flask, et mettre les valeurs correspondantes dans le nouveau `.env`. Si une clé Brevo y figurait, la renouveler également. Ne pas envoyer les valeurs à un tiers. Le nouveau ZIP n'inclut aucun fichier `.env` réel. `.env.example` est un modèle.
4. Dans le terminal PowerShell ouvert à la racine du nouveau projet :

```powershell
$ancien = "$env:USERPROFILE\Downloads\Méthode simplexe"
$python = Join-Path $ancien '.venv\Scripts\python.exe'
& $python database/connexion.py
& $python app.py
```

Si les dossiers sont ailleurs, adapter `$ancien`. Le serveur doit rester local, à `http://127.0.0.1:5000/`. Si l'ancien serveur tourne encore, l'arrêter avec Ctrl+C avant de démarrer celui-ci. Les dépendances étaient déjà installées sur le PC d'origine ; si nécessaire, `& $python -m pip install -r requirements.txt`.

### Installation neuve

Créer un environnement virtuel local, installer `requirements.txt`, importer `database/schema.sql` puis `database/migration_pro.sql` en tant qu'administrateur SQL. Créer un utilisateur SQL dédié limité à SELECT, INSERT, UPDATE, DELETE sur `simplex_solver.*`, renseigner `.env` depuis `.env.example`, générer une clé avec `python -c "import secrets; print(secrets.token_hex(32))"`. Créer le premier administrateur **seulement si aucun n'existe** : `python -m database.create_admin`.

## E-mail (Brevo)

Renseigner dans `.env` `BREVO_API_KEY` et `BREVO_SENDER_EMAIL` (expéditeur validé auprès de Brevo, clé dédiée). L'inscription, les renvois et la récupération du mot de passe utilisent l'API transactionnelle. Sans configuration, l'envoi signale une erreur ; aucun code de contournement ni compte de démonstration fictif. Les calculs publics restent disponibles. Le code de connexion supplémentaire peut être activé dans l'administration lorsque Brevo est configuré. Code 6 chiffres, validité 3 minutes, 3 essais, renvoi après 60 secondes, stockage HMAC et consommation transactionnelle. Les anciens codes de vérification expirés doivent être purgés régulièrement en production. La récupération par e-mail ne demande aucune validation manuelle.

## Les 22 écrans

1 accueil `/` ; 2 nouveau `/nouveau` ; 3 modélisation `/modelisation` ; 4 forme standard `/standard` ; 5 tableaux `/resolution` ; 6 graphique `/graphique` ; 7 résultats `/resultats` ; 8 cours `/cours` ; 9 exercices `/exercices` ; 10 à propos `/a-propos` ; 11 connexion `/connexion` ; 12 inscription `/inscription` (remplace l'ancienne activation par invitation) ; 13 code `/verification` ; 14 oubli `/mot-de-passe-oublie` ; 15 réinitialisation `/reinitialisation` ; 16 profil `/compte` ; 17 historique `/historique` (favoris, ouverture par recalcul, suppression) ; 18 tableau de bord `/admin` ; 19 utilisateurs `/admin/utilisateurs` ; 20 contenus `/admin/contenus` ; 21 journaux `/admin/journaux` ; 22 paramètres `/admin/parametres`.

Le design est une reproduction HTML/CSS du catalogue (palette marine/violet, cartes, barre de navigation, formulaires), non une copie pixel par pixel. Les textes sur l'accès interne ont été adaptés à la décision la plus récente. Les pages d'authentification sont centrées sans barre latérale. Les statistiques d'administration comptent les résolutions **enregistrées**, pas les calculs anonymes. Les contenus publics sont disponibles en version de secours si la base est indisponible. Les favoris se gèrent depuis l'historique.

## Architecture

- `models/simplex.py` : moteur d'origine, calculs indépendants de Flask.
- `models/utilisateur.py`, `models/codes.py`, `models/securite.py` : comptes, codes, limites et autorisations.
- `controllers/simplex_controller.py` : validation, calcul, tableaux, PNG Matplotlib.
- `controllers/auth_controller.py`, `controllers/espace.py`, `controllers/pages.py` : authentification, persistance, administration et routes HTML. Le contrôleur espace inclut encore des requêtes SQL ; extraction en services/modèles séparés possible lors d'un refactoring ultérieur.
- `templates/page.html`, `static/css/style.css`, `static/js/app.js` : vues responsives et interactions.
- `database/` : connexion, création admin, schéma, migration.
- `tests/` : moteur et API.

## Démonstration professeur

Depuis la page d'accueil : Exercices → Boucherie — maximisation → Résoudre → Forme standard → tableaux → graphique → résultats. Résultat attendu : x1=20, x2=30, Z=34000. Puis Boucherie — minimisation : x1=0, x2=40, Z=24000. Les calculs sont réalisés par NumPy, sans solveur externe. Avec plus de deux variables, le graphique représente l'évolution de Z. Pour Grand M et phase I, certains points intermédiaires ne sont pas admissibles au problème initial.

## Validation

`python -m unittest discover -s tests -v` : 20 tests moteur existants + 13 tests Flask (33 au total), réussis dans l'environnement de préparation. Le test de connexion et le déclenchement de l'inscription utilisent des simulations ; ils ne valident pas une vraie base ou un vrai e-mail. `node --check static/js/app.js` : syntaxe JavaScript validée. Les aperçus sont des rendus HTML/CSS des pages de l'application, pas des captures d'un parcours fonctionnel. Le navigateur de préparation a refusé la navigation locale : vérifier les parcours dans Edge sur le PC. Aucune instance MariaDB/Brevo réelle n'était accessible pour la validation de la migration, des transactions et des envois. Les paramètres de configuration sont bornés à 20 variables/contraintes et 1000 pivots.

## Avant publication (hors démonstration locale)

Activer HTTPS et `SESSION_COOKIE_SECURE=1`, utiliser un serveur WSGI de production, centraliser les limites de requêtes (actuellement en mémoire par processus), configurer des limites de temps/mémoire et une purge des codes expirés, auditer la confidentialité des journaux, vérifier la délivrabilité Brevo et la révocation des sessions. Une réinitialisation de mot de passe invalide les anciennes sessions via une empreinte HMAC du hash ; les comptes bloqués sont revérifiés à chaque requête. Le moteur est pédagogique et utilise des flottants ; les problèmes mal conditionnés peuvent demander un traitement numérique supplémentaire. Une revue de sécurité et des tests de bout en bout restent nécessaires. Ne pas exposer le serveur de développement Flask sur Internet.
