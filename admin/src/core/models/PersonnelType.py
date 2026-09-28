from datetime import datetime
from sqlalchemy import func
from src.core.database import db

class PersonnelType(db.Model):
    """Catálogo predefinido de tipos de personal (Residente, Personal Fijo)."""
    __tablename__ = "personnel_types"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=func.now(), nullable=False)