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
        """Compatibilidad hacia atrás: devuelve el id de la entrega."""
        return self.entrega_id

    @delivery_id.setter
    def delivery_id(self, value: int) -> None:
        """Compatibilidad hacia atrás: establece el id de la entrega."""
        self.entrega_id = value

    @property
    def meal_request_detail_id(self) -> int:
        """Compatibilidad hacia atrás: devuelve el id del detalle de la solicitud de comida."""
        return self.detalle_pedido_id

    @meal_request_detail_id.setter
    def meal_request_detail_id(self, value: int) -> None:
        """Compatibilidad hacia atrás: establece el id del detalle de la solicitud de comida."""
        self.detalle_pedido_id = value

    @property
    def delivery(self):
        """Compatibilidad hacia atrás: devuelve la entrega asociada."""
        return self.entrega

    @property
    def meal_request_detail(self):
        """Compatibilidad hacia atrás: devuelve el detalle de la solicitud de comida asociada."""
        return self.detalle_pedido

    def __repr__(self) -> str:
        """Representación en cadena del objeto DetalleEntrega."""
        return (
            f"<DetalleEntrega id={self.id} entrega_id={self.entrega_id} "
            f"detalle_pedido_id={self.detalle_pedido_id}>"
        )