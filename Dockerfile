# Image de base : Python 3.13 dans sa version allégée (slim)
FROM python:3.13-slim

# On récupère uv, le même outil que celui utilisé en local et en CI
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Dossier de travail dans le conteneur. Les chemins relatifs du code
# (ex : models/...joblib) partent de ce dossier.
WORKDIR /app

# uv place l'environnement virtuel dans /app/.venv. On l'ajoute au PATH
# pour pouvoir lancer uvicorn directement.
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

# 1) On copie d'abord uniquement les fichiers de dépendances.
# Docker met chaque étape en cache : tant que ces deux fichiers ne changent pas,
# les dépendances (longues à installer) ne sont pas réinstallées.
COPY pyproject.toml uv.lock ./

# --frozen : versions exactes de uv.lock, sans les recalculer
# --no-dev : sans pytest, ruff... inutiles pour faire tourner l'API
RUN uv sync --frozen --no-dev

# 2) Ensuite seulement, on copie le code, les modèles et les données
COPY app ./app
COPY models ./models
COPY data ./data
COPY scripts_postgreSQL ./scripts_postgreSQL

# Par sécurité, l'API ne tourne pas en administrateur dans le conteneur
RUN useradd --create-home appuser
USER appuser

# Documente le port utilisé par l'API
EXPOSE 8000

# host 0.0.0.0 : sans cela, l'API n'écouterait qu'à l'intérieur du conteneur
# et serait injoignable depuis ton navigateur
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
