from typing import List
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import BaseModel


class Rol(BaseModel):
    """Rol del sistema. Cada usuario tiene exactamente un rol.
    Ids esperados al ejecutar el seed sobre una tabla vacía:
        1: Administrador
        2: Servicio de Alimentacion
        3: Sector Comedor
        4: Jefe de Servicio
    """

    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)

    # Relaciones
    usuarios: Mapped[List["Usuario"]] = relationship(back_populates="rol")
    # "rol_permiso" es el NOMBRE DE LA TABLA intermedia (ver Permiso.py).
    permisos: Mapped[List["Permiso"]] = relationship(
        secondary="rol_permiso", back_populates="roles"
    )

    # Dentro de la clase Rol:
    permisos: Mapped[List["Permiso"]] = relationship(
        "Permiso",
        secondary="role_permission",
        back_populates="roles"
    )


    @property
    def name(self) -> str:
        return self.nombre

    @name.setter
    def name(self, value: str) -> None:
        self.nombre = value

    @property
    def users(self) -> List["Usuario"]:
        return self.usuarios

    def __repr__(self) -> str:
        return f"<Rol id={self.id} nombre={self.nombre!r}>"