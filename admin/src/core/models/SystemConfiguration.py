from datetime import datetime
from sqlalchemy import func
from src.core.database import db

#Item 8 -> Pagina 20

class SystemConfiguration(db.Model):
    """Ajustes generales del sistema (registro único)."""
    __tablename__ = "system_configurations"

    id = db.Column(db.Integer, primary_key=True, default=1)
    items_per_page = db.Column(db.Integer, default=25, nullable=False)
    maintenance_mode = db.Column(db.Boolean, default=False, nullable=False)
    maintenance_message = db.Column(
        db.String(255),
        default="El sitio se encuentra en mantenimiento. Por favor intente más tarde.",
        nullable=False,
    )
    updated_at = db.Column(db.DateTime, default=func.now(), onupdate=func.now(), nullable=False)