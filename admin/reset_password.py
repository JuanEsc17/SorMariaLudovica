# reset_passwords.py
from werkzeug.security import generate_password_hash
from src.web import create_app
from src.core.database import db
from src.core.models.Usuario import Usuario

def resetear_contrasenas_individuales():
    app = create_app()
    with app.app_context():
        # Diccionario con el correo y la contraseña deseada para cada usuario
        usuarios_credenciales = {
            "admin@hospital.com": "admin123",
            "jefe.pediatria@hospital.com": "jefe123",
            "alimentacion@hospital.com": "alim123",
            "comedor@hospital.com": "comedor123"
        }

        print(">>> Generando hashes y actualizando contraseñas individuales...")

        for email, clave_plana in usuarios_credenciales.items():
            usuario = db.session.query(Usuario).filter_by(email=email).first()
            if usuario:
                # Se genera el hash compatible directamente en el entorno activo
                usuario.password = generate_password_hash(clave_plana)
                print(f"  [OK] Contraseña actualizada: {email} -> '{clave_plana}'")
            else:
                print(f"  [X] No se encontró el usuario: {email}")

        db.session.commit()
        print(">>> Operación completada con éxito en la base de datos.")

if __name__ == "__main__":
    resetear_contrasenas_individuales()