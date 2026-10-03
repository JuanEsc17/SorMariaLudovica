import enum
from sqlalchemy import Enum
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import db, BaseModel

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

    id_pedido: Mapped[int] = mapped_column(primary_key=True)
    sector_id: Mapped[int] = mapped_column(ForeignKey("sectors.id", ondelete="RESTRICT"), nullable=False)
    usuario_creador_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id_usuario", ondelete="RESTRICT"), nullable=False) 
    periodicidad: Mapped[PeriodicidadEnum] = mapped_column(
        Enum(PeriodicidadEnum), nullable=False, default=PeriodicidadEnum.diaria # 'diaria' | 'semanal' | 'mensual'
    )
    fecha_desde: Mapped[date] = mapped_column(Date, nullable=False)
    fecha_hasta: Mapped[date] = mapped_column(Date, nullable=False)
    estado: Mapped[EstadoPedidoEnum] = mapped_column(
        Enum(EstadoPedidoEnum), nullable=False, default=EstadoPedidoEnum.confirmado # 'confirmado' | 'autorizado' | 'rechazado'
    )
    motivo_rechazo: Mapped[str | None] = mapped_column(Text, nullable=True)
    usuario_autorizador_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id_usuario", ondelete="RESTRICT"), nullable=True)
    fecha_autorizacion: Mapped[datetime | None] = mapped_column( DateTime(timezone=True), nullable=True)
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now()) 
    fecha_modificacion: Mapped[datetime] = mapped_column( DateTime(timezone=True), default=func.now(), onupdate=func.now())

    #relaciones
    sector: Mapped["Sector"] = relationship(back_populates="pedidos")

    creador: Mapped["Usuario"] = relationship(
        foreign_keys=[usuario_creador_id],
    )
    autorizador: Mapped["Usuario | None"] = relationship(
        foreign_keys=[usuario_autorizador_id],
    )

    detalles: Mapped[list["DetallePedido"]] = relationship(
        back_populates="pedido",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<Pedido id={self.id_pedido} sector_id={self.sector_id} "
            f"estado={self.estado!r}>"
        )