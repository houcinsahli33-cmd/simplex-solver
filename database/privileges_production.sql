-- Seulement pour initialisation Docker : le compte de service est cree par MariaDB.
REVOKE ALL PRIVILEGES ON simplex_solver.* FROM 'simplex_app'@'%';
GRANT SELECT, INSERT, UPDATE, DELETE ON simplex_solver.* TO 'simplex_app'@'%';
