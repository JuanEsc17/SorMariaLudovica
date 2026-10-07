import os
import sys

# Garantiza que Python encuentre la carpeta 'src' sin importar desde dónde se ejecute el comando
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from werkzeug.security import generate_password_hash
from src.web import create_app
from src.core.database import db

# Importá de acuerdo a los nombres exactos de tus archivos en src/core/models/
from src.core.models.Usuario import Usuario    # Si tu archivo en models/ es User.py (o user si es user.py)
from src.core.models.Rol import Rol    # Si tu archivo en models/ es Role.py (o rol si es rol.py)


def run_seed():
    app = create_app()
    with app.app_context():
        # 1. Obtener o crear el rol Administrador
        rol = db.session.query(Rol).filter_by(nombre="Administrador").first()
        if not rol:
            rol = Rol(nombre="Administrador")
            db.session.add(rol)
            db.session.commit()
            print(">>> Rol 'Administrador' creado.")

        # 2. Crear el usuario Admin si no existe
        admin = db.session.query(Usuario).filter_by(email="admin@hospital.com").first()
        if not admin:
            admin = Usuario(
                email="admin@hospital.com",
                nombre="Admin",
                apellido="Sistema",
                dni="12345678",
                password=generate_password_hash("admin123"), # Genera el hash seguro
                activo=True,
                rol_id=rol.id if hasattr(rol, 'id') else rol.id_rol
            )
            db.session.add(admin)
            db.session.commit()
            print(">>> Usuario 'admin@hospital.com' creado exitosamente con la clave 'admin123'.")
        else:
            print(">>> El usuario 'admin@hospital.com' ya existe en la base de datos.")


if __name__ == "__main__":
    run_seed()