from datetime import datetime
from sqlalchemy import func, String, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from src.core.database import BaseModel


class ConfiguracionSistema(BaseModel):
    """Ajustes generales del sistema (registro único)."""

    __tablename__ = "configuraciones_sistema"

    id: Mapped[int] = mapped_column(primary_key=True)
    elementos_por_pagina: Mapped[int] = mapped_column(default=25, nullable=False)
    modo_mantenimiento: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mensaje_mantenimiento: Mapped[str] = mapped_column(
        String(255),
        default="El sitio se encuentra en mantenimiento. Por favor intente más tarde.",
        nullable=False,
    )
    horario_corte: Mapped[str] = mapped_column(
        String(5),
        default="18:00",
        nullable=False,
    )
    desayuno_inicio: Mapped[str] = mapped_column(
        String(5),
        default="07:00",
        nullable=False,
    )
    desayuno_fin: Mapped[str] = mapped_column(
        String(5),
        default="09:00",
        nullable=False,
    )
    almuerzo_inicio: Mapped[str] = mapped_column(
        String(5),
        default="12:00",
        nullable=False,
    )
    almuerzo_fin: Mapped[str] = mapped_column(
        String(5),
        default="14:30",
        nullable=False,
    )
    merienda_inicio: Mapped[str] = mapped_column(
        String(5),
        default="16:00",
        nullable=False,
    )
    merienda_fin: Mapped[str] = mapped_column(
        String(5),
        default="18:00",
        nullable=False,
    )
    cena_inicio: Mapped[str] = mapped_column(
        String(5),
        default="20:00",
        nullable=False,
    )
    cena_fin: Mapped[str] = mapped_column(
        String(5),
        default="22:30",
        nullable=False,
    )
    fecha_modificacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now()
    )

    def to_dict(self):
        return {
            "elementos_por_pagina": self.elementos_por_pagina,
            "modo_mantenimiento": self.modo_mantenimiento,
            "mensaje_mantenimiento": self.mensaje_mantenimiento,
            "horario_corte": self.horario_corte,
            "horarios_comida": {
                "desayuno": {
                    "inicio": self.desayuno_inicio,
                    "fin": self.desayuno_fin,
                },
                "almuerzo": {
                    "inicio": self.almuerzo_inicio,
                    "fin": self.almuerzo_fin,
                },
                "merienda": {
                    "inicio": self.merienda_inicio,
                    "fin": self.merienda_fin,
                },
                "cena": {
                    "inicio": self.cena_inicio,
                    "fin": self.cena_fin,
                },
            },
            "fecha_modificacion": self.fecha_modificacion,
        }

    # Compatibilidad
    @property
    def items_per_page(self) -> int:
        return self.elementos_por_pagina

    @items_per_page.setter
    def items_per_page(self, value: int) -> None:
        self.elementos_por_pagina = value

    @property
    def maintenance_mode(self) -> bool:
        return self.modo_mantenimiento

    @maintenance_mode.setter
    def maintenance_mode(self, value: bool) -> None:
        self.modo_mantenimiento = value

    @property
    def maintenance_message(self) -> str:
        return self.mensaje_mantenimiento

    @maintenance_message.setter
    def maintenance_message(self, value: str) -> None:
        self.mensaje_mantenimiento = value

    @property
    def updated_at(self) -> datetime:
        return self.fecha_modificacion

    def __repr__(self) -> str:
        return (
            f"<ConfiguracionSistema id={self.id} items_por_pagina={self.elementos_por_pagina} "
            f"horario_corte={self.horario_corte} modo_mantenimiento={self.modo_mantenimiento}>"
        )
