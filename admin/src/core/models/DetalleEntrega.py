from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import BaseModel


class DetalleEntrega(BaseModel):
    """Detalle de comidas autorizadas entregadas."""

    __tablename__ = "detalles_entrega"

    id: Mapped[int] = mapped_column(primary_key=True)

    entrega_id: Mapped[int] = mapped_column(
        ForeignKey("entregas.id", ondelete="CASCADE"), nullable=False
    )

    # Garantiza que una solicitud de comida sólo pueda entregarse una única vez
    detalle_pedido_id: Mapped[int] = mapped_column(
        ForeignKey("detalles_pedido.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )

    # Relaciones
    entrega: Mapped["Entrega"] = relationship(back_populates="detalles")
    detalle_pedido: Mapped["DetallePedido"] = relationship(
        back_populates="detalles_entrega"
    )

    # Compatibilidad hacia atrás
    @property
    def delivery_id(self) -> int:
        return self.entrega_id

    @delivery_id.setter
    def delivery_id(self, value: int) -> None:
        self.entrega_id = value

    @property
    def meal_request_detail_id(self) -> int:
        return self.detalle_pedido_id

    @meal_request_detail_id.setter
    def meal_request_detail_id(self, value: int) -> None:
        self.detalle_pedido_id = value

    @property
    def delivery(self):
        return self.entrega

    @property
    def meal_request_detail(self):
        return self.detalle_pedido

    def __repr__(self) -> str:
        return (
            f"<DetalleEntrega id={self.id} entrega_id={self.entrega_id} "
            f"detalle_pedido_id={self.detalle_pedido_id}>"
        )