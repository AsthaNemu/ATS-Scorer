# One image for the whole site: FastAPI serves the API and the built frontend.

FROM node:22-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
# Pango and fonts are needed by WeasyPrint for PDF export.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
    libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
ENV PYTHONUNBUFFERED=1 HF_HOME=/opt/models
COPY requirements.txt ./
# The small spaCy model, the backend's fallback, needs 200 MB less memory than
# en_core_web_md. That keeps the app within a 512 MB server.
RUN pip install --no-cache-dir -r requirements.txt \
 && python -m spacy download en_core_web_sm --no-cache-dir

COPY backend/ ./backend/
# Store the model in the image so starting up needs no download.
RUN python -c "from backend.services.embedder import Embedder; Embedder()"
ENV HF_HUB_OFFLINE=1

COPY --from=frontend /frontend/dist ./frontend/dist

RUN useradd --create-home app && chown -R app /app
USER app
CMD ["sh", "-c", "exec uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
