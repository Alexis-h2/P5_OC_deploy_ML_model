# Projet 5 : Déployez un modèle de Machine Learning

API de prédiction du risque d'attrition (départ) des collaborateurs de l'entreprise fictive **Futurisys**, développée dans le cadre de la formation AI Engineer OpenClassrooms.

L'API reçoit les 45 caractéristiques d'un collaborateur et renvoie sa prédiction de départ (0 ou 1) avec la probabilité associée, selon une stratégie RH choisie (3 scénarios). Chaque requête et chaque résultat sont enregistrés dans une base PostgreSQL pour assurer la traçabilité complète des échanges avec le modèle.

## Sommaire

1. [Technologies et choix techniques](#technologies-et-choix-techniques)
2. [Structure du projet](#structure-du-projet)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Authentification et sécurité](#authentification-et-sécurité)
6. [Base de données PostgreSQL](#base-de-données-postgresql)
7. [Lancer l'API](#lancer-lapi)
8. [## Lancer avec Docker](#lancer-avec-docker)
9. [Endpoints et exemple d'appel](#endpoints-et-exemple-dappel)
10. [Traitement et stockage des données](#traitement-et-stockage-des-données)
11. [Tests et couverture](#tests-et-couverture)
12. [Environnements](#environnements)
13. [Workflow Git et CI](#workflow-git-et-ci)
14. [Documentation du modèle](#documentation-du-modèle)
15. [Maintenance du modèle](#maintenance-du-modèle)
16. [Exploitation analytique](#exploitation-analytique)
17. [Limites du projet](#limites-du-projet)
18. [Perspectives vers une mise en production](#perspectives-vers-une-mise-en-production)

## Technologies et choix techniques

| Outil | Rôle | Pourquoi ce choix |
|---|---|---|
| Python 3.13 | Langage | Langage de l'écosystème Machine Learning utilisé dans la formation |
| uv | Gestion de l'environnement et des dépendances | Rapide, et `uv.lock` rend l'installation reproductible |
| FastAPI | API web | Documentation Swagger/OpenAPI générée automatiquement, validation intégrée, performances |
| Pydantic | Validation des données d'entrée | Types, bornes et champs obligatoires déclarés dans un schéma unique |
| SQLAlchemy | ORM | Évite d'écrire le SQL à la main et permet de changer de moteur (PostgreSQL ou SQLite) |
| PostgreSQL | Base de données (développement et production) | Base relationnelle robuste, avec clés étrangères et contraintes |
| SQLite (en mémoire) | Base des tests automatisés | Rapide, sans serveur, isolée à chaque test |
| CatBoost, scikit-learn | Modèles de Machine Learning | Modèles issus du projet d'entraînement précédent |
| Pytest, pytest-cov | Tests et couverture | Standard Python, fixtures et paramétrage |
| Ruff | Qualité et style du code | Rapide, remplace plusieurs outils (lint, tri des imports) |
| GitHub Actions | Intégration continue | Intégré au dépôt, gratuit pour un dépôt public |

**Pourquoi `pyproject.toml` + `uv.lock` plutôt qu'un `requirements.txt` ?** Le fichier `pyproject.toml` déclare les dépendances et la configuration des outils. Le fichier `uv.lock` fige les versions exactes, ce qui rend l'installation identique sur toutes les machines et dans la CI. C'est l'équivalent moderne d'un `requirements.txt`.

**Pourquoi SQLite pour les tests et PostgreSQL ailleurs ?** Les tests doivent être rapides, reproductibles et exécutables dans la CI sans serveur de base de données. SQLAlchemy permet de changer de moteur sans modifier le code de l'API.

## Structure du projet

    .
    ├── app/                      # Code de l'API
    │   ├── main.py               # Endpoints FastAPI
    │   ├── config.py             # Paramètres (environnement, clé API, chemins)
    │   ├── database.py           # Connexion SQLAlchemy
    │   ├── model_postgresql.py   # Tables SQL (employees, requêtes, résultats)
    │   ├── schemas.py            # Schémas Pydantic (validation)
    │   └── ml.py                 # Chargement des modèles et prédiction
    ├── models/                   # Modèles entraînés (.joblib)
    ├── data/                     # Jeu de données (df_attrition_final.csv, données brutes)
    ├── docs/images/              # Schéma de la base de données
    ├── scripts_postgreSQL/       # Scripts de la base (init_db.py, creer_utilisateur_api.sql)
    ├── tests_pytest/             # Tests automatiques
    │   ├── conftest.py           # Fixtures partagées (base SQLite de test)
    │   ├── test_api.py           # Tests fonctionnels (cas nominaux, persistance)
    │   ├── test_api_erreurs.py   # Tests d'erreurs et de cas limites
    │   ├── test_unitaires.py     # Tests unitaires (ml.py, database.py)
    │   └── test_integrite_bdd.py # Tests d'intégrité de la base (rollback, contraintes)
    ├── .github/workflows/        # Pipeline CI (ci.yml)
    ├── .env.example              # Modèle de fichier .env, sans secret
    ├── CONTRIBUTING.md           # Conventions de code, de commits et de branches
    ├── pyproject.toml            # Dépendances et configuration des outils
    ├── uv.lock                   # Versions exactes des dépendances
    └── README.md

## Installation

Prérequis : [Git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/) et PostgreSQL (pour le mode développement).

Étape 1 : récupérer le projet.

    git clone https://github.com/Alexis-h2/P5_OC_deploy_ML_model.git
    cd P5_OC_deploy_ML_model

Étape 2 : installer Python 3.13 et les dépendances exactes définies dans `uv.lock`.

    uv sync

## Configuration

Copier le fichier `.env.example` en `.env` à la racine du projet, puis remplacer les valeurs. Le fichier `.env` est ignoré par Git et ne doit **jamais** être publié.

    ENVIRONMENT=dev
    DATABASE_URL_P5_AI_OC=postgresql+psycopg://futurisys_api:CHANGER_LE_MOT_DE_PASSE@localhost:5432/futurisys_db
    API_KEY_P5_AI_OC=CHANGER_LA_CLE_SECRETE

| Variable | Rôle |
|---|---|
| `ENVIRONMENT` | `dev`, `test` ou `prod` |
| `DATABASE_URL_P5_AI_OC` | URL de connexion à PostgreSQL |
| `API_KEY_P5_AI_OC` | Clé attendue dans l'en-tête `X-API-Key` |

Les chemins des modèles (`CATBOOST_MODEL_PATH`, `LOGREG_MODEL_PATH`) ont une valeur par défaut dans `app/config.py` et peuvent être surchargés dans le `.env`.

**Important :** `app/config.py` contient des valeurs par défaut publiques (dont une clé de développement). Elles ne servent qu'à éviter un plantage en local : hors tests, la clé API et l'URL de la base doivent toujours être définies dans le `.env`.

## Authentification et sécurité

### Authentification de l'API

- L'endpoint `/predict` est protégé par une **clé API** transmise dans l'en-tête HTTP `X-API-Key`. Sans clé, ou avec une clé incorrecte, l'API répond `401`.
- Les endpoints `/`, `/health` et `/scenarios` sont publics : ils ne manipulent aucune donnée sensible.
- Il n'y a pas de comptes utilisateurs dans l'API, donc aucun mot de passe applicatif n'est stocké et aucun hachage n'est nécessaire. La clé est lue dans l'environnement et n'est jamais écrite dans le code.
- Le mot de passe du rôle PostgreSQL est géré par PostgreSQL, qui le stocke sous forme hachée (SCRAM-SHA-256 par défaut dans les versions récentes).

### Gestion des accès à la base de données

L'API ne se connecte pas avec le super-utilisateur `postgres` mais avec un rôle dédié, `futurisys_api`, selon le principe du moindre privilège :

| Objet | Droits de `futurisys_api` |
|---|---|
| Table `employees` | Lecture seule (`SELECT`) |
| Tables `prediction_requests` et `prediction_results` | Lecture et insertion (`SELECT`, `INSERT`) |
| Séquences des identifiants des deux tables de prédiction | `USAGE`, `SELECT` |
| Suppression, modification, création ou suppression de tables | Aucun droit |

Le script `scripts_postgreSQL/creer_utilisateur_api.sql` documente cette configuration. Il contient un mot de passe factice à remplacer avant exécution. Un test manuel a vérifié qu'une suppression sur `employees` avec ce rôle est refusée (« droit refusé pour la table employees »).

L'initialisation de la base (`init_db.py`) crée des tables : c'est une opération d'administrateur, à lancer avec un compte disposant de ces droits. L'utilisation courante de l'API se fait ensuite avec `futurisys_api`.

### Gestion des secrets

- En local : fichier `.env`, présent dans le `.gitignore`. Seul `.env.example`, qui ne contient aucun secret, est versionné.
- Dans la CI : secrets du dépôt GitHub (*Settings → Secrets and variables → Actions*). Les tests tournent avec SQLite en mémoire et n'utilisent aucune base réelle.
- L'historique Git a été vérifié : aucun mot de passe n'y figure.

### Données personnelles et RGPD

- Les données RH sont des données sensibles. Le jeu de données du projet est fictif et ne contient ni nom ni identifiant direct.
- Principe de minimisation : seules les variables nécessaires au modèle sont enregistrées dans `prediction_requests`.
- Une prédiction est une aide à la décision. Elle ne doit jamais constituer à elle seule une décision RH, qui reste humaine.
- En usage réel, il faudrait définir une base légale, une durée de conservation des requêtes et une procédure d'accès et de suppression.

## Base de données PostgreSQL

### Tables

| Table | Rôle |
|---|---|
| `employees` | Dataset initial des collaborateurs (1470 lignes), chargé depuis `data/df_attrition_final.csv` |
| `prediction_requests` | Données d'entrée envoyées à l'API (scénario, date, 45 variables) |
| `prediction_results` | Résultat du modèle (modèle utilisé, seuil, prédiction, probabilité), lié à la requête par `request_id` |

### Schéma

![Schéma de la base de données](docs/images/schema_bdd.png)

Relations et contraintes :

- `prediction_results.request_id` est une clé étrangère vers `prediction_requests.id`.
- `request_id` porte une contrainte d'unicité : une requête possède au plus un résultat. Ce choix traduit le fonctionnement de l'API, où chaque appel à `/predict` produit exactement une prédiction.
- Les colonnes sont `NOT NULL`, sauf `employees.attrition`.
- La table `employees` est indépendante : elle sert de jeu de données de référence. Les prédictions concernent de nouveaux profils envoyés à l'API.

Volume : chaque appel écrit une ligne par table de prédiction. Les clés primaires sont indexées, ainsi que `request_id` grâce à sa contrainte d'unicité. En cas de forte volumétrie, un index sur `created_at` et `scenario` serait ajouté pour les analyses.

### Création de la base et insertion du dataset

1. Créer une base vide nommée `futurisys_db` dans PostgreSQL (avec pgAdmin ou `psql`).
2. Renseigner `DATABASE_URL_P5_AI_OC` dans le `.env` avec un compte autorisé à créer des tables.
3. Lancer le script d'initialisation depuis la racine du projet, avec `ENVIRONMENT=dev` (ne pas utiliser `test`, qui cible SQLite en mémoire) :

        uv run python -m scripts_postgreSQL.init_db

4. Créer ensuite le rôle dédié avec `scripts_postgreSQL/creer_utilisateur_api.sql` (après avoir remplacé le mot de passe), puis mettre son identifiant dans le `.env`.

Le script `init_db.py` :

- crée les 3 tables si elles n'existent pas ;
- importe le CSV dans `employees` ;
- peut être relancé sans danger : si `employees` contient déjà des lignes, l'import est ignoré, donc sans doublons ;
- annule l'import (`rollback`) en cas d'erreur.

### Exemples d'entrées et vérification de la traçabilité

Requête SQL à lancer dans pgAdmin pour relier chaque requête à son résultat :

    SELECT r.id, r.scenario, res.threshold_applied, res.prediction, res.probability_attrition
    FROM prediction_requests r
    JOIN prediction_results res ON res.request_id = r.id;

## Lancer l'API

Prérequis : PostgreSQL démarré, tables créées, fichier `.env` renseigné.

    uv run uvicorn app.main:app --reload

- API : http://127.0.0.1:8000
- Documentation interactive (Swagger) : http://127.0.0.1:8000/docs
- Documentation alternative (ReDoc) : http://127.0.0.1:8000/redoc

Dans Swagger, cliquer sur **Authorize**, saisir la valeur de `API_KEY_P5_AI_OC`, puis tester `POST /predict`.

## Lancer avec Docker

Docker permet de lancer l'API et sa base PostgreSQL avec une seule commande, sans installer Python ni PostgreSQL.

Prérequis : Docker Desktop installé et démarré.

Étape 1 : ajouter dans le fichier `.env` (modèle dans `.env.example`) un mot de passe pour la base du conteneur, distinct de celui de PostgreSQL en local, ainsi que la clé API.

    POSTGRES_PASSWORD=un-mot-de-passe-lettres-et-chiffres
    API_KEY_P5_AI_OC=une-cle-secrete-longue-et-unique

Étape 2 : construire et lancer les conteneurs.

    docker compose up -d --build

Étape 3 : charger le dataset dans la base du conteneur (une seule fois).

    docker compose exec api python -m scripts_postgreSQL.init_db

Étape 4 : ouvrir Swagger sur http://127.0.0.1:8000/docs.

Commandes utiles :

    docker compose ps            # état des conteneurs
    docker compose logs -f api   # journaux de l'API
    docker compose down          # arrêt (les données sont conservées)
    docker compose down -v       # arrêt et suppression des données

Fonctionnement :

- `Dockerfile` : construit l'image de l'API (Python 3.13, dépendances de `uv.lock`, code, modèles).
- `docker-compose.yml` : lance l'API et PostgreSQL, les relie par un réseau interne (l'API joint la base par le nom `db`) et conserve les données dans un volume.
- `.dockerignore` : empêche de copier `.env`, `.git` et les tests dans l'image.
- La base du conteneur est exposée sur le port 5433 du PC (pour pgAdmin), afin de ne pas entrer en conflit avec un PostgreSQL local sur le port 5432.
- La CI construit l'image et vérifie que l'API démarre dedans.

Limite : dans le conteneur, l'API se connecte avec l'utilisateur `postgres` (administrateur), car elle crée les tables au démarrage. Il s'agit d'un environnement de démonstration. Le script `scripts_postgreSQL/creer_utilisateur_api.sql` permet de créer l'utilisateur à droits limités `futurisys_api`.


## Endpoints et exemple d'appel

| Méthode | Route | Description | Clé API |
|---|---|---|---|
| GET | `/` | Page d'accueil avec les liens utiles | Non |
| GET | `/health` | Vérifie que le service fonctionne | Non |
| GET | `/scenarios` | Liste les 3 stratégies RH (modèle et seuil) | Non |
| POST | `/predict?scenario=...` | Prédit le risque de départ et l'enregistre en base | Oui |

### Les 3 scénarios RH

| Scénario | Modèle | Seuil | Objectif |
|---|---|---|---|
| `equilibre` (défaut) | Régression logistique | 0.62 | Meilleur équilibre entre précision et rappel (F1) |
| `prevention_max` | CatBoost | 0.39 | Détecter un maximum de départs potentiels (rappel, F2) |
| `rdv_cibles` | Régression logistique | 0.78 | Limiter les rendez-vous RH inutiles (précision, F0.5) |

La prédiction vaut 1 si la probabilité d'attrition est supérieure ou égale au seuil du scénario, sinon 0. Pour un même collaborateur, deux scénarios utilisant le même modèle donnent la même probabilité : seul le seuil change.

### Exemple d'appel

Dans Swagger (`/docs`) : cliquer sur `POST /predict`, puis **Try it out**. Un corps de requête d'exemple est pré-rempli. Cliquer sur **Execute**.

Avec curl (le corps complet comporte 45 champs, voir l'exemple pré-rempli dans Swagger, à enregistrer dans `employe.json`) :

    curl -X POST "http://127.0.0.1:8000/predict?scenario=equilibre" \
      -H "X-API-Key: VOTRE_CLE_API" \
      -H "Content-Type: application/json" \
      -d @employe.json

Réponse (les valeurs dépendent du collaborateur) :

    {
      "scenario": "equilibre",
      "scenario_label": "Scénario A — Meilleur équilibre (Logistic Regression, seuil 62 %)",
      "model_used": "logreg",
      "threshold_applied": 0.62,
      "prediction": 0,
      "attrition_label": "Non",
      "probability_attrition": 0.1277
    }

### Validation et erreurs

| Code | Cause |
|---|---|
| 200 | Prédiction réussie |
| 401 | Clé API absente ou invalide |
| 422 | Données invalides : champ manquant, champ inconnu, mauvais type, valeur hors bornes, scénario inconnu |

La validation est faite par Pydantic (`app/schemas.py`) : types, bornes (par exemple `age` entre 18 et 75, satisfactions entre 1 et 4, indicateurs 0 ou 1) et champs obligatoires. Les champs inconnus sont refusés (`extra="forbid"`). Les bornes des variables dérivées sont des bornes de plausibilité, volontairement plus larges que les valeurs du jeu d'entraînement.

Les 45 variables doivent être fournies **déjà calculées**, y compris les variables dérivées :

- `ratio_salaire_median_echelon` = revenu mensuel / médiane du revenu de l'échelon hiérarchique ;
- `stabilite_manageriale` = années sous le responsable actuel / (années dans le poste actuel + 1) ;
- `usure_heures_sup` = heures supplémentaires (0 ou 1) × (5 − satisfaction équilibre pro/perso) ;
- `ratio_heures_sup_salaire` = heures supplémentaires (0 ou 1) / log(1 + revenu mensuel) ;
- `poste_a_risque` = 1 si le poste fait partie des 5 postes les plus exposés (Représentant Commercial, Consultant, Ressources Humaines, Cadre Commercial, Assistant de Direction), sinon 0 ;
- `pression_trajet` = déplacements fréquents (0 ou 1) × distance domicile-travail ;
- `sans_pee` = 1 si aucune participation au PEE, sinon 0 ;
- `nb_insatisfactions` = nombre de notes de satisfaction inférieures ou égales à 2 (de 0 à 4).

Les variables catégorielles (poste, département, statut marital, domaine d'étude) sont encodées en colonnes 0/1, avec une modalité de référence dont toutes les colonnes valent 0. Par exemple, pour le poste, 8 colonnes décrivent 9 postes. Dans la base `employees`, les 292 collaborateurs ayant les 8 colonnes `poste_...` à 0 ont tous `poste_a_risque = 1`, ce qui est cohérent avec la liste ci-dessus.

`frequence_deplacement` est encodée ainsi : 0 = Aucun, 1 = Occasionnel, 2 = Fréquent.

## Traitement et stockage des données

Parcours d'une requête `POST /predict` :

1. Le client envoie les 45 variables et la clé `X-API-Key`.
2. FastAPI vérifie la clé API (sinon 401).
3. Pydantic valide les données (sinon 422).
4. Les données sont transformées en DataFrame, avec les colonnes dans l'ordre exact de l'entraînement.
5. Le modèle et le seuil du scénario choisi sont appliqués.
6. La requête est enregistrée dans `prediction_requests`, puis le résultat dans `prediction_results` (lié par `request_id`).
7. La transaction est validée (`commit`) et la réponse JSON est renvoyée.

La prédiction est calculée avant l'écriture en base. Les deux enregistrements sont ensuite faits dans une même transaction : si l'écriture du résultat échoue, la requête est annulée aussi, et la base ne contient jamais de requête sans résultat. Ce comportement est vérifié par un test (`test_integrite_bdd.py`). Une requête refusée par la validation (422) n'écrit rien en base.

## Tests et couverture

Les tests utilisent une base SQLite en mémoire : aucun serveur PostgreSQL n'est nécessaire. Une fixture (`conftest.py`) crée des tables vierges avant chaque test et les supprime après, pour garantir l'isolation et la reproductibilité.

### Contenu de la suite (62 tests)

| Fichier | Type | Tests | Contenu |
|---|---|---|---|
| `test_api.py` | Fonctionnel | 8 | Endpoints, authentification, prédiction sur les 3 scénarios, persistance en base |
| `test_api_erreurs.py` | Fonctionnel | 32 | Champ manquant, champ inconnu, valeurs hors bornes, valeurs limites, mauvais type, scénario inconnu, mauvaise clé API, aucune écriture si requête refusée, cohérence entre `schemas.py` et `ml.py`, reproductibilité |
| `test_unitaires.py` | Unitaire | 18 | `predict_attrition` (seuils avec un faux modèle, ordre des 45 colonnes, arrondi, scénario inconnu) et `get_db` (session fournie puis fermée) |
| `test_integrite_bdd.py` | Intégrité | 4 | Rollback si l'écriture du résultat échoue, aucune trace après un 422, unicité de `request_id`, contrainte `NOT NULL` |

L'API n'expose aucune suppression : la base est conçue pour conserver l'historique des échanges avec le modèle. Le rôle `futurisys_api` n'a d'ailleurs pas le droit de supprimer.

### Lancer les tests

Sous PowerShell (Windows) :

    uv run ruff check .
    $env:ENVIRONMENT="test"
    uv run pytest tests_pytest --cov=app --cov-report=term-missing
    Remove-Item Env:ENVIRONMENT

Sous Linux / macOS :

    uv run ruff check .
    ENVIRONMENT=test uv run pytest tests_pytest --cov=app --cov-report=term-missing

### Rapport de couverture

Couverture totale : **99 %**. La seule zone non couverte est la branche PostgreSQL de `app/database.py` (lignes 23 à 33). C'est volontaire : les tests automatisés utilisent SQLite en mémoire pour être rapides et indépendants d'un serveur. La connexion PostgreSQL est vérifiée manuellement en environnement de développement (API lancée, lignes visibles dans pgAdmin).

À chaque exécution de la CI, un rapport HTML (`htmlcov/`) et un rapport XML (`coverage.xml`) sont générés et conservés comme artifact GitHub Actions nommé `rapport-couverture`, téléchargeable pendant 30 jours depuis l'onglet **Actions**.

## Environnements

| | **test** | **dev** | **prod** |
|---|---|---|---|
| Où | CI GitHub et tests locaux | Poste du développeur | Cible future, non déployée |
| `ENVIRONMENT` | `test` | `dev` | `prod` |
| Base de données | SQLite en mémoire | PostgreSQL local | PostgreSQL de production |
| Configuration | Variables du workflow | Fichier `.env` | Variables d'environnement ou secrets de la plateforme |

Ne pas confondre la branche Git `dev` et l'environnement `dev` : l'une est un nom dans Git, l'autre un lieu d'exécution de l'application. Dans le code actuel, `prod` utilise la même connexion PostgreSQL que `dev`, avec une URL et des secrets différents.

## Workflow Git et CI

### Branches et versions

- `main` : version stable, protégée. Les modifications y arrivent uniquement par Pull Request, avec le check de CI `Lint & Tests (Env Test)` obligatoire.
- `dev` : branche d'intégration.
- `feature/...`, `fix/...`, `docs/...`, `test/...`, `chore/...` : une branche par tâche, créée depuis `dev`, fusionnée par Pull Request.
- Les versions sont repérées par des tags (`v0.1.0`, puis `v1.0.0` pour la version finale).

Les règles complètes (nommage, commits, Pull Requests, style de code) sont dans [CONTRIBUTING.md](CONTRIBUTING.md). Les premières étapes de mise en place du projet ont été réalisées directement sur `dev` ; le travail par branches de fonctionnalité est appliqué ensuite.

### Pipeline d'intégration continue

À chaque push sur `main` ou `dev` et à chaque Pull Request, GitHub Actions (`.github/workflows/ci.yml`) :

1. installe Python 3.13 et les dépendances avec `uv sync --frozen` (cache activé) ;
2. vérifie le code avec Ruff ;
3. lance les tests Pytest avec la couverture, en environnement `test` ;
4. conserve les rapports de couverture comme artifact.

Le pipeline dure environ 30 secondes. Les secrets sont lus depuis les secrets du dépôt GitHub, jamais écrits dans le code.

**Déploiement :** l'API est déployée localement avec Uvicorn, ce qui est accepté par le sujet. Le workflow actuel automatise la validation (CI) mais ne déclenche pas de déploiement distant. La cible de déploiement envisagée est décrite dans les perspectives.

## Documentation du modèle

### Données d'entraînement

Les modèles ont été entraînés lors du projet précédent de la formation sur le jeu de données RH de Futurisys (1470 collaborateurs), après un travail de feature engineering (variables dérivées décrites plus haut). La cible indique si le collaborateur a quitté l'entreprise (environ une personne sur six dans ce jeu de données).

### Modèles et seuils

Deux modèles sont chargés en mémoire au démarrage depuis `models/` : une régression logistique et un CatBoost optimisé. Les seuils de décision ont été obtenus par optimisation selon trois objectifs RH (F1, F2, F0.5), ce qui donne les trois scénarios décrits plus haut.

### Performances par scénario

| Scénario | Modèle | Seuil | Rappel | Précision | Métrique optimisée |
|---|---|---|---|---|---|
| `equilibre` | Régression logistique | 0.62 | 0.596 | 0.538 | F1 |
| `prevention_max` | CatBoost         | 0.39 | 0.767 | 0.379 | F2 |
| `rdv_cibles` | Régression logistique | 0.78 | 0.383 | 0.643 | F0.5 |

Lecture : plus le seuil est bas, plus le modèle détecte de départs (rappel élevé) mais plus il génère de fausses alertes (précision faible). Le choix du scénario dépend donc de la stratégie RH.

## Maintenance du modèle

Protocole de mise à jour, à appliquer en cas de nouvelles données ou de baisse des performances :

1. mettre à jour le jeu de données et refaire le feature engineering ;
2. réentraîner les modèles et optimiser à nouveau les seuils ;
3. évaluer les performances et les comparer à la version actuelle ;
4. sauvegarder les nouveaux modèles au format Joblib dans `models/` ;
5. vérifier que les 45 colonnes et leur ordre n'ont pas changé (sinon adapter `FEATURE_COLUMNS` dans `ml.py` et `schemas.py`) ;
6. mettre à jour les seuils dans `SCENARIOS_RH` et ce README ;
7. lancer Ruff et l'ensemble des tests ;
8. créer une branche, ouvrir une Pull Request vers `dev`, puis de `dev` vers `main` ;
9. publier une nouvelle version avec un tag Git.

Fréquence recommandée : une revue des performances à chaque nouvel export de données RH, et au minimum une fois par an.

## Exploitation analytique

Les tables `prediction_requests` et `prediction_results` permettent de construire un tableau de bord de suivi pour les équipes RH. Indicateurs possibles :

- nombre de prédictions par scénario et dans le temps (grâce à `created_at`) ;
- probabilité moyenne d'attrition ;
- proportion de collaborateurs classés à risque ;
- répartition des résultats par poste ou département ;
- comparaison des décisions entre les trois seuils.

Ces tables peuvent être interrogées en SQL ou connectées à un outil de visualisation.

## Limites du projet

- La qualité des prédictions dépend de la qualité et de la représentativité du dataset.
- Les variables dérivées doivent être calculées par le client exactement comme pendant l'entraînement : l'API ne vérifie pas leur cohérence avec les variables brutes.
- Une probabilité d'attrition n'est pas une décision RH : elle doit être interprétée par un professionnel.
- L'authentification repose sur une clé API unique, sans gestion d'utilisateurs ni de rôles.
- Le déploiement n'est pas automatisé : le pipeline couvre l'intégration continue.
- La branche PostgreSQL du code n'est pas exécutée par les tests automatisés.
- Les clés étrangères ne sont pas contrôlées dans les tests SQLite (désactivées par défaut dans ce moteur).

## Perspectives vers une mise en production

Cette section décrit des évolutions possibles. **Elles ne sont pas réalisées dans la version actuelle.**

**Utilisabilité**
- Calculer les variables dérivées et l'encodage dans l'API : un RH enverrait les données brutes (poste, salaire, satisfaction) et non les 45 variables déjà calculées. Les médianes par échelon seraient stockées dans un fichier de référence versionné.
- Proposer une interface adaptée aux RH (formulaire ou import de fichier).

**Déploiement**
- Conteneuriser l'API (Dockerfile et docker-compose avec PostgreSQL).
- Héberger l'API et une base PostgreSQL gérée, avec sauvegardes, accessibles en HTTPS.
- Ajouter un job de déploiement automatique (CD) déclenché après fusion dans `main`.

**Sécurité**
- Authentification par utilisateur : clés API individuelles stockées sous forme hachée (empreintes), ou comptes avec mots de passe hachés, pour savoir qui a fait quoi.
- Définir la durée de conservation des données et les procédures RGPD.

**Exploitation**
- Migrations de base de données avec Alembic pour faire évoluer le schéma sans perte.
- Surveillance : journaux, alertes et suivi de la dérive du modèle.
- Tableau de bord de suivi des prédictions pour les équipes RH.