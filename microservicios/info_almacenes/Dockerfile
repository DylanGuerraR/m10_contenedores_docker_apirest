FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Exponer el puerto interno (FastAPI por defecto 8000)
EXPOSE 8000

# Comando de arranque
CMD ["uvicorn", "api_almacen:app", "--host", "0.0.0.0", "--port", "8000"]
