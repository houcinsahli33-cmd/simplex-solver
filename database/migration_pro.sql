USE simplex_solver;
CREATE TABLE IF NOT EXISTS codes_verification (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, email VARCHAR(255) NOT NULL,
 usage_code ENUM('inscription','reset','connexion') NOT NULL,
 code_hash CHAR(64) NOT NULL, donnees JSON, tentatives INT NOT NULL DEFAULT 0,
 expiration DATETIME NOT NULL, cree DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE KEY email_usage(email,usage_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS contenus (
 id INT AUTO_INCREMENT PRIMARY KEY, categorie ENUM('cours','exercice') NOT NULL,
 titre VARCHAR(200) NOT NULL, contenu TEXT NOT NULL, donnees JSON,
 statut ENUM('publie','brouillon') NOT NULL DEFAULT 'brouillon',
 date_creation DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS journaux (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, utilisateur_id INT NULL,
 action VARCHAR(100) NOT NULL, adresse_ip VARCHAR(45),
 date_creation DATETIME DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY (utilisateur_id) REFERENCES utilisateurs(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS plateforme (
 id INT PRIMARY KEY, max_iterations INT NOT NULL DEFAULT 1000,
 max_dimension INT NOT NULL DEFAULT 50, maintenance BOOLEAN DEFAULT FALSE,
 journalisation BOOLEAN DEFAULT TRUE, double_auth BOOLEAN DEFAULT FALSE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT IGNORE INTO plateforme(id) VALUES (1);
CREATE TABLE IF NOT EXISTS favoris (
 utilisateur_id INT NOT NULL, resolution_id INT NOT NULL,
 PRIMARY KEY(utilisateur_id,resolution_id),
 FOREIGN KEY(utilisateur_id) REFERENCES utilisateurs(id) ON DELETE CASCADE,
 FOREIGN KEY(resolution_id) REFERENCES resolutions(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS migrations_app (nom VARCHAR(100) PRIMARY KEY) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

START TRANSACTION;
INSERT INTO contenus(categorie,titre,contenu,statut) SELECT 'cours','Programmation linéaire','Optimiser une fonction linéaire Z = C · x sous des contraintes linéaires et x ≥ 0. Les coefficients C définissent le gain ou le coût.','publie' WHERE NOT EXISTS(SELECT 1 FROM migrations_app WHERE nom='contenus_v1');
INSERT INTO contenus(categorie,titre,contenu,statut) SELECT 'cours','Principe du simplexe','Le simplexe visite des bases admissibles et améliore la fonction objectif jusqu’à un optimum ou une direction non bornée.','publie' WHERE NOT EXISTS(SELECT 1 FROM migrations_app WHERE nom='contenus_v1');
INSERT INTO contenus(categorie,titre,contenu,statut) SELECT 'cours','Tableau du simplexe','Ajouter des variables d’écart pour ≤, de surplus pour ≥ et des artificielles pour obtenir une base de départ. Normaliser les seconds membres négatifs.','publie' WHERE NOT EXISTS(SELECT 1 FROM migrations_app WHERE nom='contenus_v1');
INSERT INTO contenus(categorie,titre,contenu,statut) SELECT 'cours','Règles du pivot','Choisir une colonne améliorante, calculer bᵢ/aᵢⱼ seulement si aᵢⱼ > 0, puis sélectionner le rapport minimal. Normaliser la ligne pivot et annuler les autres coefficients de la colonne.','publie' WHERE NOT EXISTS(SELECT 1 FROM migrations_app WHERE nom='contenus_v1');
INSERT INTO contenus(categorie,titre,contenu,statut) SELECT 'cours','Cas particuliers','Non borné : aucune ligne sortante admissible. Irréalisable : la somme minimale des artificielles reste positive. Dégénérescence : variable de base nulle. Optima multiples : plusieurs solutions distinctes ont la même valeur.','publie' WHERE NOT EXISTS(SELECT 1 FROM migrations_app WHERE nom='contenus_v1');
INSERT INTO contenus(categorie,titre,contenu,statut) SELECT 'cours','Grand M et deux phases','Grand M pénalise symboliquement les artificielles. Deux phases minimise d’abord leur somme puis optimise l’objectif original. La règle de Bland prévient le cyclage.','publie' WHERE NOT EXISTS(SELECT 1 FROM migrations_app WHERE nom='contenus_v1');
INSERT INTO contenus(categorie,titre,contenu,donnees,statut) SELECT 'exercice','Boucherie — maximisation','x₁ = 20, x₂ = 30, Z = 34 000 DA.','{"titre": "Boucherie — maximisation", "C": [800, 600], "A": [[1, 1], [15, 10]], "b": [50, 600], "signes": ["<=", "<="], "type_optimisation": "MAX", "methode": "classique", "solution": "x₁ = 20, x₂ = 30, Z = 34 000 DA."}','publie' WHERE NOT EXISTS(SELECT 1 FROM migrations_app WHERE nom='contenus_v1');
INSERT INTO contenus(categorie,titre,contenu,donnees,statut) SELECT 'exercice','Boucherie — minimisation','x₁ = 0, x₂ = 40, Z = 24 000 DA.','{"titre": "Boucherie — minimisation", "C": [800, 600], "A": [[1, 1], [15, 10], [1, 1]], "b": [50, 600, 40], "signes": ["<=", "<=", ">="], "type_optimisation": "MIN", "methode": "deux_phases", "solution": "x₁ = 0, x₂ = 40, Z = 24 000 DA."}','publie' WHERE NOT EXISTS(SELECT 1 FROM migrations_app WHERE nom='contenus_v1');
INSERT INTO contenus(categorie,titre,contenu,donnees,statut) SELECT 'exercice','Optima multiples','Z = 4 sur le segment x₁ + x₂ = 4.','{"titre": "Optima multiples", "C": [1, 1], "A": [[1, 1]], "b": [4], "signes": ["<="], "type_optimisation": "MAX", "methode": "auto", "solution": "Z = 4 sur le segment x₁ + x₂ = 4."}','publie' WHERE NOT EXISTS(SELECT 1 FROM migrations_app WHERE nom='contenus_v1');
INSERT IGNORE INTO migrations_app(nom) VALUES('contenus_v1');
COMMIT;
