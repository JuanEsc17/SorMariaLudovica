import enum
from datetime import date, datetime
from typing import Optional, List
from sqlalchemy import Date, DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import BaseModel


class PeriodicidadEnum(enum.Enum):
    diaria = "diaria"
    semanal = "semanal"
    mensual = "mensual"


class EstadoPedidoEnum(enum.Enum):
    confirmado = "confirmado"
    autorizado = "autorizado"
    rechazado = "rechazado"


class Pedido(BaseModel):
    """Cabecera de un pedido de comidas cargado por un Jefe de Servicio."""

    __tablename__ = "pedidos"

    id: Mapped[int] = mapped_column(primary_key=True)
    sector_id: Mapped[int] = mapped_column(
        ForeignKey("sectores.id", ondelete="RESTRICT"), nullable=False
    )
    usuario_creador_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False
    )
    periodicidad: Mapped[PeriodicidadEnum] = mapped_column(
        Enum(PeriodicidadEnum, name="periodicidad_pedido_enum"),
        nullable=False,
        default=PeriodicidadEnum.diaria,
    )
    fecha_desde: Mapped[date] = mapped_column(Date, nullable=False)
    fecha_hasta: Mapped[date] = mapped_column(Date, nullable=False)
    estado: Mapped[EstadoPedidoEnum] = mapped_column(
        Enum(EstadoPedidoEnum, name="estado_pedido_enum"),
        nullable=False,
        default=EstadoPedidoEnum.confirmado,
    )
    motivo_rechazo: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    usuario_autorizador_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=True
    )
    fecha_autorizacion: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now()
    )
    fecha_modificacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now()
    )

    # Relaciones
    sector: Mapped["Sector"] = relationship(back_populates="pedidos")
    creador: Mapped["Usuario"] = relationship(foreign_keys=[usuario_creador_id])
    autorizador: Mapped[Optional["Usuario"]] = relationship(
        foreign_keys=[usuario_autorizador_id]
    )
    detalles: Mapped[List["DetallePedido"]] = relationship(
        back_populates="pedido",
        cascade="all, delete-orphan",
    )

    # Compatibilidad
    @property
    def id_pedido(self) -> int:
        return self.id

    def __repr__(self) -> str:
        return (
            f"<Pedido id={self.id} sector_id={self.sector_id} "
            f"estado={self.estado!r}>"
        )