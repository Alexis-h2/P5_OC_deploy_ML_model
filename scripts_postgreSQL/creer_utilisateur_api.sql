-- Ce script documente la création de l'utilisateur dédié à l'API. Il ne sera pas exécuté par l'application.
-- Création de l'utilisateur dédié à l'API (principe du moindre privilège).
-- À exécuter une seule fois avec un administrateur (postgres) sur futurisys_db.
-- Remplacer CHANGER_LE_MOT_DE_PASSE avant exécution. Ne jamais commiter le vrai mot de passe.

CREATE ROLE futurisys_api WITH LOGIN PASSWORD 'CHANGER_LE_MOT_DE_PASSE';

-- La table employees est en lecture seule : l'API ne fait que la lire.
GRANT SELECT ON employees TO futurisys_api;

-- Les tables de traçabilité : l'API lit et insère, sans modifier ni supprimer.
GRANT SELECT, INSERT ON prediction_requests, prediction_results TO futurisys_api;

-- Les compteurs d'identifiants, nécessaires pour insérer.
GRANT USAGE, SELECT ON SEQUENCE prediction_requests_id_seq, prediction_results_id_seq TO futurisys_api;
