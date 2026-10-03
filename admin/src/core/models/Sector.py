from datetime import datetime
from sqlalchemy import func, String, Text, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.core.database import db, BaseModel
# Esto va a tener relacion 1 a N con jefes de servicio, personal, pedidos y cupos.

class Sector(BaseModel):
    """Representa un sector o servicio del hospital."""
    __tablename__ = "sectors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

    pedidos: Mapped[list["Pedido"]] = relationship(back_populates="sector")
    detalles_pedido: Mapped[list["DetallePedido"]] = relationship(back_populates="sector")