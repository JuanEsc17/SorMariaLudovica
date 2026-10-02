from datetime import datetime
from sqlalchemy import func, String, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from src.core.database import db
from src.core.database import BaseModel

class PersonnelType(BaseModel):
    """Catálogo predefinido de tipos de personal (Residente, Personal Fijo)."""
    __tablename__ = "personnel_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())