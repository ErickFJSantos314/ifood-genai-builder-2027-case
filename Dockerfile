# Stage 1: Build Frontend SPA
FROM node:22-slim AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: FastAPI + ML + Cloud SQL Server (Cloud Run)
FROM python:3.12-slim AS runtime
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

RUN pip install --no-cache-dir \
    "fastapi>=0.115.0" \
    "uvicorn[standard]>=0.32.0" \
    "psycopg[binary]>=3.2.0" \
    "python-dotenv>=1.0.1" \
    "numpy==2.5.5" \
    "pandas==3.1.2" \
    "scikit-learn==1.9.1" \
    "joblib==1.6.0" \
    "google-genai>=1.0.0" \
    "fpdf2>=2.8.0"

COPY api/ ./api/
COPY ml/ ./ml/
COPY services/ ./services/
COPY models/ ./models/
RUN python -c "import joblib; joblib.load('models/hgb_fit_model.joblib')"
COPY data/vw_dataset_ml.csv ./data/vw_dataset_ml.csv
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

EXPOSE 8080
CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
