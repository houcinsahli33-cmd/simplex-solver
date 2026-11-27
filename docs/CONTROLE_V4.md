# Contrôle de livraison V4

## Périmètre
- Six maquettes publiques validées, sans barre latérale.
- Illustrations, icônes de titres et plusieurs pictogrammes originaux recadrés ; texte, formulaires, tableaux, navigation et boutons reconstruits en HTML/CSS/JS.
- Cours, exercices, à propos et graphique détaillé : nouvelle navigation publique, contenu existant.
- Aucun changement au modèle mathématique, aux modèles de compte, à l’authentification, aux templates privés ni aux tables MySQL. Le contrôleur de calcul génère seulement une vue PNG compacte supplémentaire, sans changer le calcul ni le PNG complet.

## Tests réalisés
- 43 tests unitaires / API réussis, incluant les 37 tests existants et 6 nouveaux tests V4 (routes publiques, absence de sidebar, préservation du modèle privé, assets, vrai résultat de l’exemple).
- Syntaxe JavaScript vérifiée par Node.
- Chromium hors réseau : six écrans rendus avec les fichiers réels, plus accueil et configuration à 390 px. Adaptateur de test : assets incorporés en mémoire, navigation simulée, sessionStorage conservé par le banc, requêtes fetch transmises au client Flask réel. Pas de résultat mathématique simulé.
- Parcours : bouton accueil, plus/moins, saisie, aperçu dynamique, conservation des coefficients lors du retour en arrière, appel CSRF et calcul Flask, forme standard, pivot, navigation des tableaux, résultat, bascule domaine/évolution, impression PDF, agrandissement graphique.
- Exemple : MAX 12x1+8x2, contraintes 4x1+4x2≤1400, 6x1+3x2≤1800, 2x1+6x2≤1800. Solution x1=250, x2=100, Z=3800, 2 pivots. Les valeurs incohérentes de la maquette de résultats ne sont pas reproduites.

## Contrôles restant à faire sur le PC
- Démarrer Flask sur localhost et vérifier le rendu dans Edge/Chrome avec les vraies URL, les cookies et le fichier .env local. L'environnement de préparation refuse la navigation HTTP du navigateur.
- Vérifier l'enregistrement en base, l'authentification et l'envoi de vrais codes Brevo après migration si elle n'a pas été importée. Les tests de comptes utilisent des simulations.
- Comparer les six pages avec les PNG originaux à la même taille de fenêtre. Typographie, quelques icônes, arrière-plan et tailles peuvent différer : l'identité pixel à pixel n'est pas certifiée. Les grands tableaux défilent et les pages peuvent s'allonger selon les données ; la mise en page mobile est adaptée plutôt que copiée.
- Le lien Contact mène à À propos faute d’adresse de contact fournie. Les textes confidentialité et conditions sont informatifs, à compléter avant publication.
- Export PDF : choisir « Enregistrer au format PDF » dans la boîte d'impression du navigateur. Aucun fichier PDF n'est automatiquement envoyé au serveur.
- Le projet reste en développement local ; vérifier la sécurité avant publication.
