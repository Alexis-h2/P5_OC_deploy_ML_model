# Il expose :
# GET /health : vérifie que l'API est en ligne et quel environnement est actif (dev, test, prod).
# POST /predict : envoie les 45 caractéristiques d'un employé pour obtenir en retour sa probabilité de départ (0 ou 1)
# protégée par la clé secrète API-Key (vérifiée via settings.api_key_p5_ai_oc), avec un paramètre model_name permettant de tester aussi bien catboost que logreg.
# Get / : page d'accueil orientant vers la documentation Swagger + health check. dit à FastAPI si demande d'adresse / en méthode HTTP, exécute root() et renvoie le dictionnaire Python converti en JSON

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Security, status
from fastapi.security import APIKeyHeader

from app.config import settings
from app.ml import predict_attrition
from app.schemas import EmployeeFeatures, PredictionResponse

app = FastAPI(
    title=settings.app_name,
    description="API de prédiction du risque d'attrition des collaborateurs Futurisys.",
    version="1.0.0",
)

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def verify_api_key(api_key: str | None = Security(api_key_header)) -> str:
    """Vérifie que l'en-tête X-API-Key correspond à la clé configurée."""
    if not api_key or api_key != settings.api_key_p5_ai_oc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clé API invalide ou manquante dans l'en-tête X-API-Key.",
        )
    return api_key

@app.get("/", tags=["Monitoring"])
def root() -> dict:
    """Message d'accueil orientant vers la documentation Swagger."""
    return {
        "message": f"Bienvenue sur {settings.app_name}",
        "documentation": "/docs",
        "health": "/health",
    }

@app.get("/health", tags=["Monitoring"])
def health_check() -> dict:
    """Vérifie l'état de santé de l'API."""
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.environment,
        "available_models": ["catboost", "logreg"],
    }


@app.post("/predict", response_model=PredictionResponse, tags=["Prédiction"])
def predict(
    employee: EmployeeFeatures,
    model_name: Literal["catboost", "logreg"] = Query(
        default="catboost",
        description="Modèle à utiliser : 'catboost' (défaut) ou 'logreg'",
    ),
    _: str = Depends(verify_api_key),
) -> PredictionResponse:
    """Prédit le risque d'attrition pour un employé donné."""
    result = predict_attrition(employee=employee, model_name=model_name)
    return PredictionResponse(**result)