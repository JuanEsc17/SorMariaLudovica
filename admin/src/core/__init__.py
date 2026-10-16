from src.core.database import db
from src.core.models.Sector import Sector
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.TipoMenu import TipoMenu
from src.core.models.ConfiguracionSistema import ConfiguracionSistema
from src.core.models.Usuario import Usuario
from src.core.models.Rol import Rol

def obtener_sectores(id=None):
    """Obtiene todos los sectores de la base de datos."""
    if id:
        return db.session.get(Sector, id)
    return db.session.query(Sector).all()

def obtener_tipos_personal():
    """Obtiene todos los tipos de personal de la base de datos."""
    return db.session.query(TipoPersonal).all()

def obtener_tipo_menues():
    """Obtiene todos los tipos de menues de la base de datos."""
    return db.session.query(TipoMenu).all()

def obtener_configuracion_sistema():
    """Obtiene la configuracion del sistema de la base de datos."""
    return db.session.query(ConfiguracionSistema).first()

def obtener_jefes_servicio():
    """Obtiene todos los jefes de servicio de la base de datos."""
    return (
        db.session.query(Usuario)
        .join(Usuario.rol)
        .filter(Rol.nombre == "Jefe de Servicio")
        .order_by(Usuario.nombre.asc(), Usuario.apellido.asc())
        .all()
    )
