from src.core.database import db
from src.core.models.Sector import Sector


def seed_sectors():
    """Crea los sectores base del hospital."""
    print(">>> [Seed] Procesando sectores...")

    sectores_data = [
        {"nombre": "Médicos Internos", "descripcion": "Servicio de médicos internos", "activo": True},
        {"nombre": "Médicos de Guardia (Urg.)", "descripcion": "Atención médica de guardia y urgencias", "activo": True},
        {"nombre": "Quirófano", "descripcion": "Área de cirugías centrales", "activo": True},
        {"nombre": "Equipo de Guardia", "descripcion": "Equipo general y soporte de guardia", "activo": True},
        {"nombre": "Intendencia", "descripcion": "Mantenimiento general e intendencia", "activo": True},
        {"nombre": "Policía", "descripcion": "Seguridad y custodia policial", "activo": True},
        {"nombre": "Mantenimiento", "descripcion": "Mantenimiento edilicio e infraestructura", "activo": True},
        {"nombre": "Electricidad", "descripcion": "Mantenimiento eléctrico y soporte técnico", "activo": True},
        {"nombre": "Conmutador", "descripcion": "Central telefónica y comunicaciones", "activo": True},
        {"nombre": "Admisión de Camas", "descripcion": "Gestión y asignación de camas de internación", "activo": True},
        {"nombre": "Prep de Materiales", "descripcion": "Preparación y suministro de materiales sanitarios", "activo": True},
        {"nombre": "Laboratorio de Guardia", "descripcion": "Análisis clínicos y bioquímicos de guardia", "activo": True},
        {"nombre": "Economía y Gestión", "descripcion": "Administración, gestión económica y finanzas", "activo": True},
        {"nombre": "Hemoterapia", "descripcion": "Servicio de hemoterapia y transfusiones", "activo": True},
        {"nombre": "Secretarías de Guardia Estadística", "descripcion": "Secretaría y registro estadístico de guardia", "activo": True},
        {"nombre": "Rayos", "descripcion": "Diagnóstico por imágenes y radiología", "activo": True},
        {"nombre": "Esterilización", "descripcion": "Central de esterilización y procesamiento de instrumental", "activo": True},
        {"nombre": "SSP", "descripcion": "Servicio Social / Salud Pública", "activo": True},
        {"nombre": "Mensajería", "descripcion": "Servicio de mensajería y correspondencia", "activo": True},
        {"nombre": "ATE", "descripcion": "Representación gremial (Asociación Trabajadores del Estado)", "activo": True},
        {"nombre": "Limpieza", "descripcion": "Higiene y limpieza hospitalaria", "activo": True},
        {"nombre": "CEFLI", "descripcion": "Centro de formación y desarrollo institucional", "activo": True},
        {"nombre": "Lavadero", "descripcion": "Servicio de lavandería y ropería hospitalaria", "activo": True},
        {"nombre": "Salud Mental", "descripcion": "Atención, contención y cuidados de salud mental", "activo": True},
        {"nombre": "Quirófano Cardiovascular", "descripcion": "Área de cirugías cardiovasculares especializadas", "activo": True},
        {"nombre": "Alimentación", "descripcion": "Servicio de nutrición y alimentación hospitalaria", "activo": True},
        {"nombre": "Dirección", "descripcion": "Dirección ejecutiva y administrativa", "activo": True},
        {"nombre": "Depósito Central", "descripcion": "Almacén central y distribución de insumos", "activo": True},
        {"nombre": "Alegría Intensiva", "descripcion": "Acompañamiento terapéutico y recreativo hospitalario", "activo": True},
        {"nombre": "Estadística", "descripcion": "Registro, archivo y estadísticas hospitalarias", "activo": True},
        {"nombre": "Neurocirugía", "descripcion": "Servicio e intervenciones de neurocirugía", "activo": True},
        {"nombre": "Hermanas", "descripcion": "Pastoral de la salud y congregación de hermanas", "activo": True},
        {"nombre": "Residentes Jefes", "descripcion": "Jefatura y coordinación de médicos residentes", "activo": True},
        {"nombre": "Residentes", "descripcion": "Sector para los almuerzos de médicos residentes", "activo": True},
        {"nombre": "Niño Sano 63 y 16", "descripcion": "Consultorios externos de niño sano (sede 63 y 16)", "activo": True},
        {"nombre": "Genética IDIP", "descripcion": "Instituto de Desarrollo e Investigaciones Pediátricas - Genética", "activo": True},
    ]

    for data in sectores_data:
        sector = db.session.query(Sector).filter_by(nombre=data["nombre"]).first()
        if not sector:
            sector = Sector(**data)
            db.session.add(sector)
            db.session.commit()
            print(f"  [OK] Sector creado: {sector.nombre}")

    print("  [OK] Sectores iniciales listos.")
