# Point d'entrée principal de l'application web Futurisys.
# Ce fichier définit les quatre adresses (pages/points d'accès) disponibles pour les utilisateurs RH et les outils de supervision :
# - GET / : page d'accueil indiquant les liens utiles (documentation interactive, état du service, scénarios).
# - GET /health : vérification rapide confirmant que le service est bien démarré et opérationnel.
# - GET /scenarios : présentation des 3 stratégies RH configurées (modèles et seuils de décision associés).
# - POST /predict : réception des 45 informations d'un collaborateur et renvoi de son risque de départ selon le scénario RH choisi (accès sécurisé par clé API).

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

from fastapi import Depends, FastAPI, HTTPException, Query, Security, status
from fastapi.security import APIKeyHeader

from app.config import settings
from app.ml import SCENARIOS_RH, ScenarioKey, predict_attrition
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
        "scenarios": "/scenarios",
    }


@app.get("/health", tags=["Monitoring"])
def health_check() -> dict:
    """Vérifie l'état de santé de l'API."""
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.environment,
        "available_scenarios": list(SCENARIOS_RH.keys()),
    }


@app.get("/scenarios", tags=["Monitoring"])
def list_scenarios() -> dict:
    """Affiche les 3 scénarios RH configurés avec leur modèle et leur seuil de décision."""
    return SCENARIOS_RH


@app.post("/predict", response_model=PredictionResponse, tags=["Prédiction"])
def predict(
    employee: EmployeeFeatures,
    scenario: ScenarioKey = Query(
        default="equilibre",
        description=(
            "Scénario RH à appliquer : "
            "'equilibre' (Scénario A — Logistic Regression, seuil 62 %), "
            "'prevention_max' (Scénario B — CatBoost affiné, seuil 39 %) ou "
            "'rdv_cibles' (Scénario C — Logistic Regression, seuil 78 %)."
        ),
    ),
    _: str = Depends(verify_api_key),
) -> PredictionResponse:
    """Prédit le risque d'attrition pour un employé donné selon le scénario RH sélectionné."""
    result = predict_attrition(employee=employee, scenario=scenario)
    return PredictionResponse(**result)