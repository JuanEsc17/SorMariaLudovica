from src.web import create_app
from src.core.database import db
from src.core.models.Usuario import Usuario
from src.core.models.Rol import Rol
from src.core.models.Sector import Sector
from sqlalchemy import select
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    try:
        # 1. Verificar o crear el rol 'Jefe de Servicio'
        rol_jefe = db.session.scalar(select(Rol).filter_by(nombre='Jefe de Servicio'))
        if not rol_jefe:
            print("[+] Creando rol 'Jefe de Servicio'...")
            rol_jefe = Rol(nombre='Jefe de Servicio')
            db.session.add(rol_jefe)
            db.session.commit()
        else:
            print("[✓] El rol 'Jefe de Servicio' ya existe.")

        # 2. Verificar o crear el sector 'Quirófano'
        sector_quirofano = db.session.scalar(select(Sector).filter_by(nombre='Quirófano'))
        if not sector_quirofano:
            print("[+] Creando sector 'Quirófano'...")
            sector_quirofano = Sector(nombre='Quirófano', descripcion='Sector de Quirófano y cirugías', activo=True)
            db.session.add(sector_quirofano)
            db.session.commit()
        else:
            print("[✓] El sector 'Quirófano' ya existe.")

        # 3. Verificar o actualizar el usuario de prueba
        email_test = "jefe.quirofano@hospital.com"
        existente = db.session.scalar(select(Usuario).filter_by(email=email_test))
        
        # Generar hash compatible con Werkzeug
        password_plana = "password123"
        hashed = generate_password_hash(password_plana)

        if existente:
            print("[!] El usuario ya existe. Actualizando contraseña y datos...")
            existente.password = hashed
            existente.rol_id = rol_jefe.id
            existente.sector_id = sector_quirofano.id
            existente.activo = True
            db.session.commit()
            print(f"[+] ¡Usuario actualizado con éxito! Email: {email_test} / Password: {password_plana}")
        else:
            nuevo_jefe = Usuario(
                nombre="Carlos",
                apellido="Rossi",
                dni="35123456",
                email=email_test,
                password=hashed,
                rol_id=rol_jefe.id,
                sector_id=sector_quirofano.id,
                activo=True
            )
            db.session.add(nuevo_jefe)
            db.session.commit()
            print(f"[+] ¡Jefe de Servicio creado con éxito! Email: {email_test} / Password: {password_plana}")

    except Exception as e:
        db.session.rollback()
        print(f"[-] Ocurrió un error y se hizo rollback: {e}")