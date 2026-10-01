from datetime import datetime
from sqlalchemy import func
from src.core.database import db

# Esto va a tener relacion 1 a N con jefes de servicio, personal, pedidos y cupos.

class Sector(db.Model):
    """Representa un sector o servicio del hospital."""
    __tablename__ = "sectors"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=func.now(), nullable=False)
    updated_at = db.Column(db.DateTime, default=func.now(), onupdate=func.now(), nullable=False)