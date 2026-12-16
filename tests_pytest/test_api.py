# Tests unitaires pour l'API FastAPI de Futurisys. Utilise pytest et httpx (ASGITransport) pour simuler des requêtes HTTP vers les endpoints de l'API.
# Vérifie les endpoints GET /, /health, /scenarios et POST /predict, ainsi que la gestion de l'authentification via la clé API (200 pour succès, 401 pour non autorisé).
# test_predict_persists_request_and_result_in_db : vérifie que les appels à POST /predict enregistrent bien la requête et le résultat dans la base SQLite de test (via la fixture db_session définie dans conftest.py).
# -> grâce à autouse=True de conftest.py, la base SQLite est vidée avant ce dernier test, donc len(saved_requests) vaut exactement 1 (et pas 4)

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

import httpx
import pytest

from app.config import settings
from app.main import app
from app.model_postgresql import PredictionRequest, PredictionResult


def get_async_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    )


@pytest.mark.anyio
async def test_health_check():
    async with get_async_client() as client:
        response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.anyio
async def test_list_scenarios():
    async with get_async_client() as client:
        response = await client.get("/scenarios")
    assert response.status_code == 200
    data = response.json()
    assert "equilibre" in data
    assert "prevention_max" in data
    assert "rdv_cibles" in data


@pytest.mark.anyio
async def test_predict_unauthorized_without_key():
    async with get_async_client() as client:
        response = await client.post("/predict", json={})
    assert response.status_code == 401


@pytest.mark.anyio
async def test_root_endpoint():
    async with get_async_client() as client:
        response = await client.get("/")
    assert response.status_code == 200


@pytest.mark.anyio
@pytest.mark.parametrize("scenario", ["equilibre", "prevention_max", "rdv_cibles"])
async def test_predict_valid_employee(scenario: str):
    payload = {
        "age": 35,
        "revenu_mensuel": 4500,
        "nombre_experiences_precedentes": 2,
        "annee_experience_totale": 10,
        "annees_dans_le_poste_actuel": 4,
        "satisfaction_employee_environnement": 3,
        "note_evaluation_precedente": 3,
        "satisfaction_employee_nature_travail": 4,
        "satisfaction_employee_equipe": 3,
        "satisfaction_employee_equilibre_pro_perso": 3,
        "note_evaluation_actuelle": 3,
        "heure_supplementaires": 0,
        "augmentation_salaire_precedente_(%)": 12.0,
        "nombre_participation_pee": 1,
        "nb_formations_suivies": 2,
        "distance_domicile_travail": 8,
        "niveau_education": 3,
        "frequence_deplacement": 1,
        "annees_depuis_la_derniere_promotion": 1,
        "annees_sous_responsable_actuel": 3,
        "ratio_salaire_median_echelon": 1.05,
        "stabilite_manageriale": 0.75,
        "usure_heures_sup": 0.0,
        "ratio_heures_sup_salaire": 0.0,
        "poste_a_risque": 0,
        "pression_trajet": 8.0,
        "sans_pee": 0,
        "nb_insatisfactions": 0,
        "statut_marital_Divorcé(e)": 0,
        "statut_marital_Marié(e)": 1,
        "departement_Consulting": 1,
        "departement_Ressources Humaines": 0,
        "poste_Cadre Commercial": 0,
        "poste_Consultant": 1,
        "poste_Directeur Technique": 0,
        "poste_Manager": 0,
        "poste_Représentant Commercial": 0,
        "poste_Ressources Humaines": 0,
        "poste_Senior Manager": 0,
        "poste_Tech Lead": 0,
        "domaine_etude_Entrepreunariat": 0,
        "domaine_etude_Infra & Cloud": 1,
        "domaine_etude_Marketing": 0,
        "domaine_etude_Ressources Humaines": 0,
        "domaine_etude_Transformation Digitale": 0,
    }
    headers = {"X-API-Key": settings.api_key_p5_ai_oc}
    async with get_async_client() as client:
        response = await client.post(
            f"/predict?scenario={scenario}",
            json=payload,
            headers=headers,
        )
    assert response.status_code == 200
    data = response.json()
    assert data["scenario"] == scenario
    assert data["prediction"] in [0, 1]
    assert 0.0 <= data["probability_attrition"] <= 1.0

@pytest.mark.anyio
async def test_predict_persists_request_and_result_in_db(db_session):
    """Vérifie qu'un appel POST /predict enregistre bien la requête et le résultat en base."""
    payload = {
        "age": 35,
        "revenu_mensuel": 4500,
        "nombre_experiences_precedentes": 2,
        "annee_experience_totale": 10,
        "annees_dans_le_poste_actuel": 4,
        "satisfaction_employee_environnement": 3,
        "note_evaluation_precedente": 3,
        "satisfaction_employee_nature_travail": 4,
        "satisfaction_employee_equipe": 3,
        "satisfaction_employee_equilibre_pro_perso": 3,
        "note_evaluation_actuelle": 3,
        "heure_supplementaires": 0,
        "augmentation_salaire_precedente_(%)": 12.0,
        "nombre_participation_pee": 1,
        "nb_formations_suivies": 2,
        "distance_domicile_travail": 8,
        "niveau_education": 3,
        "frequence_deplacement": 1,
        "annees_depuis_la_derniere_promotion": 1,
        "annees_sous_responsable_actuel": 3,
        "ratio_salaire_median_echelon": 1.05,
        "stabilite_manageriale": 0.75,
        "usure_heures_sup": 0.0,
        "ratio_heures_sup_salaire": 0.0,
        "poste_a_risque": 0,
        "pression_trajet": 8.0,
        "sans_pee": 0,
        "nb_insatisfactions": 0,
        "statut_marital_Divorcé(e)": 0,
        "statut_marital_Marié(e)": 1,
        "departement_Consulting": 1,
        "departement_Ressources Humaines": 0,
        "poste_Cadre Commercial": 0,
        "poste_Consultant": 1,
        "poste_Directeur Technique": 0,
        "poste_Manager": 0,
        "poste_Représentant Commercial": 0,
        "poste_Ressources Humaines": 0,
        "poste_Senior Manager": 0,
        "poste_Tech Lead": 0,
        "domaine_etude_Entrepreunariat": 0,
        "domaine_etude_Infra & Cloud": 1,
        "domaine_etude_Marketing": 0,
        "domaine_etude_Ressources Humaines": 0,
        "domaine_etude_Transformation Digitale": 0,
    }
    headers = {"X-API-Key": settings.api_key_p5_ai_oc}

    async with get_async_client() as client:
        response = await client.post(
            "/predict?scenario=equilibre",
            json=payload,
            headers=headers,
        )

    assert response.status_code == 200
    body = response.json()

    # Lecture via la session de test (même base que l'API) pour vérifier l'écriture réelle

    saved_requests = db_session.query(PredictionRequest).all()
    saved_results = db_session.query(PredictionResult).all()

    assert len(saved_requests) == 1 # len(saved_requests) == 1-> prouve que conftest.py repart bien d'une table vierge à chaque test
    assert len(saved_results) == 1

    req = saved_requests[0]
    res = saved_results[0]

    assert req.age == 35
    assert req.revenu_mensuel == 4500.0
    assert res.request_id == req.id
    assert res.prediction in (0, 1)
    assert res.probability_attrition == pytest.approx(body["probability_attrition"])

        