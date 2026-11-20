from src.web import create_app
from src.core.database import db
from src.core.models.Usuario import Usuario
from src.core.models.Rol import Rol
from src.core.models.Sector import Sector
from src.core.models.Cupo import Cupo
from src.core.models.Personal import Personal
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.TipoMenu import TipoMenu
from src.core.models.DetallePedido import TipoComidaEnum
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

        # 4. Verificar o crear Cupos para Quirófano
        cupos_config = [
            (TipoComidaEnum.desayuno, 10),
            (TipoComidaEnum.almuerzo, 15),
            (TipoComidaEnum.merienda, 10),
            (TipoComidaEnum.cena, 8),
        ]
        for comida, cantidad in cupos_config:
            cupo_existente = db.session.scalar(
                select(Cupo).filter_by(sector_id=sector_quirofano.id, tipo_comida=comida)
            )
            if not cupo_existente:
                db.session.add(Cupo(
                    sector_id=sector_quirofano.id,
                    tipo_comida=comida,
                    cantidad=cantidad
                ))
                print(f"[+] Creado cupo {comida.value}: {cantidad} para {sector_quirofano.nombre}")
            else:
                cupo_existente.cantidad = cantidad
                print(f"[✓] Cupo {comida.value} actualizado a {cantidad}")
        db.session.commit()

        # 5. Asegurar catálogos (Tipos de Personal y Tipos de Menú)
        def get_or_create(model, nombre):
            inst = db.session.scalar(select(model).filter_by(nombre=nombre))
            if not inst:
                inst = model(nombre=nombre)
                db.session.add(inst)
                db.session.commit()
            return inst

        tipo_fijo = get_or_create(TipoPersonal, "Personal Fijo")
        tipo_residente = get_or_create(TipoPersonal, "Residente")

        menu_general = get_or_create(TipoMenu, "General")
        menu_vegetariano = get_or_create(TipoMenu, "Vegetariano")
        menu_celiaco = get_or_create(TipoMenu, "Celíaco")

        # 6. Crear o verificar Personal Fijo para Quirófano
        personal_ejemplo = [
            {"dni": "35123456", "nombre": "Gonzalo", "apellido": "Pérez", "tipo_id": tipo_fijo.id, "menu_id": menu_general.id, "sector_id": sector_quirofano.id},
            {"dni": "38987654", "nombre": "Mariana", "apellido": "Gómez", "tipo_id": tipo_fijo.id, "menu_id": menu_celiaco.id, "sector_id": sector_quirofano.id},
            {"dni": "40111222", "nombre": "Lucas", "apellido": "Fernández", "tipo_id": tipo_fijo.id, "menu_id": menu_vegetariano.id, "sector_id": sector_quirofano.id},
            {"dni": "36444555", "nombre": "Andrea", "apellido": "Morales", "tipo_id": tipo_fijo.id, "menu_id": menu_general.id, "sector_id": sector_quirofano.id},
            {"dni": "37888999", "nombre": "Juan", "apellido": "Domínguez", "tipo_id": tipo_fijo.id, "menu_id": menu_general.id, "sector_id": sector_quirofano.id},
            # Residentes (no tienen sector fijo, se incorporan a pedidos)
            {"dni": "41555666", "nombre": "Sofía", "apellido": "Martínez", "tipo_id": tipo_residente.id, "menu_id": menu_general.id, "sector_id": None},
            {"dni": "43888999", "nombre": "Martín", "apellido": "Díaz", "tipo_id": tipo_residente.id, "menu_id": menu_celiaco.id, "sector_id": None},
        ]

        for p_data in personal_ejemplo:
            p_existente = db.session.scalar(select(Personal).filter_by(dni=p_data["dni"]))
            if not p_existente:
                p_nuevo = Personal(
                    dni=p_data["dni"],
                    nombre=p_data["nombre"],
                    apellido=p_data["apellido"],
                    tipo_personal_id=p_data["tipo_id"],
                    tipo_menu_id=p_data["menu_id"],
                    sector_id=p_data["sector_id"],
                    activo=True
                )
                db.session.add(p_nuevo)
                print(f"[+] Personal creado: {p_data['nombre']} {p_data['apellido']} (DNI: {p_data['dni']})")
            else:
                p_existente.sector_id = p_data["sector_id"]
                p_existente.activo = True
                print(f"[✓] Personal existente actualizado: {p_data['nombre']} {p_data['apellido']}")
        db.session.commit()

        print("\n[✔] ¡Base de datos de prueba lista con éxito!")

    except Exception as e:
        db.session.rollback()
        print(f"[-] Ocurrió un error y se hizo rollback: {e}")
