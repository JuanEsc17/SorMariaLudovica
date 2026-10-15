"""
Datos de prueba para los endpoints de comidas autorizadas.

Crea (si no existen) roles, usuarios de prueba, un sector, personal,
un pedido autorizado para HOY y una entrega, para poder probar
GET /api/authorized-meals y GET /api/authorized-meals/<person_id>.

Uso (después de seed.py): poetry run python seed_comidas_autorizadas.py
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
    DetallePedido,
    TipoComidaEnum,
    EstadoAutorizacionEnum,
    CondicionEnum,
)
from src.core.models.Entrega import Entrega
from src.core.models.DetalleEntrega import DetalleEntrega


def obtener_o_crear(modelo, filtro, **valores):
    """Busca un registro por `filtro`; si no existe lo crea con `filtro` + `valores`."""
    instancia = db.session.query(modelo).filter_by(**filtro).first()
    if not instancia:
        instancia = modelo(**filtro, **valores)
        db.session.add(instancia)
        db.session.flush()
    return instancia


def seed_comidas_autorizadas():
    """
    Datos de prueba para comidas autorizadas y entregas.

    Crea personal, un pedido autorizado para HOY y una entrega.
    Requiere los datos base de seed.py. Se ejecuta con: python seed.py --demo
    """

    hoy = date.today()

    comedor = db.session.query(Usuario).filter_by(
        email="comedor@hospital.com").first()
    jefe = db.session.query(Usuario).filter_by(
        email="jefe.quirofano@hospital.com").first()
    if not comedor or not jefe:
        print(">>> Faltan los usuarios de prueba: corré primero seed.py.")
        return

    sector = obtener_o_crear(Sector, {"nombre": "Quirófano"},
                                 descripcion="Área de cirugías centrales",
                                 activo=True)

    fijo = db.session.query(TipoPersonal).filter_by(
        nombre="Personal Fijo").first()
    general = db.session.query(TipoMenu).filter_by(
        nombre="General").first()
    vegetariano = db.session.query(TipoMenu).filter_by(
        nombre="Vegetariano").first()


    datos_personal = [
            ("30111222", "Lucia", "Gomez", general),
            ("30333444", "Martin", "Perez", general),
            ("30555666", "Sofia", "Diaz", vegetariano),
    ]
    personas = [
        obtener_o_crear(
            Personal, {"dni": dni},
            nombre=nombre, apellido=apellido,
            tipo_personal_id=fijo.id, sector_id=sector.id,
            tipo_menu_id=menu.id, activo=True,
        )
        for dni, nombre, apellido, menu in datos_personal
    ]

    ya_cargado = db.session.query(Pedido).filter_by(sector_id=sector.id, fecha_desde=hoy).first()
    if ya_cargado:
        db.session.commit()
        print(f">>> Ya había datos de prueba para {hoy}. No se duplicaron.")
        return


    def detalle(pedido, persona, comida, estado, menu=None):
        """Crea una línea de pedido para hoy."""
        d = DetallePedido(
            pedido=pedido, personal_id=persona.id, sector_id=sector.id, fecha=hoy,
            tipo_comida=comida, tipo_menu_id=(menu or persona.tipo_menu_id),
            condicion=CondicionEnum.regular, estado_autorizacion=estado,
        )
        db.session.add(d)
        return d

    # Pedido AUTORIZADO
    autorizado = Pedido(
        sector_id=sector.id, usuario_creador_id=jefe.id,
        fecha_desde=hoy, fecha_hasta=hoy, estado=EstadoPedidoEnum.autorizado,
    )
    db.session.add(autorizado)
    lucia_almuerzo = detalle(autorizado, personas[0], TipoComidaEnum.almuerzo, EstadoAutorizacionEnum.autorizada)
    detalle(autorizado, personas[1], TipoComidaEnum.almuerzo, EstadoAutorizacionEnum.autorizada)
    detalle(autorizado, personas[2], TipoComidaEnum.cena, EstadoAutorizacionEnum.autorizada, vegetariano.id)
    # No debe aparecer: detalle no autorizado
    detalle(autorizado, personas[0], TipoComidaEnum.cena, EstadoAutorizacionEnum.no_autorizada)

    # No debe aparecer: pedido solo confirmado
    confirmado = Pedido(
        sector_id=sector.id, usuario_creador_id=jefe.id,
        fecha_desde=hoy, fecha_hasta=hoy, estado=EstadoPedidoEnum.confirmado,
    )
    db.session.add(confirmado)
    detalle(confirmado, personas[1], TipoComidaEnum.merienda, EstadoAutorizacionEnum.pendiente)
    db.session.flush()

    # Entrega del almuerzo de Lucia
    entrega = Entrega(usuario_entrega_id=comedor.id, personal_retiro_id=personas[0].id)
    db.session.add(entrega)
    db.session.flush()
    db.session.add(DetalleEntrega(entrega_id=entrega.id, detalle_pedido_id=lucia_almuerzo.id))

    db.session.commit()
    print(f">>> Datos de prueba creados para {hoy}.")
    print(f">>> Personal: " + ", ".join(f"{p.nombre} {p.apellido} (id={p.id})" for p in personas))
