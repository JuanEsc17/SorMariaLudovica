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
    fecha_modificacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now()
    )

    def to_dict(self):
        return {
            "elementos_por_pagina": self.elementos_por_pagina,
            "modo_mantenimiento": self.modo_mantenimiento,
            "mensaje_mantenimiento": self.mensaje_mantenimiento,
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
            f"modo_mantenimiento={self.modo_mantenimiento}>"
        )
