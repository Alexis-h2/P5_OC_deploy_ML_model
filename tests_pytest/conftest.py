# Configuration partagée des tests Pytest.
# Remplace la base PostgreSQL par une base SQLite temporaire en mémoire afin d'isoler chaque test et d'exécuter la CI/CD sans serveur PostgreSQL.

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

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
    """Crée les tables SQLite avant chaque test, injecte la session de test et nettoie après."""
    Base.metadata.create_all(bind=test_engine)

    def _get_test_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_test_db
    yield
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)