"""
Más personas de prueba en el sector "Equipo de Guardia", para probar el kiosco:
búsqueda por nombre (con tildes), por sector, varias personas y distintos menús.
Se ejecuta con: python seed.py --demo
"""
from datetime import date

from src.core.database import db
from src.core.models.Usuario import Usuario
from src.core.models.Sector import Sector
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.TipoMenu import TipoMenu
from src.core.models.Personal import Personal
from src.core.models.Pedido import Pedido, EstadoPedidoEnum
from src.core.models.DetallePedido import (
    DetallePedido, TipoComidaEnum, EstadoAutorizacionEnum, CondicionEnum,
)
from src.core.models.Entrega import Entrega
from src.core.models.DetalleEntrega import DetalleEntrega
from src.core.seeds.comidas_autorizadas import obtener_o_crear

D = TipoComidaEnum.desayuno
A = TipoComidaEnum.almuerzo
M = TipoComidaEnum.merienda
C = TipoComidaEnum.cena

# (dni, nombre, apellido, tipo de menú, comidas autorizadas hoy)
PERSONAS = [
    ("40111001", "José", "Fernández", "General", [D, A, M, C]),
    ("40111002", "Ana", "Pérez", "Celíaco", [A, C]),
    ("40111003", "Carlos", "Ruiz", "General", [A]),
    ("40111004", "María", "Solís", "Vegetariano", [D, A]),
    ("40111005", "Pedro", "Gómez", "General", [A, M]),
]


def seed_personas_extra():
    """Crea personas del Equipo de Guardia con un pedido autorizado para hoy."""
    hoy = date.today()

    comedor = db.session.query(Usuario).filter_by(email="comedor@hospital.com").first()
    jefe = db.session.query(Usuario).filter_by(email="jefe.quirofano@hospital.com").first()
    sector = db.session.query(Sector).filter_by(nombre="Equipo de Guardia").first()
    fijo = db.session.query(TipoPersonal).filter_by(nombre="Personal Fijo").first()
    if not (comedor and jefe and sector and fijo):
        print(">>> Faltan datos base: corré primero seed.py.")
        return

    menus = {m.nombre: m for m in db.session.query(TipoMenu).all()}

    # 1. Personas (si ya existen, no se duplican)
    personas = {}
    for dni, nombre, apellido, menu, _ in PERSONAS:
        personas[dni] = obtener_o_crear(
            Personal, {"dni": dni},
            nombre=nombre, apellido=apellido,
            tipo_personal_id=fijo.id, sector_id=sector.id,
            tipo_menu_id=menus[menu].id, activo=True,
        )

    # 2. Si ya hay pedido de este sector para hoy, no se duplica
    if db.session.query(Pedido).filter_by(sector_id=sector.id, fecha_desde=hoy).first():
        db.session.commit()
        print(f">>> Ya había personas extra para {hoy}. No se duplicaron.")
        return

    # 3. Pedido autorizado para hoy, con una línea por persona y comida
    pedido = Pedido(
        sector_id=sector.id, usuario_creador_id=jefe.id,
        fecha_desde=hoy, fecha_hasta=hoy, estado=EstadoPedidoEnum.autorizado,
    )
    db.session.add(pedido)

    detalles = {}
    for dni, _, _, _, comidas in PERSONAS:
        persona = personas[dni]
        for comida in comidas:
            d = DetallePedido(
                pedido=pedido, personal_id=persona.id, sector_id=sector.id, fecha=hoy,
                tipo_comida=comida, tipo_menu_id=persona.tipo_menu_id,
                condicion=CondicionEnum.regular,
                estado_autorizacion=EstadoAutorizacionEnum.autorizada,
            )
            db.session.add(d)
            detalles[(dni, comida)] = d
    db.session.flush()   # para que los detalles tengan id

    # 4. El desayuno de José ya entregado, para ver el estado "Entregada"
    entrega = Entrega(usuario_entrega_id=comedor.id, personal_retiro_id=personas["40111001"].id)
    db.session.add(entrega)
    db.session.flush()
    db.session.add(DetalleEntrega(entrega_id=entrega.id,
                                  detalle_pedido_id=detalles[("40111001", D)].id))

    db.session.commit()
    print(f">>> Personas extra creadas para {hoy} en {sector.nombre}.")
