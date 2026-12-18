# Tests d'intégrité de la base de données (SQLite en mémoire pendant les tests).
# Ils vérifient que la base protège la cohérence des données :
# - rollback : si l'enregistrement du résultat échoue, la requête n'est pas conservée ;
# - contrainte UNIQUE : une requête ne peut avoir qu'un seul résultat ;
# - contrainte NOT NULL : une requête incomplète est refusée.

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

import httpx
import pytest
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.main import app
from app.model_postgresql import PredictionRequest, PredictionResult
from app.schemas import EmployeeFeatures


def get_payload() -> dict:
    """Reprend l'exemple de schemas.py : un employé valide, sans le recopier ici."""
    return dict(EmployeeFeatures.model_config["json_schema_extra"]["example"])


def get_headers() -> dict:
    return {"X-API-Key": settings.api_key_p5_ai_oc}


def get_client_sans_exception() -> httpx.AsyncClient:
    """Client de test qui renvoie un code 500 au lieu de relancer l'exception de l'API."""
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://testserver",
    )


def get_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    )


@pytest.mark.anyio
async def test_rollback_si_enregistrement_du_resultat_echoue(monkeypatch, db_session):
    """Si l'insertion du résultat échoue, la requête déjà envoyée (flush) est annulée."""

    def resultat_en_panne(*args, **kwargs):
        raise RuntimeError("Panne simulée lors de l'enregistrement du résultat")

    # On remplace PredictionResult, uniquement dans app.main et uniquement pour ce test.
    # La première insertion (PredictionRequest + flush) a donc lieu, la seconde échoue.
    monkeypatch.setattr("app.main.PredictionResult", resultat_en_panne)

    async with get_client_sans_exception() as client:
        response = await client.post(
            "/predict?scenario=equilibre",
            json=get_payload(),
            headers=get_headers(),
        )

    assert response.status_code == 500
    # Aucune requête orpheline : la transaction a été annulée en entier
    assert db_session.query(PredictionRequest).count() == 0
    assert db_session.query(PredictionResult).count() == 0


@pytest.mark.anyio
async def test_requete_refusee_par_la_validation_nenregistre_rien(db_session):
    """Une donnée invalide (422) ne laisse aucune trace dans les tables."""
    payload = get_payload()
    payload["age"] = 5  # hors bornes (minimum 18)

    async with get_client() as client:
        response = await client.post(
            "/predict?scenario=equilibre",
            json=payload,
            headers=get_headers(),
        )

    assert response.status_code == 422
    assert db_session.query(PredictionRequest).count() == 0
    assert db_session.query(PredictionResult).count() == 0


@pytest.mark.anyio
async def test_un_seul_resultat_par_requete(db_session):
    """La contrainte UNIQUE sur request_id interdit un second résultat pour une requête."""
    async with get_client() as client:
        response = await client.post(
            "/predict?scenario=equilibre",
            json=get_payload(),
            headers=get_headers(),
        )
    assert response.status_code == 200

    requete = db_session.query(PredictionRequest).one()

    doublon = PredictionResult(
        request_id=requete.id,
        scenario_label="doublon",
        model_used="logreg",
        threshold_applied=0.5,
        prediction=0,
        attrition_label="Non",
        probability_attrition=0.1,
    )
    db_session.add(doublon)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Le résultat d'origine est toujours le seul présent
    assert db_session.query(PredictionResult).count() == 1


def test_requete_incomplete_refusee_par_la_base(db_session):
    """La contrainte NOT NULL empêche d'enregistrer une requête sans ses données."""
    db_session.add(PredictionRequest(scenario="equilibre"))  # age, revenu... manquants
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    assert db_session.query(PredictionRequest).count() == 0