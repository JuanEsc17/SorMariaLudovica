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
        )
        db.session.add(config)
        db.session.commit()
        print("  [OK] Configuración del sistema creada con éxito.")
    else:
        print("  [OK] Configuración del sistema ya existe.")
