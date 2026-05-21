# React build stage
FROM node:22-alpine AS frontend

WORKDIR /frontend

COPY explorer/ui/package*.json ./
RUN npm install

COPY explorer/ui ./
RUN npm run build


# Python runtime stage
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pipeline ./pipeline
COPY explorer/api ./explorer/api
COPY docs ./docs
COPY .env.example .
COPY README.md .

COPY --from=frontend /frontend/dist ./explorer/ui/dist

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=10s --retries=5 \
  CMD curl -f http://localhost:5000/api/health || exit 1

CMD ["python", "explorer/api/app.py"]