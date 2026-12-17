# Configuration de la connexion à la base de données via SQLAlchemy.
# Gère le moteur SQL (PostgreSQL en local/production, ou SQLite lors des tests), la session de travail et la classe de base des modèles ORM.

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings

# En environnement de test (ex: GitHub Actions avec ENVIRONMENT=test), on utilise une base SQLite en mémoire pour ne pas dépendre d'un serveur PostgreSQL
if settings.environment == "test":
    SQLALCHEMY_DATABASE_URL = "sqlite://"
    # StaticPool permet de partager la même base SQLite en mémoire entre les différents threads de FastAPI
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
else:
    # Récupération de l'URL de connexion depuis .env (ex: postgresql+psycopg://postgres:motdepasse@localhost:5432/futurisys_db)
    SQLALCHEMY_DATABASE_URL = settings.database_url_p5_ai_oc

    # Si on utilise SQLite, on ajoute un paramètre spécifique pour autoriser le multi-threading de FastAPI
    connect_args = (
        {"check_same_thread": False}
        if SQLALCHEMY_DATABASE_URL.startswith("sqlite")
        else {}
    )

    # Création du moteur SQLAlchemy qui gère le pool de connexions vers la base
    engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args=connect_args)

# Fabrique de sessions : chaque requête HTTP ouvrira sa propre session isolée, puis la refermera
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Classe parente dont hériteront toutes nos tables SQL (définies dans app/model_postgresql.py)
Base = declarative_base()


# Dépendance FastAPI : fournit une session de base de données à une route et garantit sa fermeture propre après la réponse
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()