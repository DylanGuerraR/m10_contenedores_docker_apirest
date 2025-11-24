from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import String, Integer, Float, DateTime, create_engine, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session, sessionmaker
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from contextlib import asynccontextmanager
import uvicorn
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

# --- ENTIDADES Y MODELOS ---
class BaseEntity(DeclarativeBase):
    pass

class Pedido(BaseEntity):
    __tablename__ = "pedido"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_cliente: Mapped[int] = mapped_column(Integer, nullable=False)
    id_producto: Mapped[int] = mapped_column(Integer, nullable=False)
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    fecha: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    estado: Mapped[str] = mapped_column(String(50), default="pendiente")

    def __repr__(self) -> str:
        return f"Pedido(id={self.id}, cliente={self.id_cliente}, producto={self.id_producto})"

class PedidoRequest(BaseModel):
    id_cliente: int
    id_producto: int
    cantidad: int
    estado: str = "pendiente"

class PedidoDTO(BaseModel):
    id: int
    id_cliente: int
    id_producto: int
    cantidad: int
    fecha: datetime
    estado: str

class ListaPedidosResponse(BaseModel):
    pedidos: list[PedidoDTO]

def pedido_entity_to_dto(entity: Pedido) -> PedidoDTO:
    return PedidoDTO(
        id=entity.id, 
        id_cliente=entity.id_cliente,
        id_producto=entity.id_producto,
        cantidad=entity.cantidad,
        fecha=entity.fecha,
        estado=entity.estado
    )

# --- LIFESPAN Y APP ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    crea_db_tables()
    yield
    pass

app = FastAPI(
    title="API Pedidos",
    root_path=settings.root_path,
    lifespan=lifespan
)

# --- ENDPOINTS CRUD ---

@app.get("/pedidos", response_model=ListaPedidosResponse)
def listar_pedidos(db: Session = Depends(get_db_session)):
    pedidos = db.execute(select(Pedido)).scalars().all()
    lista_dto = [pedido_entity_to_dto(p) for p in pedidos]
    return ListaPedidosResponse(pedidos=lista_dto)

@app.get("/pedidos/{id}", response_model=PedidoDTO)
def obtener_pedido(id: int, db: Session = Depends(get_db_session)):
    pedido = db.execute(select(Pedido).where(Pedido.id == id)).scalar_one_or_none()
    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return pedido_entity_to_dto(pedido)

@app.post("/pedidos", response_model=PedidoDTO, status_code=201)
def crear_pedido(request: PedidoRequest, db: Session = Depends(get_db_session)):
    nuevo_pedido = Pedido(
        id_cliente=request.id_cliente,
        id_producto=request.id_producto,
        cantidad=request.cantidad,
        estado=request.estado
    )
    db.add(nuevo_pedido)
    db.commit()
    db.refresh(nuevo_pedido)
    return pedido_entity_to_dto(nuevo_pedido)

@app.put("/pedidos/{id}", response_model=PedidoDTO)
def actualizar_pedido(id: int, request: PedidoRequest, db: Session = Depends(get_db_session)):
    pedido = db.execute(select(Pedido).where(Pedido.id == id)).scalar_one_or_none()
    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    
    pedido.id_cliente = request.id_cliente
    pedido.id_producto = request.id_producto
    pedido.cantidad = request.cantidad
    pedido.estado = request.estado
    
    db.commit()
    db.refresh(pedido)
    return pedido_entity_to_dto(pedido)

@app.delete("/pedidos/{id}", status_code=204)
def eliminar_pedido(id: int, db: Session = Depends(get_db_session)):
    pedido = db.execute(select(Pedido).where(Pedido.id == id)).scalar_one_or_none()
    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    
    db.delete(pedido)
    db.commit()
    return None

if __name__ == "__main__":
    uvicorn.run(app="api_pedidos:app", host="0.0.0.0", port=8000, reload=True)
