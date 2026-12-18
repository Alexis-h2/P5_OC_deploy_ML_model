# Tests des cas d'erreur et des cas limites de l'API Futurisys (étape 5 du projet).
# Vérifie : les erreurs de validation (422), l'authentification (401), le scénario inconnu,
# les bornes acceptées/refusées, l'absence d'écriture en base quand la requête est invalide,
# la logique des seuils de decision (ml.py, avec un faux modèle), la cohérence schemas.py / ml.py
# et la reproductibilité des prédictions.

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

import httpx
import pytest

from app.config import settings
from app.main import app
from app.ml import FEATURE_COLUMNS, SCENARIOS_RH, models_registry, predict_attrition
from app.model_postgresql import PredictionRequest
from app.schemas import EmployeeFeatures

HEADERS = {"X-API-Key": settings.api_key_p5_ai_oc}


def get_async_client() -> httpx.AsyncClient:
    """Client HTTP qui appelle directement l'application FastAPI (sans serveur réel)."""
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    )


def make_payload() -> dict:
    """Retourne un NOUVEAU dictionnaire employé valide (valeurs cohérentes avec les formules du feature engineering).

    On renvoie une copie à chaque appel : un test peut ainsi modifier son dictionnaire
    sans jamais impacter les autres tests.
    """
    return {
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
        "stabilite_manageriale": 0.6,
        "usure_heures_sup": 0.0,
        "ratio_heures_sup_salaire": 0.0,
        "poste_a_risque": 1,
        "pression_trajet": 0.0,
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


async def post_predict(payload, scenario="equilibre", headers=HEADERS):
    """Envoie un POST /predict : évite de répéter les mêmes lignes dans chaque test."""
    async with get_async_client() as client:
        return await client.post(
            f"/predict?scenario={scenario}",
            json=payload,
            headers=headers,
        )


# ---------------------------------------------------------------------------
# 1. Authentification
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_predict_unauthorized_with_wrong_key():
    """Une clé API présente mais fausse doit être refusée (401)."""
    response = await post_predict(
        make_payload(), headers={"X-API-Key": "mauvaise-cle"}
    )
    assert response.status_code == 401


# ---------------------------------------------------------------------------
# 2. Erreurs de validation (422)
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_predict_empty_body_returns_422():
    """Avec une bonne clé mais un corps vide, tous les champs manquent : 422."""
    response = await post_predict({})
    assert response.status_code == 422


@pytest.mark.anyio
@pytest.mark.parametrize("missing_field", ["age", "poste_Tech Lead"])
async def test_predict_missing_field_returns_422(missing_field):
    """Un champ obligatoire absent doit être refusé, et l'erreur doit nommer le champ."""
    payload = make_payload()
    del payload[missing_field]

    response = await post_predict(payload)

    assert response.status_code == 422
    # FastAPI renvoie la liste des erreurs dans "detail" ; "loc" indique où se trouve l'erreur
    locations = [error["loc"][-1] for error in response.json()["detail"]]
    assert missing_field in locations


@pytest.mark.anyio
async def test_predict_unknown_field_returns_422():
    """extra="forbid" : un champ inconnu (faute de frappe) est refusé au lieu d'être ignoré."""
    payload = make_payload()
    payload["champ_inconnu"] = 1

    response = await post_predict(payload)

    assert response.status_code == 422


@pytest.mark.anyio
@pytest.mark.parametrize(
    "field, bad_value",
    [
        ("age", 17),  # sous la borne minimale (18)
        ("age", 76),  # au-dessus de la borne maximale (75)
        ("age", "abc"),  # mauvais type
        ("revenu_mensuel", 0),  # doit être strictement positif
        ("satisfaction_employee_environnement", 5),  # échelle de 1 à 4
        ("heure_supplementaires", 2),  # indicateur 0/1
        ("distance_domicile_travail", 201),  # plafond de plausibilité
        ("augmentation_salaire_precedente_(%)", 101),
        ("ratio_salaire_median_echelon", 11),
        ("stabilite_manageriale", 41),
        ("pression_trajet", -1),
        ("nb_insatisfactions", 5),  # il n'y a que 4 dimensions
        ("usure_heures_sup", 5),
    ],
)
async def test_predict_out_of_bounds_returns_422(field, bad_value):
    """Une valeur hors bornes ou du mauvais type doit renvoyer 422."""
    payload = make_payload()
    payload[field] = bad_value

    response = await post_predict(payload)

    assert response.status_code == 422


@pytest.mark.anyio
async def test_predict_unknown_scenario_returns_422():
    """Un scénario qui n'existe pas est refusé (ScenarioKey est un Literal)."""
    response = await post_predict(make_payload(), scenario="xyz")
    assert response.status_code == 422


@pytest.mark.anyio
async def test_invalid_request_is_not_saved_in_db(db_session):
    """Une requête refusée (422) ne doit laisser AUCUNE trace dans la base."""
    payload = make_payload()
    payload["age"] = 17

    response = await post_predict(payload)

    assert response.status_code == 422
    assert db_session.query(PredictionRequest).count() == 0


# ---------------------------------------------------------------------------
# 3. Cas limites : les valeurs exactement sur la borne sont acceptées
# ---------------------------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize(
    "field, limit_value",
    [
        ("age", 18),
        ("age", 75),
        ("stabilite_manageriale", 40.0),
        ("ratio_salaire_median_echelon", 10.0),
    ],
)
async def test_predict_accepts_values_on_the_limit(field, limit_value):
    """Les bornes ge/le sont INCLUSES : la valeur limite elle-même est valide."""
    payload = make_payload()
    payload[field] = limit_value

    response = await post_predict(payload)

    assert response.status_code == 200


