from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, Func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import BaseModel


role_permission = Table(
    'role_permission',
    BaseModel.metadata,
    Column('role_id', ForeignKey('roles.id'), primary_key=True),
    Column('permission_id', ForeignKey('permissions.id'), primary_key=True)
)

class Permiso(BaseModel):
    __tablename__ = 'permiso'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    role: Mapped[list['Role']] = relationship(
        "Role",
        secondary=role_permission,
        back_populates="permisos"
    )