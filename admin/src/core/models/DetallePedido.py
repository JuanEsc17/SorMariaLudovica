import enum
from sqlalchemy import Enum
from datetime import date, datetime

from sqlalchemy import Date, DateTime,Enum, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import db, BaseModel

class tipoComidaEnum(enum.Enum):
    desayuno = "desayuno"
    almuerzo = "almuerzo"
    merienda = "merienda"
    cena = "cena"

class estadoAutorizacionEnum(enum.Enum):
    pendiente = "pendiente"
    autorizada = "autorizada"
    no_autorizada = "no_autorizada"

class condicionEnum(enum.Enum):
    regular = "regular"
    excepcion = "excepcion"


class DetallePedido(BaseModel):
    """Línea nominada de un pedido: una persona + una fecha + un tipo de comida."""

    __tablename__ = "detalle_pedido"

    id_detalle_pedido: Mapped[int] = mapped_column(primary_key=True)

    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedidos.id_pedido", ondelete="CASCADE"), nullable=False)
    persona_id: Mapped[int] = mapped_column(ForeignKey("personal.id_personal", ondelete="RESTRICT"), nullable=False)
    #conserva el sector real del pedido aunque la persona cambie de sector más adelante.
    sector_id: Mapped[int] = mapped_column(ForeignKey("sectors.id", ondelete="RESTRICT"), nullable=False)
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    tipo_comida: Mapped[tipoComidaEnum] = mapped_column(
        Enum(tipoComidaEnum), nullable=False)# 'desayuno' | 'almuerzo' | 'merienda' | 'cena' 
    tipo_menu_id: Mapped[int] = mapped_column(
        ForeignKey("menu_types.id", ondelete="RESTRICT"), nullable=False
    )
    condicion: Mapped[condicionEnum] = mapped_column(# 'regular' | 'excepcion'
        Enum(condicionEnum), nullable=False
    )
    estado_autorizacion: Mapped[estadoAutorizacionEnum] = mapped_column( # 'pendiente' | 'autorizada' | 'no_autorizada'
        Enum(estadoAutorizacionEnum), nullable=False, default=estadoAutorizacionEnum.pendiente
    )
    usuario_autorizo_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id_usuario", ondelete="RESTRICT"), nullable=True)
    fecha_autorizacion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    #relaciones
    pedido: Mapped["Pedido"] = relationship(back_populates="detalles")
    persona: Mapped["Personal"] = relationship()
    sector: Mapped["Sector"] = relationship(back_populates="detalles_pedido")
    tipo_menu: Mapped["MenuType"] = relationship()
    usuario_autorizo: Mapped["Usuario | None"] = relationship(
        foreign_keys=[usuario_autorizo_id],
    )

    def __repr__(self) -> str:
        return (
            f"<DetallePedido id={self.id_detalle_pedido} "
            f"persona_id={self.persona_id} fecha={self.fecha} "
            f"tipo_comida={self.tipo_comida!r} condicion={self.condicion!r}>"
        )