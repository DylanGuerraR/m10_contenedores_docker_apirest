FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY microservicios/orquestador/ .

CMD ["uvicorn", "api_orquestador:app", "--host", "0.0.0.0", "--port", "8003"]
