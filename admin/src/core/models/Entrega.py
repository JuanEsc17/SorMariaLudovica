from datetime import datetime
from typing import List
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import BaseModel


class Entrega(BaseModel):
    """Registro de entregas físicas efectuadas en el comedor."""

    __tablename__ = "entregas"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Usuario del Sector Comedor que registró la entrega
    usuario_entrega_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False
    )

    # Persona (personal) responsable que retira
    personal_retiro_id: Mapped[int] = mapped_column(
        ForeignKey("personal.id", ondelete="RESTRICT"),
        nullable=True # si esta en null retiró un tercero
    )

    #cuando retira un tercero se debe registrar dni, nombre y apellido
    retiro_tercero_dni: Mapped[str] = mapped_column(String(20),nullable=True)
    retiro_tercero_apellido: Mapped[str] = mapped_column(String(100),nullable=True)
    retiro_tercero_nombre: Mapped[str] = mapped_column(String(100),nullable=True)

    fecha_entrega: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now()
    )

    # Relaciones
    usuario_entrega: Mapped["Usuario"] = relationship(foreign_keys=[usuario_entrega_id])
    personal_retiro: Mapped["Personal"] = relationship(foreign_keys=[personal_retiro_id])
    detalles: Mapped[List["DetalleEntrega"]] = relationship(
        back_populates="entrega", cascade="all, delete-orphan"
    )

    __table_args__ = (
        # Restricción para asegurar que si no hay personal_retiro_id, entonces deben estar presentes los datos del tercero
        CheckConstraint(
            "personal_retiro_id IS NOT NULL OR (retiro_tercero_dni IS NOT NULL AND retiro_tercero_apellido IS NOT NULL AND retiro_tercero_nombre IS NOT NULL)",
            name="check_retiro"
        ),
    )

    # Compatibilidad hacia atrás
    @property
    def delivered_by_user_id(self) -> int:
        """Compatibilidad hacia atrás: devuelve el id del usuario que registró la entrega."""
        return self.usuario_entrega_id

    @delivered_by_user_id.setter
    def delivered_by_user_id(self, value: int) -> None:
        """Compatibilidad hacia atrás: establece el id del usuario que registró la entrega."""
        self.usuario_entrega_id = value

    @property
    def picked_up_by_person_id(self) -> int:
        """Compatibilidad hacia atrás: devuelve el id de la persona responsable que retira."""
        return self.personal_retiro_id

    @picked_up_by_person_id.setter
    def picked_up_by_person_id(self, value: int) -> None:
        """Compatibilidad hacia atrás: establece el id de la persona responsable que retira."""
        self.personal_retiro_id = value

    @property
    def delivered_at(self) -> datetime:
        """Compatibilidad hacia atrás: devuelve la fecha y hora de la entrega."""
        return self.fecha_entrega

    @property
    def delivered_by_user(self):
        """Compatibilidad hacia atrás: devuelve el usuario que registró la entrega."""
        return self.usuario_entrega

    @property
    def picked_up_by_person(self):
        """Compatibilidad hacia atrás: devuelve la persona responsable que retira."""
        return self.personal_retiro

    @property
    def details(self) -> List["DetalleEntrega"]:
        """Compatibilidad hacia atrás: devuelve la lista de detalles de la entrega."""
        return self.detalles

    def __repr__(self) -> str:
        """Representación en cadena del objeto Entrega."""
        return (
            f"<Entrega id={self.id} usuario_entrega_id={self.usuario_entrega_id} "
            f"personal_retiro_id={self.personal_retiro_id} fecha_entrega={self.fecha_entrega}>"
        )