"""Lógica de negocio para consultar comidas autorizadas y su estado de entrega."""
from sqlalchemy import or_

from src.core.database import db
from src.core.models.DetalleEntrega import DetalleEntrega
from src.core.models.DetallePedido import DetallePedido, EstadoAutorizacionEnum, TipoComidaEnum
from src.core.models.Pedido import EstadoPedidoEnum, Pedido
from src.core.models.Personal import Personal


def consulta_comidas_autorizadas():
    """
    Arma la consulta de comidas autorizadas junto con el id de su entrega (si existe).

    Una comida se considera autorizada cuando el pedido está autorizado y,
    además, su detalle quedó autorizado. Si el detalle tiene un DetalleEntrega
    asociado (outer join), la comida ya fue entregada.
    """
    return (
        db.session.query(DetallePedido, DetalleEntrega.entrega_id)
        .join(Pedido, DetallePedido.pedido_id == Pedido.id)
        .join(Personal, DetallePedido.personal_id == Personal.id)
        .outerjoin(DetalleEntrega, DetalleEntrega.detalle_pedido_id == DetallePedido.id)
        .filter(
            Pedido.estado == EstadoPedidoEnum.autorizado,
            DetallePedido.estado_autorizacion == EstadoAutorizacionEnum.autorizada,
        )
    )


def _ordenar(consulta):
    """Ordena los resultados por fecha, apellido, nombre y tipo de comida."""
    return consulta.order_by(
        DetallePedido.fecha,
        Personal.apellido,
        Personal.nombre,
        DetallePedido.tipo_comida,
    )



def buscar_comidas_autorizadas(fecha_desde=None, fecha_hasta=None, dni=None, nombre=None,
                                sector_id=None, tipo_comida=None):
    """
    Busca comidas autorizadas aplicando los filtros recibidos (todos opcionales y combinables).

    Args:
        fecha_desde: date de inicio del rango.
        fecha_hasta: date de fin del rango.
        dni: DNI exacto de la persona.
        nombre: texto a buscar en nombre o apellido.
        sector_id: id del sector del pedido.
        tipo_comida: TipoComidaEnum.

    Returns:
        Lista de tuplas (DetallePedido, entrega_id o None).
    """
    consulta = consulta_comidas_autorizadas()
    if fecha_desde and fecha_hasta:
        consulta = consulta.filter(DetallePedido.fecha.between(fecha_desde, fecha_hasta))
    if dni:
        consulta = consulta.filter(Personal.dni == dni)
    if nombre:
        patron = f"%{nombre}%"
        consulta = consulta.filter(
            or_(Personal.nombre.ilike(patron), Personal.apellido.ilike(patron))
        )
    if sector_id:
        consulta = consulta.filter(DetallePedido.sector_id == sector_id)
    if tipo_comida:
        consulta = consulta.filter(DetallePedido.tipo_comida == tipo_comida)
    return _ordenar(consulta).all()


def comidas_autorizadas_de_persona(personal_id, fecha):
    """
    Devuelve las comidas autorizadas de una persona para una fecha.

    Returns:
        Lista de tuplas (DetallePedido, entrega_id o None).
    """
    consulta = consulta_comidas_autorizadas().filter(
        DetallePedido.personal_id == personal_id,
        DetallePedido.fecha == fecha,
    )
    return _ordenar(consulta).all()


def obtener_persona(personal_id):
    """Devuelve la persona con ese id o None si no existe."""
    return db.session.get(Personal, personal_id)


def serializar_persona(persona):
    """Convierte una persona en un diccionario para la API."""
    return {
        "id": persona.id,
        "dni": persona.dni,
        "nombre": persona.nombre,
        "apellido": persona.apellido,
    }


def serializar_comida(detalle, entrega_id):
    """
    Convierte un detalle de pedido autorizado en un diccionario para la API.

    El tipo de menú es el guardado en el detalle del pedido (histórico),
    no el que tenga hoy la ficha de la persona.
    """
    return {
        "detalle_pedido_id": detalle.id,
        "fecha": detalle.fecha.isoformat(),
        "tipo_comida": detalle.tipo_comida.value,
        "condicion": detalle.condicion.value,
        "persona": serializar_persona(detalle.personal),
        "sector": {"id": detalle.sector.id, "nombre": detalle.sector.nombre},
        "tipo_menu": {"id": detalle.tipo_menu.id, "nombre": detalle.tipo_menu.nombre},
        "entregada": entrega_id is not None,
        "entrega_id": entrega_id,
    }


def resumir(filas):
    """
    Calcula cuánto de lo autorizado ya fue entregado.

    Returns:
        Diccionario con total_autorizadas, total_entregadas y total_pendientes.
    """
    total = len(filas)
    entregadas = sum(1 for _, entrega_id in filas if entrega_id is not None)
    return {
        "total_autorizadas": total,
        "total_entregadas": entregadas,
        "total_pendientes": total - entregadas,
    }

def estados_vacios():
    """Las 4 comidas arrancan como no autorizadas."""
    return {tipo.value: "no_autorizada" for tipo in TipoComidaEnum}


def agrupar_por_persona(filas):
    """
    Convierte la lista de comidas en una lista de personas con el estado de cada comida.

    Una persona aparece una vez por día. Cada comida queda como:
        - "entregada": autorizada y ya retirada (tiene entrega).
        - "pendiente": autorizada pero todavía no retirada.
        - "no_autorizada": no tiene autorización ese día.

    Args:
        filas: lista de tuplas (DetallePedido, entrega_id o None), ya ordenadas.

    Returns:
        Lista de diccionarios {persona, fecha, sector, tipo_menu, comidas}.
    """
    personas = {}
    for detalle, entrega_id in filas:
        clave = (detalle.personal_id, detalle.fecha)
        if clave not in personas:
            personas[clave] = {
                "persona": serializar_persona(detalle.personal),
                "fecha": detalle.fecha.isoformat(),
                "sectores": [],
                "tipos_menu": [],
                "comidas": estados_vacios(),
            }
        item = personas[clave]
        estado = "entregada" if entrega_id is not None else "pendiente"
        item["comidas"][detalle.tipo_comida.value] = estado
        if detalle.sector.nombre not in item["sectores"]:
            item["sectores"].append(detalle.sector.nombre)
        if detalle.tipo_menu.nombre not in item["tipos_menu"]:
            item["tipos_menu"].append(detalle.tipo_menu.nombre)

    return [
        {
            "persona": item["persona"],
            "fecha": item["fecha"],
            "sector": ", ".join(item["sectores"]),
            "tipo_menu": ", ".join(item["tipos_menu"]),
            "comidas": item["comidas"],
        }
        for item in personas.values()
    ]

def paginar(items, page, per_page):
    """
    Devuelve la página pedida de una lista ya armada.

    Returns:
        Tupla (items de la página, total, cantidad de páginas).
    """
    total = len(items)
    pages = (total + per_page - 1) // per_page if total else 1
    inicio = (page - 1) * per_page
    return items[inicio:inicio + per_page], total, pages