from datetime import datetime
from typing import List
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.core.database import BaseModel

rol_permiso = Table(
    "rol_permiso",
    BaseModel.metadata,
    Column("rol_id", ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column(
        "permiso_id", ForeignKey("permisos.id", ondelete="CASCADE"), primary_key=True
    ),
)


class Permiso(BaseModel):
    __tablename__ = "permisos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now()
    )
    fecha_modificacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now()
    )

    roles: Mapped[List["Rol"]] = relationship(
        secondary=rol_permiso, back_populates="permisos"
    )

    @property
    def name(self) -> str:
        return self.nombre

    @name.setter
    def name(self, value: str) -> None:
        self.nombre = value

    def __repr__(self) -> str:
        return f"<Permiso id={self.id} nombre={self.nombre!r}>"
