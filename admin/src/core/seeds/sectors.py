from src.core.database import db
from src.core.models.Sector import Sector


def seed_sectors():
    """Crea los sectores base del hospital."""
    print(">>> [Seed] Procesando sectores...")

    sectores_data = [
        {"nombre": "Quirófano", "descripcion": "Área de cirugías centrales", "activo": True},
        {"nombre": "Guardia de Emergencias", "descripcion": "Atención rápida y urgencias", "activo": True},
        {"nombre": "Pediatría", "descripcion": "Internación pediátrica", "activo": True},
        {"nombre": "Intendencia", "descripcion": "Mantenimiento general e intendencia", "activo": False},
    ]

    for data in sectores_data:
        sector = db.session.query(Sector).filter_by(nombre=data["nombre"]).first()
        if not sector:
            sector = Sector(**data)
            db.session.add(sector)
            db.session.commit()
            print(f"  [OK] Sector creado: {sector.nombre}")

    print("  [OK] Sectores iniciales listos.")
