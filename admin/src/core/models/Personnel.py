from datetime import datetime
from typing import Optional
from sqlalchemy import func, String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.core.database import db, BaseModel

# Importamos las clases relacionadas para que Pylance las reconozca
from src.core.models.PersonnelType import PersonnelType
from src.core.models.Sector import Sector
from src.core.models.MenuType import MenuType

class Personnel(BaseModel):
    """Modelo para representar al personal (fijo o residente)."""
    __tablename__ = "personal"

    id: Mapped[int] = mapped_column("id_personal", primary_key=True)
    dni: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    first_name: Mapped[str] = mapped_column("nombre", String(100), nullable=False)
    last_name: Mapped[str] = mapped_column("apellido", String(100), nullable=False)

    # FK a tipos_personal
    personnel_type_id: Mapped[int] = mapped_column(
        "tipo_personal_id", 
        ForeignKey("tipos_personal.id_tipo_personal"), 
        nullable=False
    )
    personnel_type: Mapped["PersonnelType"] = relationship("PersonnelType")

    # FK a sectores (Opcional: NULL para Residentes)
    sector_id: Mapped[Optional[int]] = mapped_column(
        "sector_id", 
        ForeignKey("sectores.id_sector"), 
        nullable=True
    )
    sector: Mapped[Optional["Sector"]] = relationship("Sector")

    # FK a tipos_menu
    default_menu_id: Mapped[int] = mapped_column(
        "tipo_menu_id", 
        ForeignKey("tipos_menu.id_tipo_menu"), 
        nullable=False
    )
    default_menu: Mapped["MenuType"] = relationship("MenuType")

    # Estado (Baja lógica)
    active: Mapped[bool] = mapped_column("activo", Boolean, default=True, nullable=False)

    # Fechas de auditoría
    created_at: Mapped[datetime] = mapped_column(
        "fecha_creacion", 
        DateTime(timezone=True), 
        default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        "fecha_modificacion", 
        DateTime(timezone=True), 
        default=func.now(), 
        onupdate=func.now()
    )