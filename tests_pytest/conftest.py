# Configuration partagée des tests Pytest.
# Remplace la base PostgreSQL par une base SQLite temporaire en mémoire afin d'isoler chaque test et d'exécuter la CI/CD sans serveur PostgreSQL.

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.model_postgresql
from app.database import Base, get_db
from app.main import app

SQLALCHEMY_TEST_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(autouse=True)
def override_db_dependency():
    """Isole la base de données de chaque test.

    - autouse=True : cette fixture s'exécute automatiquement pour TOUS les tests,
      sans qu'ils aient besoin de la demander dans leurs paramètres.
    - scope par défaut ("function") : elle est rejouée avant chaque test, donc
      chaque test repart d'une base vierge.
    """
    # --- SETUP (avant le test) ---
    # Crée toutes les tables déclarées dans app/model_postgresql.py
    # (Base.metadata connaît tous les modèles importés).
    Base.metadata.create_all(bind=test_engine)

    def _get_test_db():
        """Version de get_db pour les tests : ouvre une session sur test_engine."""
        db = TestingSessionLocal()
        try:
            yield db  # la route FastAPI reçoit cette session
        finally:
            db.close()  # fermeture garantie, même en cas d'erreur

    # Dit à FastAPI : "partout où une route utilise Depends(get_db),
    # utilise _get_test_db à la place". L'API écrit alors dans la base de test.
    app.dependency_overrides[get_db] = _get_test_db

    yield  # <-- le test s'exécute ici

    # --- TEARDOWN (après le test) ---
    # Retire le remplacement de get_db pour ne pas "polluer" les tests suivants.
    app.dependency_overrides.clear()
    # Supprime toutes les tables : le prochain test repartira de zéro.
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def db_session(override_db_dependency):
    """Fournit au test une session SQLite pour relire ce que l'API a écrit.

    - Pas d'autouse : seuls les tests qui la demandent (ex: test_predict_persists...)
      l'utilisent, en l'ajoutant dans leurs paramètres.
    - Elle dépend de override_db_dependency : pytest garantit donc que les tables
      existent AVANT d'ouvrir la session, et que la session est fermée AVANT
      le drop_all (les fixtures sont démontées dans l'ordre inverse).
    - Elle utilise TestingSessionLocal, donc test_engine : la même base que l'API.
    """
    with TestingSessionLocal() as session:
        yield session  # le test reçoit la session ; fermée automatiquement ensuite
