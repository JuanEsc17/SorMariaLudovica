from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import BaseModel


class RegistroOperacion(BaseModel):
    """Registro de auditoría de las operaciones realizadas por los usuarios."""

    __tablename__ = "registro_operaciones"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Usuario que realizó la operación
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False
    )

    tipo_operacion: Mapped[str] = mapped_column(String(50), nullable=False)
    tabla_afectada: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    id_registro: Mapped[Optional[int]] = mapped_column(nullable=True)
    fecha_hora: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=func.now()
    )
    descripcion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relaciones
    usuario: Mapped["Usuario"] = relationship(foreign_keys=[usuario_id])

    # Compatibilidad con el nombre de la PK del script SQL
    @property
    def id_operacion(self) -> int:
        """Devuelve el identificador de la operación."""
        return self.id

    def __repr__(self) -> str:
        """Representación legible del registro de operación."""
        return (
            f"<RegistroOperacion id={self.id} usuario_id={self.usuario_id} "
            f"tipo_operacion={self.tipo_operacion!r} tabla_afectada={self.tabla_afectada!r} "
            f"id_registro={self.id_registro} fecha_hora={self.fecha_hora}>"
        )
