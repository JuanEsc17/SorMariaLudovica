from datetime import datetime
from typing import Optional
from sqlalchemy import func, String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.core.database import BaseModel


class Personal(BaseModel):
    """Modelo para representar al personal (fijo o residente)."""

    __tablename__ = "personal"

    id: Mapped[int] = mapped_column(primary_key=True)
    dni: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    apellido: Mapped[str] = mapped_column(String(100), nullable=False)

    # FK a tipos_personal
    tipo_personal_id: Mapped[int] = mapped_column(
        ForeignKey("tipos_personal.id", ondelete="RESTRICT"), 
        nullable=False
    )
    tipo_personal: Mapped["TipoPersonal"] = relationship(back_populates="personal")

    # FK a sectores (Opcional: NULL para Residentes)
    sector_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("sectores.id", ondelete="RESTRICT"), 
        nullable=True
    )
    sector: Mapped[Optional["Sector"]] = relationship(back_populates="personal")

    # FK a tipos_menu
    tipo_menu_id: Mapped[int] = mapped_column(
        ForeignKey("tipos_menu.id", ondelete="RESTRICT"), 
        nullable=False
    )
    tipo_menu_defecto: Mapped["TipoMenu"] = relationship(back_populates="personal")

    # Estado (Baja lógica)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Fechas de auditoría
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=func.now()
    )
    fecha_modificacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=func.now(), 
        onupdate=func.now()
    )

    # Compatibilidad hacia atrás
    @property
    def id_personal(self) -> int:
        return self.id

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
    def personnel_type_id(self) -> int:
        return self.tipo_personal_id

    @property
    def personnel_type(self):
        return self.tipo_personal

    @property
    def default_menu_id(self) -> int:
        return self.tipo_menu_id

    @property
    def default_menu(self):
        return self.tipo_menu_defecto

    @property
    def active(self) -> bool:
        return self.activo

    @active.setter
    def active(self, value: bool) -> None:
        self.activo = value

    def __repr__(self) -> str:
        return f"<Personal id={self.id} dni={self.dni!r} nombre={self.nombre!r} apellido={self.apellido!r}>"

    def to_dict(self):
        return {
            "id": self.id,
            "dni": self.dni,
            "nombre": self.nombre,
            "apellido": self.apellido,
            "tipo_personal_id": self.tipo_personal_id,
            "tipo_personal": self.tipo_personal.nombre if self.tipo_personal else None,
            "sector_id": self.sector_id,
            "sector": self.sector.nombre if self.sector else None,
            "tipo_menu_id": self.tipo_menu_id,
            "tipo_menu": self.tipo_menu_defecto.nombre if self.tipo_menu_defecto else None,
            "activo": self.activo,
            "fecha_creacion": self.fecha_creacion.isoformat() if self.fecha_creacion else None,
            "fecha_modificacion": self.fecha_modificacion.isoformat() if self.fecha_modificacion else None,
        }