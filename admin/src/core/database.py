from flask_sqlalchemy_lite import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

db = SQLAlchemy()


def init_app(app):
    db.init_app(app)
    return db


class BaseModel(DeclarativeBase):
    """
    Base model for all models.
    """
    __abstract__ = True


def create_tables():
    from src.core.models import Rol, Usuario, Sector, TipoPersonal, TipoMenu, Personal, ConfiguracionSistema, Cupo, Pedido, DetallePedido, Entrega, DetalleEntrega, RegistroOperacion, Permiso
    from sqlalchemy import text

    if db.engine.dialect.name == "postgresql":
        try:
            with db.engine.connect() as conn:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS unaccent;"))
                conn.commit()
        except Exception:
            pass

    BaseModel.metadata.create_all(db.engine)


def reset_db():
    from src.core.models import Rol, Usuario, Sector, TipoPersonal, TipoMenu, Personal, ConfiguracionSistema, Cupo, Pedido, DetallePedido, Entrega, DetalleEntrega, RegistroOperacion, Permiso

    BaseModel.metadata.drop_all(db.engine)
    BaseModel.metadata.create_all(db.engine)
