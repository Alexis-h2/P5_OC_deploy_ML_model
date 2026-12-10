# Charge les 2 modèles en mémoire et veille à ce que les colonnes du DataFrame envoyé à .predict() soient exactement dans le même ordre que lors de l'entraînement des modèles
# Et envoie la prédiction et la probabilité d'attrition à l'API FastAPI selon le scénario RH sélectionné (equilibre, prevention_max, rdv_cibles)

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

from typing import Literal

import joblib
import pandas as pd

from app.config import settings
from app.schemas import EmployeeFeatures

# Ordre exact des 45 features attendues par les deux modèles entraînés en P4
FEATURE_COLUMNS = [
    "age",
    "revenu_mensuel",
    "nombre_experiences_precedentes",
    "annee_experience_totale",
    "annees_dans_le_poste_actuel",
    "satisfaction_employee_environnement",
    "note_evaluation_precedente",
    "satisfaction_employee_nature_travail",
    "satisfaction_employee_equipe",
    "satisfaction_employee_equilibre_pro_perso",
    "note_evaluation_actuelle",
    "heure_supplementaires",
    "augmentation_salaire_precedente_(%)",
    "nombre_participation_pee",
    "nb_formations_suivies",
    "distance_domicile_travail",
    "niveau_education",
    "frequence_deplacement",
    "annees_depuis_la_derniere_promotion",
    "annees_sous_responsable_actuel",
    "ratio_salaire_median_echelon",
    "stabilite_manageriale",
    "usure_heures_sup",
    "ratio_heures_sup_salaire",
    "poste_a_risque",
    "pression_trajet",
    "sans_pee",
    "nb_insatisfactions",
    "statut_marital_Divorcé(e)",
    "statut_marital_Marié(e)",
    "departement_Consulting",
    "departement_Ressources Humaines",
    "poste_Cadre Commercial",
    "poste_Consultant",
    "poste_Directeur Technique",
    "poste_Manager",
    "poste_Représentant Commercial",
    "poste_Ressources Humaines",
    "poste_Senior Manager",
    "poste_Tech Lead",
    "domaine_etude_Entrepreunariat",
    "domaine_etude_Infra & Cloud",
    "domaine_etude_Marketing",
    "domaine_etude_Ressources Humaines",
    "domaine_etude_Transformation Digitale",
]

# Chargement des deux modèles en mémoire au démarrage
models_registry = {
    "catboost": joblib.load(settings.catboost_model_path),
    "logreg": joblib.load(settings.logreg_model_path),
}

# Dictionnaire des 3 scénarios RH issus de l'optimisation des seuils (F1, F2, F0.5)
SCENARIOS_RH = {
    "equilibre": {
        "label": "Scénario A — Meilleur équilibre (Logistic Regression, seuil 62 %)",
        "model_key": "logreg",
        "threshold": 0.62,  # Seuil du scénario
    },
    "prevention_max": {
        "label": "Scénario B — Prévention maximale des départs (CatBoost affiné, seuil 39 %)",
        "model_key": "catboost",
        "threshold": 0.39,  # Seuil du scénario
    },
    "rdv_cibles": {
        "label": "Scénario C — Minimisation des RDV RH (Logistic Regression, seuil 78 %)",
        "model_key": "logreg",
        "threshold": 0.78,  # Seuil du scénario
    },
}

ScenarioKey = Literal["equilibre", "prevention_max", "rdv_cibles"]


def predict_attrition(
    employee: EmployeeFeatures,
    scenario: ScenarioKey = "equilibre",
) -> dict:
    """Convertit les données validées en DataFrame à 45 colonnes et applique le modèle et le seuil du scénario RH."""
    config_scenario = SCENARIOS_RH[scenario]
    model_key = config_scenario["model_key"]
    threshold = config_scenario["threshold"]
    model = models_registry[model_key]

    # by_alias=True restaure les noms exacts avec accents, espaces et (%)
    data_dict = employee.model_dump(by_alias=True)
    df_input = pd.DataFrame([data_dict])[FEATURE_COLUMNS]

    probability = float(model.predict_proba(df_input)[0][1])
    prediction = int(probability >= threshold)

    return {
        "scenario": scenario,
        "scenario_label": config_scenario["label"],
        "model_used": model_key,
        "threshold_applied": threshold,
        "prediction": prediction,
        "attrition_label": "Oui" if prediction == 1 else "Non",
        "probability_attrition": round(probability, 4),
    }