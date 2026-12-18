# Local copy of the AI gateway, ONLY for testing gateway/main.py changes before they go to Cloud Run.
# Start:  docker compose --profile gateway-local up -d --build gateway-local   ->  http://localhost:8085
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir fastapi "uvicorn[standard]" pydantic google-genai "anthropic[vertex]"
COPY gateway/main.py /app/main.py
EXPOSE 8080
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
