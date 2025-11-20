from sqlalchemy import String, Integer, Float, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class BaseEntity(DeclarativeBase):
    pass

#LA CLASE ALMACEN ES LA ENTIDAD  (CLASE QUE REPRESENTA LA TABLA EN LA BASE DE DATOS)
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

#InfoAlmacenRequest REPRESENTA LA ENTIDAD DE SOLICITUD ( LA INFORMACION QUE VIAJA ENTRE LA API Y EL CLIENTE )
class InfoAlmacenRequest(BaseModel):
    nombre: str
    descripcion: str
    precio: float
    stock: int
    categoria: str

#InfoAlmacenDTO REPRESENTA LA ENTIDAD COMPLETA DE TRANSDERENCIA ( LA INFORMACION QUE VIAJA ENTRE LA BBDD Y LA API )
class InfoAlmacenDTO(BaseModel):
    id: int
    nombre: str
    descripcion: str
    precio: float
    stock: int
    categoria: str

#OBJETO RESPUESTA ( AGRUPA O ESTRUCTURA  LAS RESPUESTAS MAS GRANDES)

class ListaProductosResponse(BaseModel):
    productos: list[InfoAlmacenDTO]

#--- INICIALIZACION DEL ORM --- 
