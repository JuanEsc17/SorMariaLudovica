"""Consultas agregadas para los resúmenes de pedidos, autorizaciones y entregas."""
from sqlalchemy import Date, String, and_, case, cast, func, not_

from src.core.database import db
from src.core.models.DetalleEntrega import DetalleEntrega
from src.core.models.DetallePedido import DetallePedido, EstadoAutorizacionEnum
from src.core.models.Pedido import EstadoPedidoEnum, Pedido
from src.core.models.Sector import Sector
from src.core.models.TipoMenu import TipoMenu

ES_RESIDENTES = func.lower(Sector.nombre) == "residentes"

def _columnas_grupo(agrupar_por):
    """Devuelve las columnas por las que se agrupa según el agrupamiento pedido."""
    if agrupar_por == "semana":
        return [cast(func.date_trunc("week", DetallePedido.fecha), Date)]
    if agrupar_por == "mes":
        return [cast(func.date_trunc("month", DetallePedido.fecha), Date)]
    if agrupar_por == "sector":
        return [Sector.id, Sector.nombre]
    if agrupar_por == "comida":
        return [DetallePedido.tipo_comida]
    if agrupar_por == "menu":
        return [TipoMenu.id, TipoMenu.nombre]
    if agrupar_por == "condicion":
        return [case((ES_RESIDENTES, "residentes"),
                     else_=cast(DetallePedido.condicion, String))]
    return [DetallePedido.fecha]


def _grupo(agrupar_por, valores):
    """Arma el identificador del grupo para la respuesta JSON."""
    if agrupar_por in ("sector", "menu"):
        return {"id": valores[0], "nombre": valores[1]}
    if agrupar_por == "comida":
        return valores[0].value
    if agrupar_por == "mes":
        return valores[0].strftime("%Y-%m")
    if agrupar_por == "condicion":
        return valores[0]          # "regular" | "excepcion" | "residentes"
    return valores[0].isoformat()  # dia, o el lunes de la semana


def resumen(fecha_desde, fecha_hasta, agrupar_por="dia",
            sector_id=None, tipo_comida=None, tipo_menu_id=None,
             condicion=None, estado=None):
    """
    Cuenta comidas pedidas, autorizadas y entregadas, agrupadas según `agrupar_por`.

    - pedidas: todas las líneas nominadas de pedido, en cualquier estado.
    - autorizadas: pedido autorizado y línea autorizada (mismo criterio que /authorized-meals).
    - entregadas: líneas que tienen un detalle de entrega asociado.

    Returns:
        Lista de diccionarios {"grupo", "pedidas", "autorizadas", "entregadas"}.
    """
    autorizada = and_(
        Pedido.estado == EstadoPedidoEnum.autorizado,
        DetallePedido.estado_autorizacion == EstadoAutorizacionEnum.autorizada,
    )
    columnas = _columnas_grupo(agrupar_por)

    consulta = (
        db.session.query(
            *columnas,
            func.count(DetallePedido.id),
            func.count(DetallePedido.id).filter(autorizada),
            func.count(DetalleEntrega.id),
        )
        .select_from(DetallePedido)
        .join(Pedido, DetallePedido.pedido_id == Pedido.id)
        .join(Sector, DetallePedido.sector_id == Sector.id)
        .join(TipoMenu, DetallePedido.tipo_menu_id == TipoMenu.id)
        .outerjoin(DetalleEntrega, DetalleEntrega.detalle_pedido_id == DetallePedido.id)
        .filter(DetallePedido.fecha.between(fecha_desde, fecha_hasta))
    )
    if sector_id:
        consulta = consulta.filter(DetallePedido.sector_id == sector_id)
    if tipo_comida:
        consulta = consulta.filter(DetallePedido.tipo_comida == tipo_comida)
    if tipo_menu_id:
        consulta = consulta.filter(DetallePedido.tipo_menu_id == tipo_menu_id)
    if condicion:
        consulta = consulta.filter(DetallePedido.condicion == condicion,
                                   not_(ES_RESIDENTES)) # Filtra los pedidos de residentes
    if estado:
        consulta = consulta.filter(Pedido.estado == estado)

    filas = consulta.group_by(*columnas).order_by(*columnas).all()

    n = len(columnas)
    return [
        {
            "grupo": _grupo(agrupar_por, fila[:n]),
            "pedidas": fila[n],
            "autorizadas": fila[n + 1],
            "entregadas": fila[n + 2],
        }
        for fila in filas
    ]

def totales_por_condicion(**filtros):
    """Totales regular, excepción, residentes y general (ignora agrupar_por).
    Args: 
        filtros: los mismos que resumen(), excepto agrupar_por (se pisa con "condicion").
    """
    filtros = {**filtros, "agrupar_por": "condicion"}   # pisa el agrupar_por que venga
    metricas = ("pedidas", "autorizadas", "entregadas")
    claves = ("regular", "excepcion", "residentes")

    totales = {c: dict.fromkeys(metricas, 0) for c in claves}   # arranca todo en 0
    for grupo in resumen(**filtros):
        totales[grupo["grupo"]] = {m: grupo[m] for m in metricas}
    totales["total"] = {m: sum(totales[c][m] for c in claves) for m in metricas}
    return totales