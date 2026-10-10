import enum
from datetime import date, datetime
from typing import Optional, List
from sqlalchemy import Date, DateTime, Enum, ForeignKey, func,UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import BaseModel

class TipoComidaEnum(enum.Enum):
    desayuno = "desayuno"
    almuerzo = "almuerzo"
    merienda = "merienda"
    cena = "cena"


class EstadoAutorizacionEnum(enum.Enum):
    pendiente = "pendiente"
    autorizada = "autorizada"
    no_autorizada = "no_autorizada"


class CondicionEnum(enum.Enum):
    regular = "regular"
    excepcion = "excepcion"


# Aliases para compatibilidad hacia atrás
tipoComidaEnum = TipoComidaEnum
estadoAutorizacionEnum = EstadoAutorizacionEnum
condicionEnum = CondicionEnum


class DetallePedido(BaseModel):
    """Línea nominada de un pedido: una persona + una fecha + un tipo de comida."""

    __tablename__ = "detalles_pedido"
    #no se repitan solicitudes de comida para la misma persona, sector, fecha y tipo de comida
    __table_args__ = (
        UniqueConstraint(
            "personal_id", "sector_id", "fecha", "tipo_comida",
            name="uq_detalle_persona_sector_fecha_comida",
        ),
    )
    
    id: Mapped[int] = mapped_column(primary_key=True)

    pedido_id: Mapped[int] = mapped_column(
        ForeignKey("pedidos.id", ondelete="CASCADE"), nullable=False
    )
    personal_id: Mapped[int] = mapped_column(
        ForeignKey("personal.id", ondelete="RESTRICT"), nullable=False
    )
    sector_id: Mapped[int] = mapped_column(
        ForeignKey("sectores.id", ondelete="RESTRICT"), nullable=False
    )
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    tipo_comida: Mapped[TipoComidaEnum] = mapped_column(
        Enum(TipoComidaEnum, name="tipo_comida_enum"), nullable=False
    )
    tipo_menu_id: Mapped[int] = mapped_column(
        ForeignKey("tipos_menu.id", ondelete="RESTRICT"), nullable=False
    )
    condicion: Mapped[CondicionEnum] = mapped_column(
        Enum(CondicionEnum, name="condicion_comida_enum"), nullable=False
    )
    estado_autorizacion: Mapped[EstadoAutorizacionEnum] = mapped_column(
        Enum(EstadoAutorizacionEnum, name="estado_autorizacion_enum"),
        nullable=False,
        default=EstadoAutorizacionEnum.pendiente,
    )
    usuario_autorizador_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=True
    )
    fecha_autorizacion: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relaciones
    pedido: Mapped["Pedido"] = relationship(back_populates="detalles")
    personal: Mapped["Personal"] = relationship()
    sector: Mapped["Sector"] = relationship(back_populates="detalles_pedido")
    tipo_menu: Mapped["TipoMenu"] = relationship()
    usuario_autorizador: Mapped[Optional["Usuario"]] = relationship(
        foreign_keys=[usuario_autorizador_id]
    )
    detalles_entrega: Mapped[List["DetalleEntrega"]] = relationship(
        back_populates="detalle_pedido"
    )

    # Compatibilidad con nombres de atributos previos
    @property
    def id_detalle_pedido(self) -> int:
        return self.id

    @property
    def persona_id(self) -> int:
        return self.personal_id

    @persona_id.setter
    def persona_id(self, value: int) -> None:
        self.personal_id = value

    @property
    def persona(self):
        return self.personal

    @property
    def usuario_autorizo_id(self) -> Optional[int]:
        return self.usuario_autorizador_id

    @usuario_autorizo_id.setter
    def usuario_autorizo_id(self, value: Optional[int]) -> None:
        self.usuario_autorizador_id = value

    @property
    def usuario_autorizo(self):
        return self.usuario_autorizador

    def __repr__(self) -> str:
        return (
            f"<DetallePedido id={self.id} "
            f"personal_id={self.personal_id} fecha={self.fecha} "
            f"tipo_comida={self.tipo_comida!r} condicion={self.condicion!r}>"
        )