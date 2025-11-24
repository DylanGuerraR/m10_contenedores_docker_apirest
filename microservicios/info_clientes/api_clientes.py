from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import String, Integer, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session, sessionmaker
from pydantic import BaseModel, EmailStr, field_serializer
from pydantic_settings import BaseSettings
from contextlib import asynccontextmanager
import uvicorn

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

class Cliente(BaseEntity):
    __tablename__ = "cliente"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    apellido: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    direccion: Mapped[str] = mapped_column(Text, nullable=True)
    telefono: Mapped[str] = mapped_column(String(20), nullable=True)

    def __repr__(self) -> str:
        return f"Cliente(id={self.id}, nombre={self.nombre}, email={self.email})"

class ClienteRequest(BaseModel):
    nombre: str
    apellido: str
    email: EmailStr
    direccion: str
    telefono: str

class ClienteDTO(BaseModel):
    id: int
    nombre: str
    apellido: str
    email: EmailStr
    direccion: str
    telefono: str

    @field_serializer("email")
    def mask_email(self, value):
        user, domain = value.split("@")
        masked = user[:2] + "*" * max(0, len(user)-2)
        return f"{masked}@{domain}"

class ListaClientesResponse(BaseModel):
    clientes: list[ClienteDTO]



def cliente_entity_to_dto(entity: Cliente) -> ClienteDTO:
    return ClienteDTO(
        id=entity.id, 
        nombre=entity.nombre,
        apellido=entity.apellido,
        email=entity.email,
        direccion=entity.direccion,
        telefono=entity.telefono
    )

# --- LIFESPAN Y APP ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    crea_db_tables()
    yield
    pass

app = FastAPI(
    title="API Clientes",
    root_path=settings.root_path,
    lifespan=lifespan
)

# --- ENDPOINTS CRUD ---

@app.get("/clientes", response_model=ListaClientesResponse)
def listar_clientes(db: Session = Depends(get_db_session)):
    clientes = db.execute(select(Cliente)).scalars().all()
    lista_dto = [cliente_entity_to_dto(c) for c in clientes]
    return ListaClientesResponse(clientes=lista_dto)

@app.get("/clientes/{id}", response_model=ClienteDTO)
def obtener_cliente(id: int, db: Session = Depends(get_db_session)):
    cliente = db.execute(select(Cliente).where(Cliente.id == id)).scalar_one_or_none()
    if cliente is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return cliente_entity_to_dto(cliente)

@app.post("/clientes", response_model=ClienteDTO, status_code=201)
def crear_cliente(request: ClienteRequest, db: Session = Depends(get_db_session)):
    # Verificar si el email ya existe
    existe = db.execute(select(Cliente).where(Cliente.email == request.email)).scalar_one_or_none()
    if existe:
        raise HTTPException(status_code=400, detail="El email ya está registrado")

    nuevo_cliente = Cliente(
        nombre=request.nombre,
        apellido=request.apellido,
        email=request.email,
        direccion=request.direccion,
        telefono=request.telefono
    )
    db.add(nuevo_cliente)
    db.commit()
    db.refresh(nuevo_cliente)
    return cliente_entity_to_dto(nuevo_cliente)

@app.put("/clientes/{id}", response_model=ClienteDTO)
def actualizar_cliente(id: int, request: ClienteRequest, db: Session = Depends(get_db_session)):
    cliente = db.execute(select(Cliente).where(Cliente.id == id)).scalar_one_or_none()
    if cliente is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    
    cliente.nombre = request.nombre
    cliente.apellido = request.apellido
    cliente.email = request.email
    cliente.direccion = request.direccion
    cliente.telefono = request.telefono
    
    db.commit()
    db.refresh(cliente)
    return cliente_entity_to_dto(cliente)

@app.delete("/clientes/{id}", status_code=204)
def eliminar_cliente(id: int, db: Session = Depends(get_db_session)):
    cliente = db.execute(select(Cliente).where(Cliente.id == id)).scalar_one_or_none()
    if cliente is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    
    db.delete(cliente)
    db.commit()
    return None

if __name__ == "__main__":
    uvicorn.run(app="api_clientes:app", host="0.0.0.0", port=8000, reload=True)
