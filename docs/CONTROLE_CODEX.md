# Contrôle final avec Codex dans VS Code

Ouvrir uniquement le dossier SimplexSolver_Pro. Demander :

« Analyse le projet Simplex Solver sans lire ni afficher le contenu de .env, et sans modifier le moteur models/simplex.py. Vérifie les 22 routes HTML, les méthodes mathématiques, les réponses JSON, la migration SQL non destructive sur une base de test, les droits par rôle, les codes e-mail, les sessions, le CSRF, la limitation des requêtes, l'historique et les favoris. Lance python -m unittest discover -s tests -v. Réalise ensuite un test de bout en bout sur navigateur avec XAMPP local et un compte de test. Pour Brevo, n'envoie de messages qu'à une adresse de test explicitement autorisée. Ne touche à aucune autre base ni au projet original. Présente les anomalies avant toute modification importante ; conserve les couleurs, la disposition et les fonctionnalités du catalogue de référence. »

## Checklist de recette locale
- [ ] migration SQL, 14 tables au total (8 anciennes + 6 nouvelles) ; contenu initial visible
- [ ] parcours public de résolution, MAX et MIN, méthodes classique, Grand M, deux phases
- [ ] tableau de pivot, graphique PNG, résultats et cas particuliers
- [ ] inscription réelle par code : code faux, expiration, renvoi, code déjà utilisé
- [ ] connexion / déconnexion, compte bloqué, récupération de mot de passe, invalidation de session
- [ ] historique, sauvegarde, favoris et suppression ; isolation entre deux comptes
- [ ] administration : accès refusé aux visiteurs et utilisateurs ordinaires ; cours, exercices, journaux, paramètres
- [ ] affichage mobile, navigation clavier, absence d'erreurs JS dans la console
- [ ] aucun secret dans Git ou dans le ZIP ; HTTPS et protection de production avant publication
