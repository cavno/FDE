FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY gateway ./gateway
RUN pip install --no-cache-dir .
COPY config/tenants.example.yaml ./config/tenants.example.yaml
ENV FDE_TENANTS_FILE=/app/config/tenants.yaml \
    FDE_AUDIT_LOG=/app/logs/audit.jsonl
EXPOSE 8080
CMD ["uvicorn", "gateway.app:app_factory", "--factory", "--host", "0.0.0.0", "--port", "8080"]