# ---------------------------------------------------------------------------
# 4. Endpoint /scenarios
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_scenarios_content():
    """Chaque scénario expose un libellé, un modèle et le bon seuil."""
    async with get_async_client() as client:
        response = await client.get("/scenarios")
    data = response.json()

    expected_thresholds = {
        "equilibre": 0.62,
        "prevention_max": 0.39,
        "rdv_cibles": 0.78,
    }
    for name, threshold in expected_thresholds.items():
        assert data[name]["threshold"] == threshold
        assert data[name]["model_key"] in ("catboost", "logreg")
        assert data[name]["label"]


# ---------------------------------------------------------------------------
# 5. Tests unitaires de ml.py (avec un faux modèle)
# ---------------------------------------------------------------------------


class FakeModel:
    """Faux modèle : renvoie toujours la probabilité qu'on lui donne.

    Il remplace le vrai modèle le temps d'un test, pour contrôler la probabilité
    et ne tester QUE la logique du seuil.
    """

    def __init__(self, probability: float):
        self.probability = probability

    def predict_proba(self, df):
        # Même forme que scikit-learn : [[proba_classe_0, proba_classe_1]]
        return [[1 - self.probability, self.probability]]


@pytest.mark.parametrize(
    "probability, scenario, expected_prediction",
    [
        (0.70, "equilibre", 1),  # 0.70 >= 0.62
        (0.70, "rdv_cibles", 0),  # 0.70 < 0.78 : même probabilité, autre décision
        (0.62, "equilibre", 1),  # pile sur le seuil : la règle est ">="
        (0.61, "equilibre", 0),  # juste en dessous du seuil
        (0.80, "rdv_cibles", 1),  # 0.80 >= 0.78
    ],
)
def test_threshold_decides_prediction(
    monkeypatch, probability, scenario, expected_prediction
):
    """Le seuil du scénario transforme la probabilité en décision 0/1."""
    # monkeypatch remplace le modèle "logreg" puis le remet automatiquement après le test
    monkeypatch.setitem(models_registry, "logreg", FakeModel(probability))
    employee = EmployeeFeatures(**make_payload())

    result = predict_attrition(employee, scenario=scenario)

    assert result["prediction"] == expected_prediction
    assert result["threshold_applied"] == SCENARIOS_RH[scenario]["threshold"]
    assert result["attrition_label"] == ("Oui" if expected_prediction == 1 else "Non")


def test_schema_and_ml_use_the_same_45_columns():
    """schemas.py et ml.py doivent décrire exactement les mêmes 45 colonnes."""
    # Pour chaque champ Pydantic, on prend son alias (le nom avec accents/espaces) s'il existe
    schema_columns = {
        field.alias or name for name, field in EmployeeFeatures.model_fields.items()
    }

    assert len(FEATURE_COLUMNS) == 45
    assert schema_columns == set(FEATURE_COLUMNS)


# ---------------------------------------------------------------------------
# 6. Reproductibilité
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_same_employee_gives_same_probability():
    """Le même employé, envoyé deux fois, doit donner exactement la même probabilité."""
    first = await post_predict(make_payload())
    second = await post_predict(make_payload())

    assert first.status_code == 200
    assert second.status_code == 200
    assert (
        first.json()["probability_attrition"]
        == second.json()["probability_attrition"]
    )