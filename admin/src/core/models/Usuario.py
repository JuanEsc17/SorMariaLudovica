from datetime import datetime
from typing import Optional
from sqlalchemy import Boolean, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import BaseModel


class Usuario(BaseModel):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    apellido: Mapped[str] = mapped_column(String(100), nullable=False)
    dni: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    password: Mapped[str] = mapped_column(String(255), nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    rol_id: Mapped[int] = mapped_column(
        ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False
    )
    sector_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("sectores.id", ondelete="RESTRICT"), nullable=True
    )

    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now()
    )
    fecha_modificacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now()
    )

    # Relaciones
    rol: Mapped["Rol"] = relationship(back_populates="usuarios")
    sector: Mapped[Optional["Sector"]] = relationship(back_populates="usuarios")

    def tiene_permiso(self, nombre: str) -> bool:
        """Indica si el rol del usuario incluye el permiso indicado."""
        return any(p.nombre == nombre for p in self.rol.permisos)

    @property
    def es_administrador(self) -> bool:
        """True si el usuario tiene rol Administrador."""
        return self.rol.nombre == "Administrador"

    # Compatibilidad con código previo en inglés
    @property
    def first_name(self) -> str:
        return self.nombre

    @first_name.setter
    def first_name(self, value: str) -> None:
        self.nombre = value

    @property
    def last_name(self) -> str:
        return self.apellido

    @last_name.setter
    def last_name(self, value: str) -> None:
        self.apellido = value

    @property
    def enabled(self) -> bool:
        return self.activo

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self.activo = value

    @property
    def role_id(self) -> int:
        return self.rol_id

    @property
    def role(self):
        return self.rol

    def tiene_permiso(self, nombre_permiso: str) -> bool:
        """Verifica si el usuario tiene asignado un permiso específico a través de su rol."""
        if not self.activo or not self.rol:
            return False
        return any(p.name == nombre_permiso for p in self.rol.permisos)

    def __repr__(self) -> str:
        return (
            f"<Usuario id={self.id} email={self.email!r} "
            f"nombre={self.nombre!r} {self.apellido!r} rol_id={self.rol_id}>"
        )