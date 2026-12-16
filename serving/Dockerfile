# Contexto de build: raiz do repositório (precisa de core/ e serving/).
#   docker build -f serving/Dockerfile .
FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY core ./core
COPY serving ./serving
RUN pip install ./core ./serving \
    && rm -rf /app/core /app/serving \
    && useradd --system --no-create-home aura
USER aura
EXPOSE 8000
CMD ["uvicorn", "aura_serving.main.create_app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
