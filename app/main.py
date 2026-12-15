# Point d'entrée principal de l'application web Futurisys.
# Ce fichier définit les quatre adresses (pages/points d'accès) disponibles pour les utilisateurs RH et les outils de supervision :
# - GET / : page d'accueil indiquant les liens utiles (documentation interactive, état du service, scénarios).
# - GET /health : vérification rapide confirmant que le service est bien démarré et opérationnel.
# - GET /scenarios : présentation des 3 stratégies RH configurées (modèles et seuils de décision associés).
# - POST /predict : réception des 45 informations d'un collaborateur et renvoi de son risque de départ selon le scénario RH choisi (accès sécurisé par clé API).

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

from fastapi import Depends, FastAPI, HTTPException, Query, Security, status
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, engine, get_db
from app.ml import SCENARIOS_RH, ScenarioKey, predict_attrition
from app.model_postgresql import PredictionRequest, PredictionResult
from app.schemas import EmployeeFeatures, PredictionResponse

# Garantit que les tables SQL existent dès le chargement de l'application (utile pour la CI/CD et les tests)
Base.metadata.create_all(bind=engine)

# Mapping entre les noms exacts des colonnes SQL (avec accents/espaces/%) et les attributs Python de PredictionRequest
COLUMN_TO_ATTR = {
    col.name: attr_name
    for attr_name, col in PredictionRequest.__mapper__.columns.items()
    if attr_name not in {"id", "created_at", "scenario"}
}

app = FastAPI(
    title=settings.app_name,
    description="API de prédiction du risque d'attrition des collaborateurs Futurisys.",
    version="1.0.0",
)

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def verify_api_key(api_key: str | None = Security(api_key_header)) -> str:
    """Vérifie la clé API fournie dans l'en-tête HTTP X-API-Key."""
    if not api_key or api_key != settings.api_key_p5_ai_oc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Clé API invalide ou manquante.",
        )
    return api_key


@app.get("/")
def root() -> dict[str, str]:
    """Page d'accueil de l'API."""
    return {
        "message": "Bienvenue sur l'API de prédiction d'attrition Futurisys.",
        "documentation": "/docs",
        "health": "/health",
        "scenarios": "/scenarios",
    }


@app.get("/health")
def health_check() -> dict[str, str]:
    """Vérifie que le service est opérationnel."""
    return {"status": "ok", "environment": settings.environment}


@app.get("/scenarios")
def list_scenarios() -> dict[str, dict[str, str | float]]:
    """Retourne les 3 scénarios RH configurés avec leur modèle et leur seuil de décision."""
    return SCENARIOS_RH


@app.post("/predict", response_model=PredictionResponse)
def predict(
    employee: EmployeeFeatures,
    scenario: ScenarioKey = Query(
        default="equilibre",
        description="Stratégie RH à appliquer (equilibre, prevention_max, rdv_cibles).",
    ),
    _api_key: str = Depends(verify_api_key),
    db: Session = Depends(get_db),
) -> PredictionResponse:
    """Prédit le risque de départ d'un collaborateur et enregistre la requête et le résultat en base."""
    payload = employee.model_dump(by_alias=True)
    result = predict_attrition(employee, scenario=scenario)

    # Enregistrement des données d'entrée dans prediction_requests
    request_kwargs = {
        attr_name: payload[col_name]
        for col_name, attr_name in COLUMN_TO_ATTR.items()
        if col_name in payload
    }
    db_request = PredictionRequest(scenario=scenario, **request_kwargs)
    db.add(db_request)
    db.flush()

    # Enregistrement du résultat de prédiction dans prediction_results
    db_result = PredictionResult(
        request_id=db_request.id,
        scenario_label=result["scenario_label"],
        model_used=result["model_used"],
        threshold_applied=result["threshold_applied"],
        prediction=result["prediction"],
        attrition_label=result["attrition_label"],
        probability_attrition=result["probability_attrition"],
    )
    db.add(db_result)
    db.commit()

    return PredictionResponse(**result)