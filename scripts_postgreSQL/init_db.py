# Script d'initialisation de la base de données PostgreSQL.
# Crée les 3 tables SQL (employees, prediction_requests, prediction_results) si elles n'existent pas encore.
# Importe les données initiales depuis data/df_attrition_final.csv dans la table employees (sans créer de doublons).

# Ne pas oublier la norme PEP8 pour python, notamment pour les imports : d'abord librairies standard, puis librairies tierces, puis modules locaux. espace entre chaque bloc

from pathlib import Path

import pandas as pd

from app.database import Base, SessionLocal, engine
from app.model_postgresql import Employee

CSV_PATH = Path("data/df_attrition_final.csv")


def init_database() -> None:
    """Crée les tables SQL et charge le jeu de données initial dans employees."""
    print("Création des tables dans PostgreSQL...")
    Base.metadata.create_all(bind=engine)
    print("Tables créées ou déjà existantes.")

    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Fichier introuvable : {CSV_PATH}")

    db = SessionLocal()
    try:
        existing_count = db.query(Employee).count()
        if existing_count > 0:
            print(f"Import ignoré : la table 'employees' contient déjà {existing_count} lignes.")
            return

        print(f"Lecture de {CSV_PATH}...")
        df = pd.read_csv(CSV_PATH)

        # Normalise le nom de la colonne cible si elle s'appelle 'Attrition' avec une majuscule
        if "Attrition" in df.columns and "attrition" not in df.columns:
            df = df.rename(columns={"Attrition": "attrition"})

        # Mapping entre les noms de colonnes SQL (avec accents/espaces/%) et les attributs Python de Employee
        column_to_attr = {
            col.name: attr_name
            for attr_name, col in Employee.__mapper__.columns.items()
            if attr_name != "id"
        }

        records = []
        for row in df.to_dict(orient="records"):
            employee_kwargs = {
                attr_name: row[col_name]
                for col_name, attr_name in column_to_attr.items()
                if col_name in row
            }
            records.append(Employee(**employee_kwargs))

        db.bulk_save_objects(records)
        db.commit()
        print(f"Succès : {len(records)} collaborateurs importés dans la table 'employees'.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    init_database()