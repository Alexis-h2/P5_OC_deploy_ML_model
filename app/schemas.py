# Schéma d'entrée validant les 45 features attendues par les modèles Futurisys.
# Pydantic vérifie le type et les bornes de chaque donnée reçue et génère le formulaire visuel dans /docs
# Les bornes des variables dérivées sont des bornes de plausibilité : plus larges que le dataset d'entraînement, elles servent à rejeter les valeurs aberrantes (faute de frappe, mauvaise unité) sans refuser de vrais collaborateurs.

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EmployeeFeatures(BaseModel):
    """Schéma d'entrée validant les 45 features attendues par les modèles Futurisys."""

    model_config = ConfigDict(
        populate_by_name=True,
        # extra="forbid" : un champ inconnu (ex. faute de frappe sur un nom) provoque
        # une erreur 422 au lieu d'être ignoré en silence.
        extra="forbid",
        json_schema_extra={
            "example": {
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
                # 3 / (4 + 1) = 0.6 (annees_sous_responsable / (annees_poste + 1))
                "stabilite_manageriale": 0.6,
                "usure_heures_sup": 0.0,
                "ratio_heures_sup_salaire": 0.0,
                # Consultant fait partie des postes à risque
                "poste_a_risque": 1,
                # Calculé seulement si déplacement fréquent (valeur 2), sinon 0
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
        },
    )

    # --- Données brutes du collaborateur ---
    age: int = Field(..., ge=18, le=75)
    revenu_mensuel: float = Field(..., gt=0)
    nombre_experiences_precedentes: int = Field(..., ge=0)
    annee_experience_totale: int = Field(..., ge=0)
    annees_dans_le_poste_actuel: int = Field(..., ge=0)
    satisfaction_employee_environnement: int = Field(..., ge=1, le=4)
    note_evaluation_precedente: int = Field(..., ge=1, le=5)
    satisfaction_employee_nature_travail: int = Field(..., ge=1, le=4)
    satisfaction_employee_equipe: int = Field(..., ge=1, le=4)
    satisfaction_employee_equilibre_pro_perso: int = Field(..., ge=1, le=4)
    note_evaluation_actuelle: int = Field(..., ge=1, le=5)
    heure_supplementaires: int = Field(..., ge=0, le=1)
    # Une augmentation n'est pas négative et ne dépasse pas 100 % (dataset : 11 à 25)
    augmentation_salaire_precedente_pct: float = Field(
        ..., alias="augmentation_salaire_precedente_(%)", ge=0, le=100
    )
    nombre_participation_pee: int = Field(..., ge=0)
    nb_formations_suivies: int = Field(..., ge=0)
    # Distance en km, plafonnée à une valeur plausible
    distance_domicile_travail: float = Field(..., ge=0, le=200)
    niveau_education: int = Field(..., ge=1, le=5)
    # 0 = Aucun, 1 = Occasionnel, 2 = Fréquent
    frequence_deplacement: int = Field(..., ge=0, le=2)
    annees_depuis_la_derniere_promotion: int = Field(..., ge=0)
    annees_sous_responsable_actuel: int = Field(..., ge=0)

    # --- Variables dérivées (feature engineering) ---
    # revenu / médiane de l'échelon : strictement positif (dataset : 0.38 à 1.87)
    ratio_salaire_median_echelon: float = Field(..., gt=0, le=10)
    # annees_sous_responsable / (annees_poste + 1) : peut dépasser 1 (dataset : 0 à 12)
    stabilite_manageriale: float = Field(..., ge=0, le=40)
    # heure_sup (0/1) * (5 - satisfaction équilibre, de 1 à 4) : de 0 à 4
    usure_heures_sup: float = Field(..., ge=0, le=4)
    # heure_sup (0/1) / log(1 + revenu) : toujours inférieur à 1 (dataset : 0 à 0.145)
    ratio_heures_sup_salaire: float = Field(..., ge=0, le=1)
    poste_a_risque: int = Field(..., ge=0, le=1)
    # déplacement fréquent (0/1) * distance : même plafond que la distance
    pression_trajet: float = Field(..., ge=0, le=200)
    sans_pee: int = Field(..., ge=0, le=1)
    # Nombre de notes de satisfaction <= 2 parmi 4 dimensions : de 0 à 4
    nb_insatisfactions: int = Field(..., ge=0, le=4)

    # --- Variables catégorielles encodées en 0/1 ---
    statut_marital_divorce: int = Field(..., alias="statut_marital_Divorcé(e)", ge=0, le=1)
    statut_marital_marie: int = Field(..., alias="statut_marital_Marié(e)", ge=0, le=1)
    departement_consulting: int = Field(..., alias="departement_Consulting", ge=0, le=1)
    departement_rh: int = Field(..., alias="departement_Ressources Humaines", ge=0, le=1)
    poste_cadre_commercial: int = Field(..., alias="poste_Cadre Commercial", ge=0, le=1)
    poste_consultant: int = Field(..., alias="poste_Consultant", ge=0, le=1)
    poste_directeur_technique: int = Field(..., alias="poste_Directeur Technique", ge=0, le=1)
    poste_manager: int = Field(..., alias="poste_Manager", ge=0, le=1)
    poste_representant_commercial: int = Field(
        ..., alias="poste_Représentant Commercial", ge=0, le=1
    )
    poste_rh: int = Field(..., alias="poste_Ressources Humaines", ge=0, le=1)
    poste_senior_manager: int = Field(..., alias="poste_Senior Manager", ge=0, le=1)
    poste_tech_lead: int = Field(..., alias="poste_Tech Lead", ge=0, le=1)
    domaine_etude_entrepreneuriat: int = Field(
        ..., alias="domaine_etude_Entrepreunariat", ge=0, le=1
    )
    domaine_etude_infra_cloud: int = Field(
        ..., alias="domaine_etude_Infra & Cloud", ge=0, le=1
    )
    domaine_etude_marketing: int = Field(..., alias="domaine_etude_Marketing", ge=0, le=1)
    domaine_etude_rh: int = Field(..., alias="domaine_etude_Ressources Humaines", ge=0, le=1)
    domaine_etude_transformation_digitale: int = Field(
        ..., alias="domaine_etude_Transformation Digitale", ge=0, le=1
    )


class PredictionResponse(BaseModel):
    """Schéma de sortie renvoyé par l'API après prédiction."""

    scenario: Literal["equilibre", "prevention_max", "rdv_cibles"]
    scenario_label: str = Field(..., description="Description métier du scénario et du modèle appliqué")
    model_used: Literal["catboost", "logreg"]
    threshold_applied: float = Field(..., description="Seuil de décision appliqué à la probabilité")
    prediction: int = Field(..., description="0 = Reste dans l'entreprise, 1 = Risque de départ")
    attrition_label: Literal["Non", "Oui"]
    probability_attrition: float = Field(..., description="Probabilité de départ entre 0 et 1")