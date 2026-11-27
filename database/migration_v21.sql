-- Migration additive, a executer avec un compte SQL autorise au DDL.
-- Selectionner la base de l'application avant execution. Sauvegarde prealable obligatoire.
ALTER TABLE codes_verification MODIFY usage_code ENUM('inscription','reset','connexion','email_change') NOT NULL;
CREATE TABLE IF NOT EXISTS progression_exercices (
 utilisateur_id INT NOT NULL, exercice_hash CHAR(64) NOT NULL, termine DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(utilisateur_id,exercice_hash), FOREIGN KEY(utilisateur_id) REFERENCES utilisateurs(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS photos_profil (
 utilisateur_id INT PRIMARY KEY, image MEDIUMBLOB NOT NULL,
 FOREIGN KEY(utilisateur_id) REFERENCES utilisateurs(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS support_demandes (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, utilisateur_id INT NOT NULL,
 sujet VARCHAR(150) NOT NULL, message TEXT NOT NULL, reponse TEXT,
 statut ENUM('ouvert','traite') NOT NULL DEFAULT 'ouvert', cree DATETIME DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(utilisateur_id) REFERENCES utilisateurs(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS limites_requetes (
 cle CHAR(64) PRIMARY KEY, debut BIGINT NOT NULL, compteur INT NOT NULL, INDEX(debut)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT IGNORE INTO migrations_app(nom) VALUES ('v21');
