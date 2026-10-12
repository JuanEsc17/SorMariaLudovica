from werkzeug.security import generate_password_hash
from src.core.database import db
from src.core.models.Rol import Rol
from src.core.models.Sector import Sector
from src.core.models.Usuario import Usuario


def seed_users():
    """Crea usuarios de prueba para cada rol del sistema."""
    print(">>> [Seed] Procesando usuarios de prueba...")

    rol_admin = db.session.query(Rol).filter_by(nombre="Administrador").first()
    rol_alim = db.session.query(Rol).filter_by(nombre="Servicio de Alimentacion").first()
    rol_comedor = db.session.query(Rol).filter_by(nombre="Sector Comedor").first()
    rol_jefe = db.session.query(Rol).filter_by(nombre="Jefe de Servicio").first()

    sector_quirofano = db.session.query(Sector).filter_by(nombre="Quirófano").first()

    usuarios_data = [
        {
            "email": "admin@hospital.com",
            "nombre": "Admin",
            "apellido": "Sistema",
            "dni": "12345678",
            "password": generate_password_hash("admin123"),
            "activo": True,
            "rol_id": rol_admin.id,
            "sector_id": None,
        },
        {
            "email": "alimentacion@hospital.com",
            "nombre": "Nutrición",
            "apellido": "Alimentación",
            "dni": "20111222",
            "password": generate_password_hash("alim123"),
            "activo": True,
            "rol_id": rol_alim.id,
            "sector_id": None,
        },
        {
            "email": "comedor@hospital.com",
            "nombre": "Personal",
            "apellido": "Comedor",
            "dni": "30111222",
            "password": generate_password_hash("comedor123"),
            "activo": True,
            "rol_id": rol_comedor.id,
            "sector_id": None,
        },
        {
            "email": "jefe.quirofano@hospital.com",
            "nombre": "Carlos",
            "apellido": "Rossi",
            "dni": "40111222",
            "password": generate_password_hash("jefe123"),
            "activo": True,
            "rol_id": rol_jefe.id,
            "sector_id": sector_quirofano.id if sector_quirofano else None,
        },
    ]

    for ud in usuarios_data:
        usuario = db.session.query(Usuario).filter_by(email=ud["email"]).first()
        if not usuario:
            usuario = Usuario(**ud)
            db.session.add(usuario)
            db.session.commit()
            print(f"  [OK] Usuario creado: {ud['email']}")

    print("  [OK] Usuarios listos.")
