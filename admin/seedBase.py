"""Seed base del sistema: roles, permisos, asignaciones y administrador inicial."""
import os

from sqlalchemy import select
from sqlalchemy.orm import Session
from werkzeug.security import generate_password_hash

from src.core.models.Permiso import Permiso
from src.core.models.Rol import Rol
from src.core.models.Sector import Sector  # noqa: F401  (necesario para configurar los mappers)
from src.core.models.Usuario import Usuario

# El orden importa: sobre una tabla vacía respeta los ids documentados en Rol.
ROLES = [
    "Administrador",
    "Servicio de Alimentacion",
    "Sector Comedor",
    "Jefe de Servicio",
]

# Módulos de la aplicación privada. Agregá los que implemente tu equipo.
MODULOS = ["user", "sector", "personal", "menu_tipo", "personal_tipo", "setting"]
ACCIONES = ["index", "show", "new", "update", "destroy"]
EXTRAS = ["user_block", "personal_import"]
# Permisos de la API para los roles operativos.
PERMISOS_API = {
    "Sector Comedor": [
        "authorized_meal_index", "authorized_meal_show",
        "delivery_index", "delivery_show", "delivery_new", "delivery_summary",
    ],
    "Servicio de Alimentacion": [
        "authorized_meal_index", "authorized_meal_show",
        "delivery_index", "delivery_show", "delivery_summary",
        "summary_request", "summary_authorization", "summary_delivery",
    ],
    "Jefe de Servicio": [
        "summary_request",
    ],
}


def nombres_permisos() -> list[str]:
    """Devuelve todos los nombres de permisos con el patrón modulo_accion."""
    return [f"{m}_{a}" for m in MODULOS for a in ACCIONES] + EXTRAS


def seed_roles(session: Session) -> dict[str, Rol]:
    """Crea los roles que falten y los devuelve indexados por nombre."""
    roles = {}
    for nombre in ROLES:
        rol = session.scalar(select(Rol).where(Rol.nombre == nombre))
        if rol is None:
            rol = Rol(nombre=nombre)
            session.add(rol)
            session.flush()  # asigna el id respetando el orden
        roles[nombre] = rol
    return roles


def seed_permisos(session: Session) -> dict[str, Permiso]:
    """Crea los permisos que falten y los devuelve indexados por nombre."""
    nombres = set(nombres_permisos())
    for lista in PERMISOS_API.values():
        nombres.update(lista)

    permisos = {}
    for nombre in sorted(nombres):
        permiso = session.scalar(select(Permiso).where(Permiso.nombre == nombre))
        if permiso is None:
            permiso = Permiso(nombre=nombre)
            session.add(permiso)
        permisos[nombre] = permiso
    session.flush()
    return permisos


def seed_asignaciones(roles: dict[str, Rol], permisos: dict[str, Permiso]) -> None:
    """Asigna los permisos de cada rol.

    Se asigna la lista completa (no append) para que sea idempotente.
    """
    roles["Administrador"].permisos = [permisos[n] for n in nombres_permisos()]
    for rol, lista in PERMISOS_API.items():
        roles[rol].permisos = [permisos[n] for n in lista]


def seed_admin(session: Session, rol_admin: Rol) -> Usuario | None:
    """Crea el administrador inicial si no existe.

    Variables de entorno: ADMIN_EMAIL, ADMIN_PASSWORD, ADMIN_DNI,
    ADMIN_NOMBRE, ADMIN_APELLIDO. Si ADMIN_PASSWORD no está definida,
    no se crea el usuario.
    """
    email = os.environ.get("ADMIN_EMAIL", "admin@hospital.local").strip().lower()
    password = os.environ.get("ADMIN_PASSWORD")
    if not password:
        print("ADMIN_PASSWORD no definida: se omite la creación del administrador.")
        return None

    admin = session.scalar(select(Usuario).where(Usuario.email == email))
    if admin is None:
        admin = Usuario(
            email=email,
            nombre=os.environ.get("ADMIN_NOMBRE", "Admin"),
            apellido=os.environ.get("ADMIN_APELLIDO", "Sistema"),
            dni=os.environ.get("ADMIN_DNI", "00000000"),
            password=generate_password_hash(password),
            activo=True,
            rol_id=rol_admin.id,
            sector_id=None,
        )
        session.add(admin)
    else:
        admin.activo=True
        admin.rol_id= rol_admin.id
    return admin


def run_seed(session: Session) -> None:
    """Ejecuta el seed base completo en una sola transacción."""
    roles = seed_roles(session)
    permisos = seed_permisos(session)
    seed_asignaciones(roles, permisos)
    seed_admin(session, roles["Administrador"])
    session.commit()

if __name__ == "__main__":
    from src.web import create_app
    from src.core.database import db

    app = create_app()
    with app.app_context():
        run_seed(db.session)
        print(">>> Roles y permisos cargados.")