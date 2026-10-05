from datetime import datetime
from typing import Optional, List
from sqlalchemy import func, String, Text, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.core.database import BaseModel


class Sector(BaseModel):
    """Representa un sector o servicio del hospital."""

    __tablename__ = "sectores"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    descripcion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    fecha_modificacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now()
    )

    # Relaciones
    usuarios: Mapped[List["Usuario"]] = relationship(back_populates="sector")
    personal: Mapped[List["Personal"]] = relationship(back_populates="sector")
    pedidos: Mapped[List["Pedido"]] = relationship(back_populates="sector")
    detalles_pedido: Mapped[List["DetallePedido"]] = relationship(back_populates="sector")
    cupos: Mapped[List["Cupo"]] = relationship(back_populates="sector")

    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "activo": self.activo,
            "fecha_creacion": self.fecha_creacion,
            "fecha_modificacion": self.fecha_modificacion,
        }

    # Compatibilidad
    @property
    def name(self) -> str:
        return self.nombre

    @name.setter
    def name(self, value: str) -> None:
        self.nombre = value

    @property
    def description(self) -> Optional[str]:
        return self.descripcion

    @description.setter
    def description(self, value: Optional[str]) -> None:
        self.descripcion = value

    @property
    def is_active(self) -> bool:
        return self.activo

    @is_active.setter
    def is_active(self, value: bool) -> None:
        self.activo = value

    def __repr__(self) -> str:
        return f"<Sector id={self.id} nombre={self.nombre!r} activo={self.activo}>"