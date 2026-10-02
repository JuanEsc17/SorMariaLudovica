from datetime import datetime
from sqlalchemy import func, String, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from src.core.database import db, BaseModel

#Item 8 -> Pagina 20

class SystemConfiguration(BaseModel):
    """Ajustes generales del sistema (registro único)."""
    __tablename__ = "system_configurations"

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    items_per_page: Mapped[int] = mapped_column(default=25, nullable=False)
    maintenance_mode: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    maintenance_message: Mapped[str] = mapped_column(String(255), default="El sitio se encuentra en mantenimiento. Por favor intente más tarde.", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())