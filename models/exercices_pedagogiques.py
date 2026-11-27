from models.contenu import EXERCICES

# Existing exercises remain accessible; the mixed model is an additional practice item.
EXERCICES_GUIDES=[
 {**EXERCICES[0], 'description':'Une boucherie fabrique des merguez et des boulettes. Elle cherche à maximiser son profit en respectant ses ressources disponibles.', 'theme':'Programmation linéaire','attendu':'Valeurs optimales de x₁, x₂ et du profit maximal Z.','image':'exercise-butcher-v13'},
 {**EXERCICES[1], 'titre':'Atelier — minimisation','description':'Un atelier doit produire au moins 40 unités, tout en respectant ses capacités. Il cherche à minimiser le coût total de production.', 'theme':'Méthode des deux phases','attendu':'Quantités optimales et coût minimal Z.','image':'exercise-atelier'},
 {'titre':'Production — contraintes mixtes','C':[12,8],'A':[[4,4],[6,3],[1,1]],'b':[1400,1800,200],'signes':['<=','<=','>='],'type_optimisation':'MAX','methode':'grand_m','description':'Une entreprise fabrique deux produits. Elle doit respecter ses capacités et une quantité minimale de production.','theme':'Méthode du Grand M','attendu':'Plan de production optimal et bénéfice maximal.','image':'exercise-production'},
 {**EXERCICES[2],'description':'Deux produits apportent le même gain unitaire et partagent une ressource. Étudiez l’unicité de l’optimum.','theme':'Cas particuliers','attendu':'Valeur optimale et caractérisation des solutions multiples.','image':'exercise-optima'},
]
SERIES=[{'numero':1,'titre':'Simplexe classique','slug':'td1'},{'numero':2,'titre':'Grand M et deux phases','slug':'td2'},{'numero':3,'titre':'Cas particuliers','slug':'td3'}]
PDF_AUTORISES={f'{s["slug"]}-{type_}.pdf' for s in SERIES for type_ in ('enonce','corrige')}
