# Tests unitaires : on teste des fonctions seules, sans passer par l'API HTTP.
# - get_db (app/database.py) : fournit une session puis la ferme toujours.
# - predict_attrition (app/ml.py) : applique le bon modèle et le bon seuil.
# Un FakeModel remplace les vrais modèles pour contrôler la probabilité renvoyée.

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

import pytest

from app import database, ml
from app.ml import FEATURE_COLUMNS, SCENARIOS_RH, predict_attrition
from app.schemas import EmployeeFeatures


class FakeModel:
    """Faux modèle : renvoie toujours la probabilité choisie et mémorise l'entrée."""

    def __init__(self, probability: float):
        self.probability = probability
        self.last_input = None

    def predict_proba(self, df):
        self.last_input = df
        # Même format que scikit-learn : [[proba_classe_0, proba_classe_1]]
        return [[1 - self.probability, self.probability]]


class FakeSession:
    """Fausse session : permet de vérifier que close() a bien été appelé."""

    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


@pytest.fixture
def employee() -> EmployeeFeatures:
    """Employé valide, construit à partir de l'exemple défini dans schemas.py."""
    example = EmployeeFeatures.model_config["json_schema_extra"]["example"]
    return EmployeeFeatures(**example)


# ---------------------------------------------------------------------------
# get_db
# ---------------------------------------------------------------------------


def test_get_db_fournit_puis_ferme_la_session(monkeypatch):
    """get_db donne une session au premier next(), puis la ferme à la fin."""
    fausse_session = FakeSession()
    # monkeypatch remplace SessionLocal le temps du test, puis le remet en place
    monkeypatch.setattr(database, "SessionLocal", lambda: fausse_session)

    generateur = database.get_db()  # un générateur : rien ne s'exécute encore
    db = next(generateur)  # exécute jusqu'au yield
    assert db is fausse_session
    assert fausse_session.closed is False  # session encore ouverte pendant la route

    generateur.close()  # déclenche le bloc finally
    assert fausse_session.closed is True


def test_get_db_ferme_la_session_meme_en_cas_d_erreur(monkeypatch):
    """Si la route plante, la session doit quand même être fermée."""
    fausse_session = FakeSession()
    monkeypatch.setattr(database, "SessionLocal", lambda: fausse_session)

    generateur = database.get_db()
    next(generateur)
    with pytest.raises(RuntimeError):
        generateur.throw(RuntimeError("erreur dans la route"))# simule une erreur

    assert fausse_session.closed is True


# ---------------------------------------------------------------------------
# predict_attrition : seuils
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "probability, scenario, expected",
    [
        (0.70, "equilibre", 1),  # 0.70 >= 0.62
        (0.70, "rdv_cibles", 0),  # 0.70 < 0.78 : même proba, seuil différent
        (0.80, "rdv_cibles", 1),  # 0.80 >= 0.78
        (0.62, "equilibre", 1),  # pile sur le seuil : >= donc 1
        (0.61, "equilibre", 0),  # juste en dessous
        (0.40, "prevention_max", 1),  # 0.40 >= 0.39
        (0.38, "prevention_max", 0),  # 0.38 < 0.39
    ],
)
def test_seuil_applique_selon_le_scenario(
    monkeypatch, employee, probability, scenario, expected
):
    """La décision dépend du seuil du scénario, pas seulement de la probabilité."""
    faux = FakeModel(probability)
    monkeypatch.setitem(ml.models_registry, "logreg", faux)
    monkeypatch.setitem(ml.models_registry, "catboost", faux)

    result = predict_attrition(employee, scenario=scenario)

    assert result["prediction"] == expected
    assert result["attrition_label"] == ("Oui" if expected == 1 else "Non")


def test_probabilite_arrondie_a_4_decimales(monkeypatch, employee):
    """La probabilité renvoyée est arrondie à 4 décimales."""
    monkeypatch.setitem(ml.models_registry, "logreg", FakeModel(0.123456))

    result = predict_attrition(employee, scenario="equilibre")

    assert result["probability_attrition"] == 0.1235


# ---------------------------------------------------------------------------
# predict_attrition : entrée du modèle et sortie
# ---------------------------------------------------------------------------


def test_colonnes_envoyees_au_modele_dans_le_bon_ordre(monkeypatch, employee):
    """Le modèle reçoit exactement les 45 colonnes, dans l'ordre de l'entraînement."""
    faux = FakeModel(0.5)
    monkeypatch.setitem(ml.models_registry, "logreg", faux)

    predict_attrition(employee, scenario="equilibre")

    assert list(faux.last_input.columns) == FEATURE_COLUMNS
    assert faux.last_input.shape == (1, 45)


@pytest.mark.parametrize("scenario", list(SCENARIOS_RH))
def test_scenario_utilise_le_bon_modele_et_le_bon_seuil(employee, scenario):
    """Avec les vrais modèles : la réponse reflète la configuration du scénario."""
    config = SCENARIOS_RH[scenario]

    result = predict_attrition(employee, scenario=scenario)

    assert result["scenario"] == scenario
    assert result["model_used"] == config["model_key"]
    assert result["threshold_applied"] == config["threshold"]
    assert result["scenario_label"] == config["label"]


@pytest.mark.parametrize("scenario", list(SCENARIOS_RH))
def test_sortie_coherente_avec_les_vrais_modeles(employee, scenario):
    """Prédiction binaire, probabilité entre 0 et 1, étiquette cohérente."""
    result = predict_attrition(employee, scenario=scenario)

    assert result["prediction"] in (0, 1)
    assert 0.0 <= result["probability_attrition"] <= 1.0
    assert result["attrition_label"] == ("Oui" if result["prediction"] == 1 else "Non")


def test_scenario_inconnu_leve_une_erreur(employee):
    """Appelée directement, la fonction refuse un scénario inexistant."""
    with pytest.raises(KeyError):
        predict_attrition(employee, scenario="inconnu")