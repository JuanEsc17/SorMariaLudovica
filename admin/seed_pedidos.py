"""Carga datos de prueba para probar GET /api/requests."""
from datetime import date, timedelta

from werkzeug.security import generate_password_hash

from src.web import create_app
from src.core.database import db
from src.core.models.Sector import Sector
from src.core.models.Rol import Rol
from src.core.models.Usuario import Usuario
from src.core.models.Personal import Personal
from src.core.models.TipoMenu import TipoMenu
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.Pedido import Pedido
from src.core.models.DetallePedido import DetallePedido, TipoComidaEnum, CondicionEnum

app = create_app()

def obtener_o_crear(modelo, **campos):
    """Devuelve el registro que coincide con los campos, o lo crea."""
    obj = db.session.query(modelo).filter_by(**campos).first()
    if not obj:
        obj = modelo(**campos)
        db.session.add(obj)
        db.session.flush()
    return obj

with app.app_context():
    # 1. Datos base: se crean solo si no existen
    rol_jefe = obtener_o_crear(Rol, nombre="Jefe de Servicio")
    menu = obtener_o_crear(TipoMenu, nombre="General")
    tipo_personal = obtener_o_crear(TipoPersonal, nombre="Personal Fijo")
    sector = db.session.query(Sector).first() or obtener_o_crear(
        Sector, nombre="Sector de Prueba", descripcion="Para testing", activo=True
    )

    # 2. Jefe de Servicio de prueba (si no existe)
    jefe = db.session.query(Usuario).filter_by(email="jefe@test.com").first()
    if not jefe:
        jefe = Usuario(
            email="jefe@test.com", nombre="Jefe", apellido="Prueba",
            dni="11111111", password=generate_password_hash("12345678"),
            activo=True, rol_id=rol_jefe.id, sector_id=sector.id,
        )
        db.session.add(jefe)
        db.session.flush()

    # 3. Persona de prueba (si no existe)
    persona = db.session.query(Personal).filter_by(dni="22222222").first()
    if not persona:
        persona = Personal(
            dni="22222222", nombre="Ana", apellido="Gomez",
            tipo_personal_id=tipo_personal.id, sector_id=sector.id,
            tipo_menu_id=menu.id, activo=True,
        )
        db.session.add(persona)
        db.session.flush()

    # 4. Un pedido con varias comidas
    hoy = date.today()
    pedido = Pedido(sector_id=sector.id, usuario_creador_id=jefe.id,
                    fecha_desde=hoy, fecha_hasta=hoy)
    for comida in (TipoComidaEnum.almuerzo, TipoComidaEnum.cena):
        pedido.detalles.append(DetallePedido(
            personal_id=persona.id, sector_id=sector.id, fecha=hoy,
            tipo_comida=comida, tipo_menu_id=menu.id,
            condicion=CondicionEnum.regular,
        ))
    db.session.add(pedido)

    # 5. Segundo pedido, otro día, para probar filtros y paginación
    manana = hoy + timedelta(days=1)
    pedido2 = Pedido(sector_id=sector.id, usuario_creador_id=jefe.id,
                     fecha_desde=manana, fecha_hasta=manana)
    pedido2.detalles.append(DetallePedido(
        personal_id=persona.id, sector_id=sector.id, fecha=manana,
        tipo_comida=TipoComidaEnum.desayuno, tipo_menu_id=menu.id,
        condicion=CondicionEnum.excepcion,
    ))
    db.session.add(pedido2)

    db.session.commit()
    print(f"Listo. Login: jefe@test.com / 12345678 (sector {sector.nombre})")

    rol_alim = db.session.query(Rol).filter_by(nombre="Servicio de Alimentacion").first()
    if not rol_alim:
        rol_alim = Rol(nombre="Servicio de Alimentacion")
        db.session.add(rol_alim)
        db.session.flush()
    user_alim = db.session.query(Usuario).filter_by(email="alimentacion@test.com").first()
    if not user_alim:
        user_alim = Usuario(
            email="alimentacion@test.com",
            nombre="Licenciada",
            apellido="Nutricion",
            dni="33333333",
            password=generate_password_hash("12345678"),
            activo=True,
            rol_id=rol_alim.id,
            sector_id=None # Alimentación no tiene sector asignado
        )
        db.session.add(user_alim)
        db.session.commit()
        print("Usuario de Alimentacion creado: alimentacion@test.com / 12345678")