# Projet 5 : Déployez un modèle de Machine Learning

API de prédiction du risque d'attrition (départ) des collaborateurs de l'entreprise fictive **Futurisys**, développée dans le cadre de la formation AI Engineer OpenClassrooms.

L'API reçoit les 45 caractéristiques d'un collaborateur et renvoie sa prédiction de départ (0 ou 1) avec la probabilité associée, selon une stratégie RH choisie. Chaque requête et chaque résultat sont enregistrés dans une base PostgreSQL pour assurer la traçabilité.

> Statut : projet en cours. Les sections marquées *(à compléter)* seront renseignées lors de l'étape de documentation.

## Sommaire

1. [Technologies](#technologies)
2. [Structure du projet](#structure-du-projet)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Lancer l'API](#lancer-lapi)
6. [Endpoints](#endpoints)
7. [Lancer les tests](#lancer-les-tests)
8. [Environnements](#environnements)
9. [Base de données](#base-de-données)
10. [Workflow Git et CI/CD](#workflow-git-et-cicd)
11. [Documentation du modèle](#documentation-du-modèle)

## Technologies

| Outil | Rôle |
|---|---|
| Python 3.13 | Langage |
| uv | Gestion de l'environnement et des dépendances (`pyproject.toml` + `uv.lock`) |
| FastAPI | API web |
| Pydantic | Validation des données d'entrée |
| SQLAlchemy | ORM pour la base de données |
| PostgreSQL | Base de données (développement et production) |
| SQLite (en mémoire) | Base de données des tests |
| CatBoost, scikit-learn | Modèles de Machine Learning |
| Pytest, pytest-cov | Tests et couverture |
| Ruff | Qualité et style du code |
| GitHub Actions | Intégration continue |

## Structure du projet

```
.
├── app/                    # Code de l'API
│   ├── main.py             # Endpoints FastAPI
│   ├── config.py           # Paramètres (environnement, clé API, chemins)
│   ├── database.py         # Connexion SQLAlchemy
│   ├── model_postgresql.py # Tables SQL (requêtes et résultats)
│   ├── schemas.py          # Schémas Pydantic (validation)
│   └── ml.py               # Chargement des modèles et prédiction
├── models/                 # Modèles entraînés (.joblib)
├── data/raw/               # Données brutes
├── scripts_postgreSQL/     # Scripts de création de la base (init_db.py)
├── tests_pytest/           # Tests automatiques
│   ├── conftest.py         # Fixtures partagées (base SQLite de test)
│   └── test_api.py
├── .github/workflows/      # Pipeline CI (ci.yml)
├── pyproject.toml          # Dépendances et configuration des outils
├── uv.lock                 # Versions exactes des dépendances
└── README.md
```

## Installation

Prérequis : [Git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/) et PostgreSQL (pour le mode développement).

```bash
# 1. Récupérer le projet
git clone <https://github.com/Alexis-h2/P5_OC_deploy_ML_model.git>
cd <P5_OC_deploy_ML_model>

# 2. Installer Python 3.13 et les dépendances à partir de uv.lock
uv sync
```

## Configuration

Créer un fichier `.env` à la racine du projet (ce fichier est ignoré par Git et ne doit **jamais** être publié) :

```env
ENVIRONMENT=dev
DATABASE_URL_P5_AI_OC=postgresql+psycopg://utilisateur:motdepasse@localhost:5432/futurisys_db
API_KEY_P5_AI_OC=une-cle-secrete
```

| Variable | Rôle |
|---|---|
| `ENVIRONMENT` | `dev`, `test` ou `prod` |
| `DATABASE_URL_P5_AI_OC` | URL de connexion à PostgreSQL |
| `API_KEY_P5_AI_OC` | Clé attendue dans l'en-tête `X-API-Key` |

## Lancer l'API

Créer d'abord les tables dans PostgreSQL (script dans `scripts_postgreSQL/`), puis :

```bash
uv run uvicorn app.main:app --reload
```

- API : http://127.0.0.1:8000
- Documentation interactive (Swagger) : http://127.0.0.1:8000/docs

## Endpoints

| Méthode | Route | Description | Clé API |
|---|---|---|---|
| GET | `/` | Page d'accueil avec les liens utiles | Non |
| GET | `/health` | Vérifie que le service fonctionne | Non |
| GET | `/scenarios` | Liste les 3 stratégies RH (modèle et seuil) | Non |
| POST | `/predict?scenario=...` | Prédit le risque de départ et l'enregistre en base | Oui |

Scénarios disponibles : `equilibre` (par défaut), `prevention_max`, `rdv_cibles`.

L'authentification se fait avec l'en-tête HTTP `X-API-Key`. Un exemple complet de requête est disponible dans Swagger (`/docs`). *(exemples à compléter)*

## Lancer les tests

Les tests utilisent une base SQLite en mémoire : aucun serveur PostgreSQL n'est nécessaire.

Sous PowerShell (Windows) :

```powershell
$env:ENVIRONMENT="test"
uv run pytest tests_pytest --cov=app --cov-report=term-missing
Remove-Item Env:ENVIRONMENT
```

Sous Linux / macOS :

```bash
ENVIRONMENT=test uv run pytest tests_pytest --cov=app --cov-report=term-missing
```

Vérification de la qualité du code :

```bash
uv run ruff check .
```

Dans `app/database.py`, les lignes de connexion PostgreSQL et la fonction `get_db` ne sont pas couvertes par les tests : c'est volontaire, car les tests les remplacent par une base SQLite.

## Environnements

| | **test** | **dev** | **prod** |
|---|---|---|---|
| Où | CI GitHub et tests locaux | Poste du développeur | Serveur de déploiement *(à définir)* |
| `ENVIRONMENT` | `test` | `dev` | `prod` |
| Base de données | SQLite en mémoire | PostgreSQL local | PostgreSQL de production |
| Configuration | Variables du workflow | Fichier `.env` | Secrets de la plateforme |

## Base de données

Deux tables enregistrent tous les échanges avec le modèle :

- `prediction_requests` : les données envoyées à l'API (entrées) ;
- `prediction_results` : la prédiction renvoyée (sortie), liée à la requête par `request_id`.

*(schéma UML et instructions d'insertion du dataset à compléter)*

## Workflow Git et CI/CD

- `main` : version stable, protégée. Les modifications y arrivent uniquement par Pull Request.
- `dev` : branche d'intégration.
- `feature/...`, `fix/...`, `docs/...`, `test/...` : une branche par tâche, créée depuis `dev`.

Les règles complètes (nommage, commits, Pull Requests, style de code) sont dans [CONTRIBUTING.md](CONTRIBUTING.md).

À chaque push et à chaque Pull Request, GitHub Actions (`.github/workflows/ci.yml`) :

1. installe Python 3.13 et les dépendances avec `uv` ;
2. vérifie le code avec Ruff ;
3. lance les tests Pytest avec la couverture.

Les premières étapes de mise en place du projet ont été réalisées directement sur `dev`. Le travail par branches de fonctionnalité est appliqué à partir de l'étape des tests.

## Documentation du modèle

*(à compléter : données d'entraînement, performances par scénario, justification des seuils, limites, protocole de mise à jour du modèle)*