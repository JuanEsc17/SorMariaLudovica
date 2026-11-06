"""Script para agregar las nuevas columnas de Etapa 2 a configuraciones_sistema en la BD local."""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from src.web import create_app
from src.core.database import db
from sqlalchemy import text

app = create_app()

with app.app_context():
    print("Actualizando tabla configuraciones_sistema con los campos de Etapa 2...")
    db.session.execute(text("""
        ALTER TABLE configuraciones_sistema 
        ADD COLUMN IF NOT EXISTS horario_corte VARCHAR(5) DEFAULT '18:00',
        ADD COLUMN IF NOT EXISTS desayuno_inicio VARCHAR(5) DEFAULT '07:00',
        ADD COLUMN IF NOT EXISTS desayuno_fin VARCHAR(5) DEFAULT '09:00',
        ADD COLUMN IF NOT EXISTS almuerzo_inicio VARCHAR(5) DEFAULT '12:00',
        ADD COLUMN IF NOT EXISTS almuerzo_fin VARCHAR(5) DEFAULT '14:30',
        ADD COLUMN IF NOT EXISTS merienda_inicio VARCHAR(5) DEFAULT '16:00',
        ADD COLUMN IF NOT EXISTS merienda_fin VARCHAR(5) DEFAULT '18:00',
        ADD COLUMN IF NOT EXISTS cena_inicio VARCHAR(5) DEFAULT '20:00',
        ADD COLUMN IF NOT EXISTS cena_fin VARCHAR(5) DEFAULT '22:30';
    """))
    db.session.commit()
    print("¡Base de datos actualizada con éxito!")

