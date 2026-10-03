from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import db, BaseModel


class DeliveryDetail(BaseModel):
    """Detalle de comidas autorizadas entregadas."""

    __tablename__ = "detalles_entrega"

    id: Mapped[int] = mapped_column(primary_key=True)

    delivery_id: Mapped[int] = mapped_column(
        ForeignKey("entrega.id", ondelete="CASCADE"), nullable=False
    )

    # Garantiza que una solicitud de comida sólo pueda entregarse una única vez
    meal_request_detail_id: Mapped[int] = mapped_column(
        ForeignKey("meal_request_details.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )

    # Relaciones
    delivery: Mapped["Delivery"] = relationship(back_populates="details")
    meal_request_detail: Mapped["MealRequestDetail"] = relationship()

    def __repr__(self) -> str:
        return (
            f"<DeliveryDetail id={self.id} delivery_id={self.delivery_id} "
            f"meal_request_detail_id={self.meal_request_detail_id}>"
        )