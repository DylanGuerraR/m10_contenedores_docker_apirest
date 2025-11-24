from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import String, Integer, Float, DateTime, create_engine, select, func, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session, sessionmaker
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from contextlib import asynccontextmanager
import uvicorn
import httpx
from datetime import datetime

# --- CONFIGURACIÓN ---
class APPSettings(BaseSettings):
    database_url: str
    root_path: str = ""

    class Config:
        env_file = "ms.env"

settings = APPSettings()

# --- BASE DE DATOS ---
db_engine = create_engine(settings.database_url, echo=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)

def crea_db_tables():
    BaseEntity.metadata.create_all(db_engine)

def get_db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- ENTIDADES Y MODELOS (VISTA MATERIALIZADA) ---
class BaseEntity(DeclarativeBase):
    pass

class VistaPedido(BaseEntity):
    __tablename__ = "vista_pedidos"
    
    # Usamos el ID del pedido original como PK para facilitar upserts
    id_pedido: Mapped[int] = mapped_column(Integer, primary_key=True)
    
    # Datos denormalizados (aplanados)
    nombre_cliente: Mapped[str] = mapped_column(String(200), nullable=True)
    email_cliente: Mapped[str] = mapped_column(String(150), nullable=True)
    
    nombre_producto: Mapped[str] = mapped_column(String(200), nullable=True)
    categoria_producto: Mapped[str] = mapped_column(String(100), nullable=True)
    
    cantidad: Mapped[int] = mapped_column(Integer, nullable=True)
    total: Mapped[float] = mapped_column(Float, nullable=True) # Calculado: precio * cantidad
    fecha: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    estado: Mapped[str] = mapped_column(String(50), nullable=True)

    def __repr__(self) -> str:
        return f"VistaPedido(id={self.id_pedido}, cliente={self.nombre_cliente}, producto={self.nombre_producto})"

# --- LIFESPAN Y APP ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    crea_db_tables()
    yield
    pass

app = FastAPI(
    title="API Reporting (CQRS)",
    root_path=settings.root_path,
    lifespan=lifespan
)

# URL del Orquestador
ORQUESTADOR_URL = "http://info_orquestador:8003"

# --- ENDPOINTS ETL ---

@app.post("/etl/sync")
async def ejecutar_etl(db: Session = Depends(get_db_session)):
    """
    Extrae datos del Orquestador, Transforma y Carga en la Vista Materializada.
    """
    async with httpx.AsyncClient() as client:
        try:
            # 1. EXTRACT
            r = await client.get(f"{ORQUESTADOR_URL}/ordenes")
            if r.status_code != 200:
                raise HTTPException(500, "Error contactando al orquestador")
            
            datos_consolidados = r.json()
            
            contador = 0
            for item in datos_consolidados:
                pedido = item.get("pedido")
                cliente = item.get("cliente")
                producto = item.get("producto")
                
                if not pedido: continue

                # 2. TRANSFORM
                # Calcular total si tenemos datos de producto
                precio = producto.get("precio", 0) if producto else 0
                cantidad = pedido.get("cantidad", 0)
                total = precio * cantidad
                
                # 3. LOAD (Upsert manual)
                # Verificamos si ya existe para actualizar o crear
                vista = db.execute(select(VistaPedido).where(VistaPedido.id_pedido == pedido["id"])).scalar_one_or_none()
                
                if not vista:
                    vista = VistaPedido(id_pedido=pedido["id"])
                    db.add(vista)
                
                # Actualizamos campos
                if cliente:
                    vista.nombre_cliente = f"{cliente.get('nombre', '')} {cliente.get('apellido', '')}".strip()
                    vista.email_cliente = cliente.get("email")
                
                if producto:
                    vista.nombre_producto = producto.get("nombre")
                    vista.categoria_producto = producto.get("categoria")
                
                vista.cantidad = cantidad
                vista.total = total
                vista.estado = pedido.get("estado")
                
                # Fecha: parsear string a datetime si es necesario
                fecha_str = pedido.get("fecha")
                if fecha_str:
                    try:
                        vista.fecha = datetime.fromisoformat(fecha_str)
                    except:
                        pass # Dejar null o usar now()
                
                contador += 1
            
            db.commit()
            return {"mensaje": "ETL completado", "registros_procesados": contador}
            
        except Exception as e:
            db.rollback()
            raise HTTPException(500, f"Fallo en ETL: {str(e)}")

# --- ENDPOINTS DE REPORTING (READ MODEL) ---

@app.get("/reportes/ventas")
def reporte_ventas_por_producto(db: Session = Depends(get_db_session)):
    """Top productos más vendidos"""
    query = text("""
        SELECT nombre_producto, SUM(cantidad) as total_vendido, SUM(total) as ingresos
        FROM vista_pedidos
        WHERE nombre_producto IS NOT NULL
        GROUP BY nombre_producto
        ORDER BY total_vendido DESC
    """)
    result = db.execute(query).fetchall()
    return [{"producto": row[0], "unidades": row[1], "ingresos": row[2]} for row in result]

@app.get("/reportes/clientes")
def reporte_mejores_clientes(db: Session = Depends(get_db_session)):
    """Clientes con más compras"""
    query = text("""
        SELECT nombre_cliente, COUNT(*) as numero_pedidos, SUM(total) as total_gastado
        FROM vista_pedidos
        WHERE nombre_cliente IS NOT NULL
        GROUP BY nombre_cliente
        ORDER BY total_gastado DESC
    """)
    result = db.execute(query).fetchall()
    return [{"cliente": row[0], "pedidos": row[1], "gastado": row[2]} for row in result]

if __name__ == "__main__":
    uvicorn.run(app="api_reporting:app", host="0.0.0.0", port=8000, reload=True)
