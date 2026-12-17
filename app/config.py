# Paramètres internes du programme (fichiers app), chemin de la database, chemins des modèles, clé API (si pas .env ou en ligne /secrets), nom de l'application,
# environnement (dev/test/prod) et modèle par défaut (catboost/logreg)

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Futurisys Attrition API"
    environment: str = "dev"  # dev, test, prod
    database_url_p5_ai_oc: str = "postgresql+psycopg://postgres:postgres@localhost:5432/futurisys_db"
    api_key_p5_ai_oc: str = "dev-secret-key"
    default_model: str = "catboost"
    catboost_model_path: str = "models/catboost_attrition_optimisé.joblib"
    logreg_model_path: str = "models/logistic_regression_attrition_optimisé.joblib"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()