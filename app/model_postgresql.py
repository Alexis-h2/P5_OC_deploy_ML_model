# Définition des tables de la base de données PostgreSQL via l'ORM SQLAlchemy.
# Ce fichier modélise 3 tables :
# - employees : historique des collaborateurs importé depuis data/df_attrition_final.csv
# - prediction_requests : journal des caractéristiques envoyées lors de chaque appel à POST /predict
# - prediction_results : journal des prédictions et probabilités renvoyées par le modèle choisi

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class Employee(Base):
    """Table contenant les données RH initiales issues de df_attrition_final.csv."""

    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    attrition = Column(Integer, nullable=True)

    # Les 45 features utilisées par les modèles Futurisys
    age = Column(Integer, nullable=False)
    revenu_mensuel = Column(Float, nullable=False)
    nombre_experiences_precedentes = Column(Integer, nullable=False)
    annee_experience_totale = Column(Integer, nullable=False)
    annees_dans_le_poste_actuel = Column(Integer, nullable=False)
    satisfaction_employee_environnement = Column(Integer, nullable=False)
    note_evaluation_precedente = Column(Integer, nullable=False)
    satisfaction_employee_nature_travail = Column(Integer, nullable=False)
    satisfaction_employee_equipe = Column(Integer, nullable=False)
    satisfaction_employee_equilibre_pro_perso = Column(Integer, nullable=False)
    note_evaluation_actuelle = Column(Integer, nullable=False)
    heure_supplementaires = Column(Integer, nullable=False)
    augmentation_salaire_precedente_pct = Column(
        "augmentation_salaire_precedente_(%)", Float, nullable=False
    )
    nombre_participation_pee = Column(Integer, nullable=False)
    nb_formations_suivies = Column(Integer, nullable=False)
    distance_domicile_travail = Column(Float, nullable=False)
    niveau_education = Column(Integer, nullable=False)
    frequence_deplacement = Column(Integer, nullable=False)
    annees_depuis_la_derniere_promotion = Column(Integer, nullable=False)
    annees_sous_responsable_actuel = Column(Integer, nullable=False)
    ratio_salaire_median_echelon = Column(Float, nullable=False)
    stabilite_manageriale = Column(Float, nullable=False)
    usure_heures_sup = Column(Float, nullable=False)
    ratio_heures_sup_salaire = Column(Float, nullable=False)
    poste_a_risque = Column(Integer, nullable=False)
    pression_trajet = Column(Float, nullable=False)
    sans_pee = Column(Integer, nullable=False)
    nb_insatisfactions = Column(Integer, nullable=False)
    statut_marital_divorce = Column("statut_marital_Divorcé(e)", Integer, nullable=False)
    statut_marital_marie = Column("statut_marital_Marié(e)", Integer, nullable=False)
    departement_consulting = Column("departement_Consulting", Integer, nullable=False)
    departement_rh = Column("departement_Ressources Humaines", Integer, nullable=False)
    poste_cadre_commercial = Column("poste_Cadre Commercial", Integer, nullable=False)
    poste_consultant = Column("poste_Consultant", Integer, nullable=False)
    poste_directeur_technique = Column("poste_Directeur Technique", Integer, nullable=False)
    poste_manager = Column("poste_Manager", Integer, nullable=False)
    poste_representant_commercial = Column(
        "poste_Représentant Commercial", Integer, nullable=False
    )
    poste_rh = Column("poste_Ressources Humaines", Integer, nullable=False)
    poste_senior_manager = Column("poste_Senior Manager", Integer, nullable=False)
    poste_tech_lead = Column("poste_Tech Lead", Integer, nullable=False)
    domaine_etude_entrepreneuriat = Column(
        "domaine_etude_Entrepreunariat", Integer, nullable=False
    )
    domaine_etude_infra_cloud = Column("domaine_etude_Infra & Cloud", Integer, nullable=False)
    domaine_etude_marketing = Column("domaine_etude_Marketing", Integer, nullable=False)
    domaine_etude_rh = Column("domaine_etude_Ressources Humaines", Integer, nullable=False)
    domaine_etude_transformation_digitale = Column(
        "domaine_etude_Transformation Digitale", Integer, nullable=False
    )


