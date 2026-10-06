from datetime import datetime
from typing import List
from sqlalchemy import func, String, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import BaseModel


class TipoPersonal(BaseModel):
    """Catálogo predefinido de tipos de personal (Residente, Personal Fijo)."""

    __tablename__ = "tipos_personal"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    # Relaciones
    personal: Mapped[List["Personal"]] = relationship(back_populates="tipo_personal")

    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "fecha_creacion": self.fecha_creacion
        }

    @property
    def name(self) -> str:
        return self.nombre

    @name.setter
    def name(self, value: str) -> None:
        self.nombre = value

    def __repr__(self) -> str:
        return f"<TipoPersonal id={self.id} nombre={self.nombre!r}>"
