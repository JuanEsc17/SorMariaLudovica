"""Seed de los catálogos predefinidos: tipos de menú y tipos de personal."""
from src.core.database import db
from src.core.models.TipoMenu import TipoMenu
from src.core.models.TipoPersonal import TipoPersonal

TIPOS_MENU = ["General", "Vegetariano", "Celíaco"]

# Los nombres deben coincidir con los usados en personnel_services.py
TIPOS_PERSONAL = ["Personal Fijo", "Residente"]


def _crear_si_no_existe(modelo, nombres):
    """Crea los registros de `modelo` cuyos nombres todavía no existan."""
    for nombre in nombres:
        if not db.session.query(modelo).filter_by(nombre=nombre).first():
            db.session.add(modelo(nombre=nombre))
            print(f"  [OK] {modelo.__name__} creado: {nombre}")
    db.session.commit()


def seed_catalogos():
    """Precarga los tipos de menú y los tipos de personal."""
    print(">>> [Seed] Procesando tipos de menú y de personal...")
    _crear_si_no_existe(TipoMenu, TIPOS_MENU)
    _crear_si_no_existe(TipoPersonal, TIPOS_PERSONAL)
    print("  [OK] Catálogos listos.")
