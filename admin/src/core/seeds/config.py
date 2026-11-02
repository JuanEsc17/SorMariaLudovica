from src.core.database import db
from src.core.models.ConfiguracionSistema import ConfiguracionSistema


def seed_config():
    """Inicializa la configuración general del sistema si no existe."""
    print(">>> [Seed] Procesando configuración del sistema...")

    config = db.session.query(ConfiguracionSistema).first()
    if not config:
        config = ConfiguracionSistema(
            elementos_por_pagina=25,
            modo_mantenimiento=False,
            mensaje_mantenimiento="El sitio se encuentra en mantenimiento. Por favor intente más tarde.",
            horario_corte="18:00",
            desayuno_inicio="07:00",
            desayuno_fin="09:00",
            almuerzo_inicio="12:00",
            almuerzo_fin="14:30",
            merienda_inicio="16:00",
            merienda_fin="18:00",
            cena_inicio="20:00",
            cena_fin="22:30",
        )
        db.session.add(config)
        db.session.commit()
        print("  [OK] Configuración del sistema creada con éxito.")
    else:
        print("  [OK] Configuración del sistema ya existe.")
