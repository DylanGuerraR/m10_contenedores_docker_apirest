from fastapi import FastAPI, HTTPException
import httpx
from pydantic import BaseModel
import os

# --- MODELOS DE ENTRADA ---
class OrdenRequest(BaseModel):
    id_cliente: int
    id_producto: int
    cantidad: int

app = FastAPI(title="Orquestador de Ordenes")

# URLs internas de microservicios (por docker compose)
CLIENTES_URL = "http://info_clientes:8000"
ALMACEN_URL = "http://info_almacenes:8000"
PEDIDOS_URL = "http://info_pedidos:8000"


# --- ENDPOINT PRINCIPAL ---
@app.post("/ordenes")
async def crear_orden(data: OrdenRequest):

    async with httpx.AsyncClient() as client:

        # 1. Validar cliente
        r = await client.get(f"{CLIENTES_URL}/clientes/{data.id_cliente}")
        if r.status_code != 200:
            raise HTTPException(400, "Cliente no existe")
        cliente = r.json()

        # 2. Validar producto
        r = await client.get(f"{ALMACEN_URL}/almacen/productos/{data.id_producto}")
        if r.status_code != 200:
            raise HTTPException(400, "Producto no existe")
        producto = r.json()

        # 3. Validar stock
        if producto["stock"] < data.cantidad:
            raise HTTPException(400, "Stock insuficiente")

        # 4. Crear pedido (en ms_pedidos)
        nuevo_pedido = {
            "id_cliente": data.id_cliente,
            "id_producto": data.id_producto,
            "cantidad": data.cantidad,
            "estado": "CREADO"
        }

        r = await client.post(f"{PEDIDOS_URL}/pedidos", json=nuevo_pedido)
        if r.status_code != 201:
            raise HTTPException(500, "Error creando pedido")

        pedido = r.json()

        # 5. Respuesta combinada
        return {
            "cliente": cliente,
            "producto": producto,
            "pedido": pedido
        }

@app.get("/ordenes")
async def listar_ordenes_consolidadas():
    async with httpx.AsyncClient() as client:
        # 1. Obtener todos los pedidos
        r = await client.get(f"{PEDIDOS_URL}/pedidos")
        if r.status_code != 200:
            return []
        
        data_pedidos = r.json()
        pedidos = data_pedidos.get("pedidos", [])
        
        consolidados = []
        
        # 2. Para cada pedido, obtener cliente y producto
        # NOTA: Esto no es lo más eficiente (N+1 queries), pero es lo más claro para el ejemplo.
        # En producción se usarían caches o batch requests.
        for p in pedidos:
            try:
                # Obtener Cliente
                r_cli = await client.get(f"{CLIENTES_URL}/clientes/{p['id_cliente']}")
                cliente = r_cli.json() if r_cli.status_code == 200 else None
                
                # Obtener Producto
                r_prod = await client.get(f"{ALMACEN_URL}/almacen/productos/{p['id_producto']}")
                producto = r_prod.json() if r_prod.status_code == 200 else None
                
                consolidados.append({
                    "pedido": p,
                    "cliente": cliente,
                    "producto": producto
                })
            except Exception as e:
                print(f"Error consolidando pedido {p['id']}: {e}")
                continue
                
        return consolidados
