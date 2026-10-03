from datetime import datetime
from sqlalchemy import DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import BaseModel
from src.core.models.DetallePedido import TipoComidaEnum


class Cupo(BaseModel):
    """Cantidad máxima de comensales regulares por sector y tipo de comida."""

    __tablename__ = "cupos"

    id: Mapped[int] = mapped_column(primary_key=True)

    sector_id: Mapped[int] = mapped_column(
        ForeignKey("sectores.id", ondelete="RESTRICT"), nullable=False
    )
    tipo_comida: Mapped[TipoComidaEnum] = mapped_column(
        Enum(TipoComidaEnum, name="tipo_comida_enum"), nullable=False
    )
    cantidad: Mapped[int] = mapped_column(nullable=False)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now()
    )
    fecha_modificacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now()
    )

    # Relaciones
    sector: Mapped["Sector"] = relationship(back_populates="cupos")

    # Compatibilidad
    @property
    def id_cupo(self) -> int:
        return self.id

    def __repr__(self) -> str:
        return (
            f"<Cupo id={self.id} sector_id={self.sector_id} "
            f"tipo_comida={self.tipo_comida!r} cantidad={self.cantidad}>"
        )