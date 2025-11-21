from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import String, Integer, Float, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session, sessionmaker
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from contextlib import asynccontextmanager
import uvicorn

# --- CONFIGURACIÓN ---
class APPSettings(BaseSettings):
    database_url: str = "postgresql://mi_pg_user:mi_pg_password@db_almacen:5432/mi_pg_db"
    root_path: str = ""

    class Config:
        env_file = "ms.env" # Busca el archivo en el directorio actual o raiz

settings = APPSettings()

# --- BASE DE DATOS ---
# Usamos settings.database_url para conectar
db_almacenes_engine = create_engine(settings.database_url, echo=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_almacenes_engine)

def crea_db_almacenes_tables():
    BaseEntity.metadata.create_all(db_almacenes_engine)

def get_db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- ENTIDADES Y MODELOS ---
class BaseEntity(DeclarativeBase):
    pass

# LA CLASE ALMACEN ES LA ENTIDAD (CLASE QUE REPRESENTA LA TABLA EN LA BASE DE DATOS)
class Almacen(BaseEntity):
    __tablename__ = "almacen"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, nullable=True)
    precio: Mapped[float] = mapped_column(Float, nullable=False)
    stock: Mapped[int] = mapped_column(Integer, nullable=False)
    categoria: Mapped[str] = mapped_column(String(50), nullable=True)

    def __repr__(self) -> str:
        return f"almacen(id={self.id}, nombre={self.nombre}, precio={self.precio}, stock={self.stock}, categoria={self.categoria})"

# InfoAlmacenRequest REPRESENTA LA ENTIDAD DE SOLICITUD
class InfoAlmacenRequest(BaseModel):
    nombre: str
    descripcion: str
    precio: float
    stock: int
    categoria: str

# InfoAlmacenDTO REPRESENTA LA ENTIDAD COMPLETA DE TRANSFERENCIA
class InfoAlmacenDTO(BaseModel):
    id: int
    nombre: str
    descripcion: str
    precio: float
    stock: int
    categoria: str

# OBJETO RESPUESTA
class ListaProductosResponse(BaseModel):
    productos: list[InfoAlmacenDTO]

def almacen_entity_to_dto(entity: Almacen) -> InfoAlmacenDTO:
    return InfoAlmacenDTO(
        id=entity.id, 
        nombre=entity.nombre,
        descripcion=entity.descripcion,
        precio=entity.precio,
        stock=entity.stock,
        categoria=entity.categoria
    )

# --- LIFESPAN Y APP ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Inicio
    crea_db_almacenes_tables()
    yield
    # Final
    pass

app = FastAPI(
    title="API Almacén",
    root_path=settings.root_path,
    lifespan=lifespan
)

# --- ENDPOINTS CRUD ---

@app.get("/almacen/productos", response_model=ListaProductosResponse)
def listar_productos(db: Session = Depends(get_db_session)):
    productos = db.execute(select(Almacen)).scalars().all()
    lista_dto = [almacen_entity_to_dto(p) for p in productos]
    return ListaProductosResponse(productos=lista_dto)

@app.get("/almacen/productos/{id}", response_model=InfoAlmacenDTO)
def obtener_producto(id: int, db: Session = Depends(get_db_session)):
    producto = db.execute(select(Almacen).where(Almacen.id == id)).scalar_one_or_none()
    if producto is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return almacen_entity_to_dto(producto)

@app.post("/almacen/productos", response_model=InfoAlmacenDTO, status_code=201)
def crear_producto(request: InfoAlmacenRequest, db: Session = Depends(get_db_session)):
    nuevo_producto = Almacen(
        nombre=request.nombre,
        descripcion=request.descripcion,
        precio=request.precio,
        stock=request.stock,
        categoria=request.categoria
    )
    db.add(nuevo_producto)
    db.commit()
    db.refresh(nuevo_producto)
    return almacen_entity_to_dto(nuevo_producto)

@app.put("/almacen/productos/{id}", response_model=InfoAlmacenDTO)
def actualizar_producto(id: int, request: InfoAlmacenRequest, db: Session = Depends(get_db_session)):
    producto = db.execute(select(Almacen).where(Almacen.id == id)).scalar_one_or_none()
    if producto is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    
    producto.nombre = request.nombre
    producto.descripcion = request.descripcion
    producto.precio = request.precio
    producto.stock = request.stock
    producto.categoria = request.categoria
    
    db.commit()
    db.refresh(producto)
    return almacen_entity_to_dto(producto)

@app.delete("/almacen/productos/{id}", status_code=204)
def eliminar_producto(id: int, db: Session = Depends(get_db_session)):
    producto = db.execute(select(Almacen).where(Almacen.id == id)).scalar_one_or_none()
    if producto is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    
    db.delete(producto)
    db.commit()
    return None

if __name__ == "__main__":
    # IMPORTANTE: app="api_almacen:app" para que uvicorn encuentre la instancia
    uvicorn.run(app="api_almacen:app", host="0.0.0.0", port=8000, reload=True)
