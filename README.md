# Projet 5 : Déployez un modèle de Machine Learning

API de prédiction du risque d'attrition (départ) des collaborateurs de l'entreprise fictive **Futurisys**, développée dans le cadre de la formation AI Engineer OpenClassrooms.

L'API reçoit les 45 caractéristiques d'un collaborateur et renvoie sa prédiction de départ (0 ou 1) avec la probabilité associée, selon une stratégie RH choisie (3 scénarios). Chaque requête et chaque résultat sont enregistrés dans une base PostgreSQL pour assurer la traçabilité complète des échanges avec le modèle.

## Sommaire

1. [Technologies](#technologies)
2. [Structure du projet](#structure-du-projet)
3. [Installation](#installation)
4. [Configuration et sécurité](#configuration-et-sécurité)
5. [Base de données PostgreSQL](#base-de-données-postgresql)
6. [Lancer l'API](#lancer-lapi)
7. [Endpoints et exemple d'appel](#endpoints-et-exemple-dappel)
8. [Traitement et stockage des données](#traitement-et-stockage-des-données)
9. [Tests et couverture](#tests-et-couverture)
10. [Environnements](#environnements)
11. [Workflow Git et CI](#workflow-git-et-ci)
12. [Documentation du modèle](#documentation-du-modèle)
13. [Maintenance du modèle](#maintenance-du-modèle)
14. [Exploitation analytique](#exploitation-analytique)
15. [Limites du projet](#limites-du-projet)

## Technologies

| Outil | Rôle |
|---|---|
| Python 3.13 | Langage |
| uv | Gestion de l'environnement et des dépendances (`pyproject.toml` + `uv.lock`) |
| FastAPI | API web et documentation Swagger/OpenAPI intégrée |
| Pydantic | Validation des données d'entrée |
| SQLAlchemy | ORM pour la base de données |
| PostgreSQL | Base de données (développement et production) |
| SQLite (en mémoire) | Base de données des tests automatisés |
| CatBoost, scikit-learn | Modèles de Machine Learning |
| Pytest, pytest-cov | Tests et couverture |
| Ruff | Qualité et style du code |
| GitHub Actions | Intégration continue |

**Pourquoi `pyproject.toml` + `uv.lock` plutôt qu'un `requirements.txt` ?** Le fichier `pyproject.toml` déclare les dépendances et la configuration des outils. Le fichier `uv.lock` fige les versions exactes, ce qui rend l'installation reproductible sur toutes les machines et dans la CI.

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
    ├── scripts_postgreSQL/       # Script de création de la base (init_db.py)
    ├── tests_pytest/             # Tests automatiques
    │   ├── conftest.py           # Fixtures partagées (base SQLite de test)
    │   ├── test_api.py           # Tests fonctionnels (cas nominaux, persistance)
    │   ├── test_api_erreurs.py   # Tests d'erreurs et de cas limites
    │   └── test_unitaires.py     # Tests unitaires (ml.py, database.py)
    ├── .github/workflows/        # Pipeline CI (ci.yml)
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

## Configuration et sécurité

Créer un fichier `.env` à la racine du projet. Ce fichier est ignoré par Git et ne doit **jamais** être publié.

    ENVIRONMENT=dev
    DATABASE_URL_P5_AI_OC=postgresql+psycopg://utilisateur:motdepasse@localhost:5432/futurisys_db
    API_KEY_P5_AI_OC=une-cle-secrete-longue-et-unique

| Variable | Rôle |
|---|---|
| `ENVIRONMENT` | `dev`, `test` ou `prod` |
| `DATABASE_URL_P5_AI_OC` | URL de connexion à PostgreSQL |
| `API_KEY_P5_AI_OC` | Clé attendue dans l'en-tête `X-API-Key` |

Les chemins des modèles (`CATBOOST_MODEL_PATH`, `LOGREG_MODEL_PATH`) ont une valeur par défaut dans `app/config.py` et peuvent être surchargés dans le `.env`.

### Authentification et bonnes pratiques de sécurité

- L'endpoint `/predict` est protégé par une **clé API** transmise dans l'en-tête HTTP `X-API-Key`. Sans clé, ou avec une clé incorrecte, l'API répond `401`.
- Il n'y a pas de gestion d'utilisateurs ni de mots de passe dans l'API : aucun hachage de mot de passe n'est donc nécessaire.
- Les secrets (clé API, URL de base de données) sont stockés dans le fichier `.env` en local, et dans les secrets GitHub (*Settings → Secrets and variables → Actions*) pour la CI.
- Le fichier `.env` est dans le `.gitignore`. Les valeurs par défaut de `config.py` servent uniquement au développement local : en production, utiliser une clé et un mot de passe différents.
- Recommandé : utiliser un utilisateur PostgreSQL dédié à l'API, avec des droits limités, plutôt que l'utilisateur `postgres`.

## Base de données PostgreSQL

### Tables

| Table | Rôle |
|---|---|
| `employees` | Dataset initial des collaborateurs (1470 lignes), chargé depuis `data/df_attrition_final.csv` |
| `prediction_requests` | Données d'entrée envoyées à l'API (scénario, date, 45 variables) |
| `prediction_results` | Résultat du modèle (modèle utilisé, seuil, prédiction, probabilité), lié à la requête par `request_id` |

### Schéma

```mermaid
erDiagram
    EMPLOYEES {
        integer id PK
    }
    PREDICTION_REQUESTS {
        integer id PK
        datetime created_at
        string scenario
    }
    PREDICTION_RESULTS {
        integer id PK
        integer request_id FK
        string scenario_label
        string model_used
        float threshold_applied
        integer prediction
        string attrition_label
        float probability_attrition
    }
    PREDICTION_REQUESTS ||--o| PREDICTION_RESULTS : "possède"
```

Le schéma simplifié ci-dessus omet les colonnes de variables (45 par table d'entrée). La table `employees` est indépendante : elle sert de jeu de données de référence.

### Création de la base et insertion du dataset

1. Créer une base vide nommée `futurisys_db` dans PostgreSQL (avec pgAdmin ou `psql`).
2. Renseigner `DATABASE_URL_P5_AI_OC` dans le `.env`.
3. Lancer le script d'initialisation depuis la racine du projet, avec `ENVIRONMENT=dev` (ne pas utiliser `test`, qui cible SQLite en mémoire) :

        uv run python -m scripts_postgreSQL.init_db

Le script :

- crée les 3 tables si elles n'existent pas ;
- importe le CSV dans `employees` ;
- peut être relancé sans danger : si `employees` contient déjà des lignes, l'import est ignoré, donc sans doublons ;
- annule l'import (`rollback`) en cas d'erreur.

### Vérifier la traçabilité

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

Dans Swagger (`/docs`) : cliquer sur `POST /predict`, puis **Try it out**, renseigner l'en-tête `X-API-Key` et le corps de requête (un exemple est pré-rempli), puis **Execute**.

Avec curl (le corps complet comporte 45 champs, voir l'exemple pré-rempli dans Swagger) :

    curl -X POST "http://127.0.0.1:8000/predict?scenario=equilibre" \
      -H "X-API-Key: une-cle-secrete-longue-et-unique" \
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

La validation est faite par Pydantic (`app/schemas.py`) : types, bornes (par exemple `age` entre 18 et 75, satisfactions entre 1 et 4, indicateurs 0 ou 1) et champs obligatoires. Les champs inconnus sont refusés (`extra="forbid"`).

Les 45 variables doivent être fournies **déjà calculées**, y compris les variables dérivées :

- `ratio_salaire_median_echelon` = revenu mensuel / médiane du revenu de l'échelon hiérarchique ;
- `stabilite_manageriale` = années sous le responsable actuel / (années dans le poste actuel + 1) ;
- `usure_heures_sup` = heures supplémentaires (0 ou 1) × (5 − satisfaction équilibre pro/perso) ;
- `ratio_heures_sup_salaire` = heures supplémentaires (0 ou 1) / log(1 + revenu mensuel) ;
- `poste_a_risque` = 1 si le poste fait partie des 5 postes les plus exposés (Représentant Commercial, Consultant, Ressources Humaines, Cadre Commercial, Assistant de Direction), sinon 0 ;
- `pression_trajet` = déplacements fréquents (0 ou 1) × distance domicile-travail ;
- `sans_pee` = 1 si aucune participation au PEE, sinon 0 ;
- `nb_insatisfactions` = nombre de notes de satisfaction inférieures ou égales à 2 (de 0 à 4).

## Traitement et stockage des données

Parcours d'une requête `POST /predict` :

1. Le client envoie les 45 variables et la clé `X-API-Key`.
2. FastAPI vérifie la clé API (sinon 401).
3. Pydantic valide les données (sinon 422).
4. Les données sont transformées en DataFrame, avec les colonnes dans l'ordre exact de l'entraînement.
5. Le modèle et le seuil du scénario choisi sont appliqués.
6. La requête est enregistrée dans `prediction_requests`, puis le résultat dans `prediction_results` (lié par `request_id`).
7. La transaction est validée (`commit`) et la réponse JSON est renvoyée.

Remarque : la prédiction est calculée avant l'écriture en base, puis les deux sont enregistrées dans la même transaction. Si l'enregistrement échoue, l'API renvoie une erreur et rien n'est conservé.

## Tests et couverture

Les tests utilisent une base SQLite en mémoire : aucun serveur PostgreSQL n'est nécessaire. Une fixture (`conftest.py`) crée des tables vierges avant chaque test et les supprime après, pour garantir l'isolation et la reproductibilité.

### Contenu de la suite (58 tests)

| Fichier | Type | Contenu |
|---|---|---|
| `test_api.py` | Fonctionnel | Endpoints, authentification, prédiction sur les 3 scénarios, persistance en base |
| `test_api_erreurs.py` | Fonctionnel | Champ manquant, champ inconnu, valeurs hors bornes, valeurs limites, mauvais type, scénario inconnu, mauvaise clé API, aucune écriture en base si requête refusée, cohérence entre `schemas.py` et `ml.py`, reproductibilité |
| `test_unitaires.py` | Unitaire | `predict_attrition` (seuils avec un faux modèle, ordre des 45 colonnes, arrondi, scénario inconnu) et `get_db` (session fournie puis fermée) |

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
| Où | CI GitHub et tests locaux | Poste du développeur | Serveur de déploiement (non automatisé) |
| `ENVIRONMENT` | `test` | `dev` | `prod` |
| Base de données | SQLite en mémoire | PostgreSQL local | PostgreSQL de production |
| Configuration | Variables du workflow | Fichier `.env` | Variables d'environnement ou secrets de la plateforme |

Ne pas confondre la branche Git `dev` et l'environnement `dev` : l'une est un nom dans Git, l'autre un lieu d'exécution de l'application.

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

**Déploiement :** l'API est déployée localement avec Uvicorn. Le workflow actuel automatise la validation (CI) mais ne déclenche pas de déploiement distant.

## Documentation du modèle

### Données d'entraînement

Les modèles ont été entraînés lors du projet précédent de la formation sur le jeu de données RH de Futurisys (1470 collaborateurs), après un travail de feature engineering (variables dérivées décrites plus haut). La cible indique si le collaborateur a quitté l'entreprise.

### Modèles et seuils

Deux modèles sont chargés en mémoire au démarrage depuis `models/` : une régression logistique et un CatBoost optimisé. Les seuils de décision ont été obtenus par optimisation selon trois objectifs RH (F1, F2, F0.5), ce qui donne les trois scénarios décrits plus haut.

### Performances (à compléter avec les résultats du notebook d'entraînement)

| Scénario | Modèle                    | Seuil | Rappel | Précision | Scénario |
|----------|---------------------------|-------|--------|--------|----------|
| `equilibre` | Régression logistique  | 0.62 | 0.596 | 0.538 | F1
| `prevention_max` | CatBoost          | 0.39 | 0.767 | 0.379 | F2
| `rdv_cibles` | Régression logistique | 0.78 | 0.383 | 0.643 | F0.5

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