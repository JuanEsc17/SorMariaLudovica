from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.core.database import BaseModel

# Tabla intermedia N a M
role_permission = Table(
    'role_permission',
    BaseModel.metadata,
    Column('role_id', ForeignKey('roles.id'), primary_key=True),
    Column('permission_id', ForeignKey('permisos.id'), primary_key=True)
)

class Permiso(BaseModel):
    __tablename__ = 'permisos'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

    roles: Mapped[list["Rol"]] = relationship(
        "Rol",
        secondary=role_permission,
        back_populates="permisos"
    )

    def __repr__(self):
        return f"<Permiso name={self.name!r}>"