class PredictionRequest(Base):
    """Table enregistrant les données d'entrée reçues sur POST /predict."""

    __tablename__ = "prediction_requests"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    scenario = Column(String(50), nullable=False)

    # Les 45 features envoyées par le client API
    age = Column(Integer, nullable=False)
    revenu_mensuel = Column(Float, nullable=False)
    nombre_experiences_precedentes = Column(Integer, nullable=False)
    annee_experience_totale = Column(Integer, nullable=False)
    annees_dans_le_poste_actuel = Column(Integer, nullable=False)
    satisfaction_employee_environnement = Column(Integer, nullable=False)
    note_evaluation_precedente = Column(Integer, nullable=False)
    satisfaction_employee_nature_travail = Column(Integer, nullable=False)
    satisfaction_employee_equipe = Column(Integer, nullable=False)
    satisfaction_employee_equilibre_pro_perso = Column(Integer, nullable=False)
    note_evaluation_actuelle = Column(Integer, nullable=False)
    heure_supplementaires = Column(Integer, nullable=False)
    augmentation_salaire_precedente_pct = Column(
        "augmentation_salaire_precedente_(%)", Float, nullable=False
    )
    nombre_participation_pee = Column(Integer, nullable=False)
    nb_formations_suivies = Column(Integer, nullable=False)
    distance_domicile_travail = Column(Float, nullable=False)
    niveau_education = Column(Integer, nullable=False)
    frequence_deplacement = Column(Integer, nullable=False)
    annees_depuis_la_derniere_promotion = Column(Integer, nullable=False)
    annees_sous_responsable_actuel = Column(Integer, nullable=False)
    ratio_salaire_median_echelon = Column(Float, nullable=False)
    stabilite_manageriale = Column(Float, nullable=False)
    usure_heures_sup = Column(Float, nullable=False)
    ratio_heures_sup_salaire = Column(Float, nullable=False)
    poste_a_risque = Column(Integer, nullable=False)
    pression_trajet = Column(Float, nullable=False)
    sans_pee = Column(Integer, nullable=False)
    nb_insatisfactions = Column(Integer, nullable=False)
    statut_marital_divorce = Column("statut_marital_Divorcé(e)", Integer, nullable=False)
    statut_marital_marie = Column("statut_marital_Marié(e)", Integer, nullable=False)
    departement_consulting = Column("departement_Consulting", Integer, nullable=False)
    departement_rh = Column("departement_Ressources Humaines", Integer, nullable=False)
    poste_cadre_commercial = Column("poste_Cadre Commercial", Integer, nullable=False)
    poste_consultant = Column("poste_Consultant", Integer, nullable=False)
    poste_directeur_technique = Column("poste_Directeur Technique", Integer, nullable=False)
    poste_manager = Column("poste_Manager", Integer, nullable=False)
    poste_representant_commercial = Column(
        "poste_Représentant Commercial", Integer, nullable=False
    )
    poste_rh = Column("poste_Ressources Humaines", Integer, nullable=False)
    poste_senior_manager = Column("poste_Senior Manager", Integer, nullable=False)
    poste_tech_lead = Column("poste_Tech Lead", Integer, nullable=False)
    domaine_etude_entrepreneuriat = Column(
        "domaine_etude_Entrepreunariat", Integer, nullable=False
    )
    domaine_etude_infra_cloud = Column("domaine_etude_Infra & Cloud", Integer, nullable=False)
    domaine_etude_marketing = Column("domaine_etude_Marketing", Integer, nullable=False)
    domaine_etude_rh = Column("domaine_etude_Ressources Humaines", Integer, nullable=False)
    domaine_etude_transformation_digitale = Column(
        "domaine_etude_Transformation Digitale", Integer, nullable=False
    )

    # Lien 1-vers-1 avec le résultat de la prédiction associée
    result = relationship("PredictionResult", back_populates="request", uselist=False)


class PredictionResult(Base):
    """Table enregistrant le résultat renvoyé par le modèle pour chaque requête."""

    __tablename__ = "prediction_results"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    request_id = Column(
        Integer, ForeignKey("prediction_requests.id"), nullable=False, unique=True
    )
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    scenario_label = Column(String(150), nullable=False)
    model_used = Column(String(50), nullable=False)
    threshold_applied = Column(Float, nullable=False)
    prediction = Column(Integer, nullable=False)
    attrition_label = Column(String(10), nullable=False)
    probability_attrition = Column(Float, nullable=False)

    request = relationship("PredictionRequest", back_populates="result")