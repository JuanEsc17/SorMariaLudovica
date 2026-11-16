import os
import sys

# Garantiza que Python encuentre la carpeta 'src'
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from src.web import create_app
from src.core.seeds.permissions import seed_permissions
from src.core.seeds.sectors import seed_sectors
from src.core.seeds.users import seed_users
from src.core.seeds.config import seed_config
from src.core.seeds.catalogos import seed_catalogos

from src.core.seeds.comidas_autorizadas import seed_comidas_autorizadas
from src.core.seeds.personas_extra import seed_personas_extra





def run_seed(con_demo=False):
    """Carga los datos iniciales; con `con_demo` agrega datos de prueba."""
    app = create_app()
    with app.app_context():
        print("=========================================")
        print("  INICIANDO CARGA DE DATOS INICIALES    ")
        print("=========================================")

        # 1. Permisos y Roles (debe ir primero por las FK)
        seed_permissions()

        # 2. Sectores (necesarios para asociar a los Jefes de Servicio)
        seed_sectors()

        # 3. Tipos de menú y de personal
        seed_catalogos()

        # 4. Usuarios
        seed_users()

        # 5. Parámetros del sistema
        seed_config()

        # 6. Datos de prueba (solo con --demo)
        if con_demo:
            seed_comidas_autorizadas()
            seed_personas_extra()

        print("=========================================")
        print("  SEED COMPLETADO CON ÉXITO             ")
        print("=========================================")


if __name__ == "__main__":
    run_seed(con_demo="--demo" in sys.argv)
