import os
import sys

# Garantiza que Python encuentre la carpeta 'src'
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from src.web import create_app
from src.core.seeds.permissions import seed_permissions
from src.core.seeds.sectors import seed_sectors
from src.core.seeds.users import seed_users
from src.core.seeds.config import seed_config


def run_seed():
    app = create_app()
    with app.app_context():
        print("=========================================")
        print("  INICIANDO CARGA DE DATOS INICIALES    ")
        print("=========================================")

        # 1. Permisos y Roles (debe ir primero por las FK)
        seed_permissions()

        # 2. Sectores (necesarios para asociar a los Jefes de Servicio)
        seed_sectors()

        # 3. Usuarios
        seed_users()

        # 4. Parámetros del sistema
        seed_config()

        print("=========================================")
        print("  SEED COMPLETADO CON ÉXITO             ")
        print("=========================================")


if __name__ == "__main__":
    run_seed()
