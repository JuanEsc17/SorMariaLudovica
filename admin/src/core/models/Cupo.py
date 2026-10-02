from datetime import datetime
import enum

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import db, BaseModel

class tipoComidaEnum(enum.Enum):
    desayuno = "desayuno"
    almuerzo = "almuerzo"
    merienda = "merienda"
    cena = "cena"


class Cupo(BaseModel):
    """Cantidad máxima de comensales regulares por sector y tipo de comida."""

    __tablename__ = "cupos"

    id_cupo: Mapped[int] = mapped_column(primary_key=True)

    sector_id: Mapped[int] = mapped_column(ForeignKey("sectors.id", ondelete="RESTRICT"), nullable=False)
    tipo_comida: Mapped[tipoComidaEnum] = mapped_column(nullable=False)  # 'desayuno' | 'almuerzo' | 'merienda' | 'cena'
    cantidad: Mapped[int] = mapped_column(nullable=False)
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    fecha_modificacion: Mapped[datetime] = mapped_column( DateTime(timezone=True), default=func.now(), onupdate=func.now())
    
    #relaciones
    sector: Mapped["Sector"] = relationship()

    def __repr__(self) -> str:
        return (
            f"<Cupo id={self.id_cupo} sector_id={self.sector_id} "
            f"tipo_comida={self.tipo_comida!r} cantidad={self.cantidad}>"
        )