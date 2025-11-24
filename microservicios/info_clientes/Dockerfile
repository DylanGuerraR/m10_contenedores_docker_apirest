FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY microservicios/info_clientes/ .

# Exponer el puerto interno
EXPOSE 8000

# Comando de arranque
CMD ["uvicorn", "api_clientes:app", "--host", "0.0.0.0", "--port", "8000"]
