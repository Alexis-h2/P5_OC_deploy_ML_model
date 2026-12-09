from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Futurisys Attrition API"
    environment: str = "dev"  # dev, test, prod
    database_url_p5_ai_oc: str = "postgresql://postgres:postgres@localhost:5432/futurisys_db"
    api_key_p5_ai_oc: str = "dev-secret-key"
    model_path: str = "models/catboost_attrition.joblib"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()