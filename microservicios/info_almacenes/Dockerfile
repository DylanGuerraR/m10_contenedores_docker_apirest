FROM python:3.10.17-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY microservicios/info_almacenes/ .

# Exponer el puerto interno (FastAPI por defecto 8000)
EXPOSE 8000

# Comando de arranque
ENTRYPOINT ["uvicorn", "api_almacen:app", "--host", "0.0.0.0", "--port", "8000"]
