from datetime import datetime
from typing import List
from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import db, BaseModel


class Entrega(BaseModel):
    """Registro de entregas físicas efectuadas en el comedor."""

    __tablename__ = "entrega"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Usuario del Sector Comedor que registró la entrega
    delivered_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )

    # Persona (personal) responsable que retira
    picked_up_by_person_id: Mapped[int] = mapped_column(
        ForeignKey("personnel.id", ondelete="RESTRICT"), nullable=False
    )

    delivered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now()
    )

    # Relaciones
    delivered_by_user: Mapped["User"] = relationship()
    picked_up_by_person: Mapped["Personnel"] = relationship()
    details: Mapped[List["DeliveryDetail"]] = relationship(back_populates="delivery")

    def __repr__(self) -> str:
        return (
            f"<Delivery id={self.id} delivered_by_user_id={self.delivered_by_user_id} "
            f"picked_up_by_person_id={self.picked_up_by_person_id} delivered_at={self.delivered_at}>"
        )