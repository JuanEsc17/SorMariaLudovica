"""Lógica de negocio y reglas de autorización de pedidos de comidas."""
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple

from flask import current_app
from sqlalchemy import exists, func, select
from sqlalchemy.orm import joinedload

from src.core.database import db
from src.core.models.DetalleEntrega import DetalleEntrega
from src.core.models.DetallePedido import DetallePedido, EstadoAutorizacionEnum
from src.core.models.Pedido import EstadoPedidoEnum, Pedido
from src.core.models.RegistroOperacion import RegistroOperacion
from src.core.models.TipoMenu import TipoMenu
from src.core.services.ajuste_service import AjusteService


def listar_autorizaciones(filtros: dict) -> dict:
    """Lista pedidos pendientes o autorizados para el Servicio de Alimentación."""
    cond_detalle = []
    if "tipo_comida" in filtros:
        cond_detalle.append(DetallePedido.tipo_comida == filtros["tipo_comida"])
    if "tipo_menu_id" in filtros:
        cond_detalle.append(DetallePedido.tipo_menu_id == filtros["tipo_menu_id"])

    base_conds = []
    if "sector_id" in filtros:
        base_conds.append(Pedido.sector_id == filtros["sector_id"])
    if "estado" in filtros:
        base_conds.append(Pedido.estado == filtros["estado"])
    if "fecha_desde" in filtros:
        base_conds.append(Pedido.fecha_hasta >= filtros["fecha_desde"])
    if "fecha_hasta" in filtros:
        base_conds.append(Pedido.fecha_desde <= filtros["fecha_hasta"])
    if cond_detalle:
        base_conds.append(
            exists().where(DetallePedido.pedido_id == Pedido.id, *cond_detalle)
        )

    # 1. Total de registros para paginación
    count_stmt = select(func.count(Pedido.id)).where(*base_conds)
    total = db.session.scalar(count_stmt) or 0

    # 2. El tamaño de página lo define el ajuste del sistema, no el cliente
    page = filtros.get("page", 1)
    per_page = AjusteService.items_por_pagina()

    # 3. Pedidos ordenados cronológicamente
    stmt = (
        select(Pedido)
        .options(
            joinedload(Pedido.sector),
            joinedload(Pedido.creador),
            joinedload(Pedido.autorizador),
        )
        .where(*base_conds)
        .order_by(Pedido.fecha_creacion.desc(), Pedido.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    items = db.session.execute(stmt).scalars().all()
    current_app.logger.debug(
        "Listado de autorizaciones: %s de %s pedidos (página %s)", len(items), total, page
    )

    totales_dict = _obtener_totales_pedidos_y_autorizados([p.id for p in items], cond_detalle)
    pages = (total + per_page - 1) // per_page if total > 0 else 1

    return {
        "items": [
            _serializar_resumen_autorizacion(
                p, totales_dict.get(p.id, {"pedidos": [], "autorizados": []})
            )
            for p in items
        ],
        "total": total,
        "page": page,
        "pages": pages,
        "per_page": per_page,
    }

def obtener_fechas_con_pedidos(filtros: dict) -> List[dict]:
    """Obtiene las fechas que contienen pedidos en un rango, con totales por estado."""
    f_desde = filtros["fecha_desde"]
    f_hasta = filtros["fecha_hasta"]

    conds = [
        Pedido.fecha_hasta >= f_desde,
        Pedido.fecha_desde <= f_hasta,
    ]
    if "sector_id" in filtros:
        conds.append(Pedido.sector_id == filtros["sector_id"])
    if "estado" in filtros:
        conds.append(Pedido.estado == filtros["estado"])
    stmt = select(Pedido).where(*conds)
    pedidos = db.session.execute(stmt).scalars().all()
    conteo_por_fecha = defaultdict(lambda: {
        "pendientes": 0,
        "autorizados": 0,
        "rechazados": 0,
    })
    for p in pedidos:
        ini = max(p.fecha_desde, f_desde)
        fin = min(p.fecha_hasta, f_hasta)
        curr = ini
        while curr <= fin:
            if p.estado == EstadoPedidoEnum.confirmado:
                conteo_por_fecha[curr]["pendientes"] += 1
            elif p.estado == EstadoPedidoEnum.autorizado:
                conteo_por_fecha[curr]["autorizados"] += 1
            elif p.estado == EstadoPedidoEnum.rechazado:
                conteo_por_fecha[curr]["rechazados"] += 1
            curr += timedelta(days=1)
    resultado = []
    for dia in sorted(conteo_por_fecha.keys()):
        counts = conteo_por_fecha[dia]
        total = counts["pendientes"] + counts["autorizados"] + counts["rechazados"]
        if total > 0:
            resultado.append({
                "fecha": dia.isoformat(),
                "pendientes": counts["pendientes"],
                "autorizados": counts["autorizados"],
                "rechazados": counts["rechazados"],
                "total": total,
            })
    current_app.logger.debug(
        "Fechas con pedidos entre %s y %s: %s fechas encontradas", f_desde, f_hasta, len(resultado)
    )
    return resultado

def obtener_pedido_para_autorizar(pedido_id: int) -> Tuple[Optional[dict], Optional[str], int]:
    """Obtiene el detalle completo de un pedido para su revisión y autorización."""
    stmt = (
        select(Pedido)
        .options(
            joinedload(Pedido.sector),
            joinedload(Pedido.creador),
            joinedload(Pedido.autorizador),
            joinedload(Pedido.detalles).joinedload(DetallePedido.personal),
            joinedload(Pedido.detalles).joinedload(DetallePedido.tipo_menu),
        )
        .where(Pedido.id == pedido_id)
    )
    pedido = db.session.execute(stmt).unique().scalars().first()

    if not pedido:
        current_app.logger.warning("Consulta de un pedido inexistente: %s", pedido_id)
        return None, "El pedido solicitado no existe.", 404

    return _serializar_detalle_autorizacion(pedido), None, 200


def autorizar_pedido(
    pedido_id: int,
    usuario_id: int,
    decisiones: Dict[int, bool],
    fecha_modificacion: Optional[str] = None,
) -> Tuple[Optional[dict], Optional[str], int]:
    """Autoriza nominadamente un pedido indicando las decisiones por comensal y comida."""
    pedido = db.session.get(Pedido, pedido_id, with_for_update=True)
    if not pedido:
        current_app.logger.warning(
            "Usuario %s intentó autorizar un pedido inexistente: %s", usuario_id, pedido_id
        )
        return None, "El pedido no existe.", 404

    # Regla: cambios simultáneos sobre un pedido (concurrencia optimista)
    if fecha_modificacion is not None and pedido.fecha_modificacion:
        actual_str = pedido.fecha_modificacion.isoformat()
        coincide = False
        if actual_str == fecha_modificacion:
            coincide = True
        else:
            try:
                dt_enviada = datetime.fromisoformat(fecha_modificacion.replace("Z", "+00:00"))
                actual = pedido.fecha_modificacion
                if actual.tzinfo is None and dt_enviada.tzinfo is not None:
                    dt_enviada = dt_enviada.replace(tzinfo=None)
                elif actual.tzinfo is not None and dt_enviada.tzinfo is None:
                    actual = actual.replace(tzinfo=None)
                if abs((actual - dt_enviada).total_seconds()) < 1.0:
                    coincide = True
            except Exception:
                coincide = False

        if not coincide:
            current_app.logger.warning(
                "Conflicto de concurrencia al autorizar pedido %s: fecha_modificacion enviada '%s' != actual '%s'",
                pedido_id, fecha_modificacion, actual_str,
            )
            return (
                None,
                "El pedido fue modificado por otro usuario. Por favor, recargue el pedido para revisar la versión actual.",
                409,
            )

    # Regla: un pedido rechazado no puede autorizarse ni corregirse
    if pedido.estado == EstadoPedidoEnum.rechazado:
        current_app.logger.warning(
            "Usuario %s intentó autorizar el pedido rechazado %s",
            usuario_id, pedido_id,
        )
        return None, "Un pedido rechazado no puede ser autorizado ni corregido.", 409

    # Regla: los pedidos de días anteriores no pueden autorizarse ni corregirse
    hoy = date.today()
    if pedido.fecha_hasta < hoy:
        current_app.logger.warning(
            "Usuario %s intentó autorizar o corregir el pedido %s de una fecha anterior (%s)",
            usuario_id, pedido_id, pedido.fecha_hasta,
        )
        return None, "No se pueden autorizar ni corregir pedidos de días anteriores.", 409

    # Regla: un pedido ya autorizado puede volver a editarse mientras ninguna de sus comidas haya sido entregada
    stmt_entregas = select(exists().where(
        DetalleEntrega.detalle_pedido_id == DetallePedido.id,
        DetallePedido.pedido_id == pedido_id,
    ))
    tiene_entregas = db.session.execute(stmt_entregas).scalar()
    if tiene_entregas:
        current_app.logger.warning(
            "Usuario %s intentó corregir el pedido %s pero ya tiene comidas entregadas",
            usuario_id, pedido_id,
        )
        return None, "No se puede corregir la autorización porque ya se entregaron comidas de este pedido.", 409

    # Regla: solo pueden autorizarse solicitudes que formen parte del pedido original
    ids_del_pedido = {d.id for d in pedido.detalles}
    detalles_ajenos = sorted(d_id for d_id in decisiones if d_id not in ids_del_pedido)
    if detalles_ajenos:
        current_app.logger.warning(
            "Usuario %s intentó autorizar solicitudes ajenas al pedido %s: %s",
            usuario_id, pedido_id, detalles_ajenos,
        )
        return (
            None,
            f"Las siguientes solicitudes no pertenecen a este pedido: {detalles_ajenos}",
            400,
        )

    try:
        ahora = func.now()
        d: DetallePedido
        for d in pedido.detalles:
            if d.id in decisiones:
                nuevo_estado = (
                    EstadoAutorizacionEnum.autorizada
                    if decisiones[d.id]
                    else EstadoAutorizacionEnum.no_autorizada
                )
                estado_anterior = d.estado_autorizacion

                # Regla: registra el usuario, la fecha, la hora y el estado anterior de cada solicitud modificada
                if nuevo_estado != estado_anterior:
                    registro = RegistroOperacion(
                        usuario_id=usuario_id,
                        tipo_operacion="CORRECCION_AUTORIZACION",
                        tabla_afectada="detalles_pedido",
                        id_registro=d.id,
                        descripcion=(
                            f"Cambio de estado de '{estado_anterior.value}' a '{nuevo_estado.value}' "
                            f"para la solicitud {d.id} (persona {d.personal_id}, comida {d.tipo_comida.value}) "
                            f"del pedido {pedido_id}."
                        ),
                    )
                    db.session.add(registro)

                    d.estado_autorizacion = nuevo_estado
                    d.usuario_autorizador_id = usuario_id
                    d.fecha_autorizacion = ahora

        pedido.estado = EstadoPedidoEnum.autorizado
        pedido.usuario_autorizador_id = usuario_id
        pedido.fecha_autorizacion = ahora
        db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Error al autorizar el pedido %s (usuario %s)", pedido_id, usuario_id
        )
        return None, "No se pudo guardar la autorización. Intente nuevamente.", 500

    autorizadas = sum(1 for v in decisiones.values() if v)
    current_app.logger.info(
        "Pedido %s autorizado por el usuario %s (%s autorizadas, %s no autorizadas)",
        pedido_id, usuario_id, autorizadas, len(decisiones) - autorizadas,
    )
    return _serializar_detalle_autorizacion(pedido), None, 200


def rechazar_pedido(
    pedido_id: int, usuario_id: int, motivo: Optional[str] = None
) -> Tuple[Optional[dict], Optional[str], int]:
    """Rechaza completamente un pedido impidiendo su posterior entrega en el comedor."""
    pedido = db.session.get(Pedido, pedido_id, with_for_update=True)
    if not pedido:
        current_app.logger.warning(
            "Usuario %s intentó rechazar un pedido inexistente: %s", usuario_id, pedido_id
        )
        return None, "El pedido no existe.", 404

    # Regla: no pueden rechazarse pedidos de días anteriores
    hoy = date.today()
    if pedido.fecha_hasta < hoy:
        current_app.logger.warning(
            "Usuario %s intentó rechazar el pedido %s de una fecha anterior (%s)",
            usuario_id, pedido_id, pedido.fecha_hasta,
        )
        return None, "No se pueden rechazar pedidos de días anteriores.", 409

    # Regla: 409 si ya estaba rechazado
    if pedido.estado == EstadoPedidoEnum.rechazado:
        current_app.logger.warning(
            "Usuario %s intentó rechazar el pedido %s ya rechazado", usuario_id, pedido_id
        )
        return None, "El pedido ya se encuentra rechazado.", 409

    # Regla: para dejar sin efecto un pedido ya autorizado se corrige su autorización marcando las solicitudes como no autorizadas
    if pedido.estado == EstadoPedidoEnum.autorizado:
        current_app.logger.warning(
            "Usuario %s intentó rechazar el pedido %s ya autorizado", usuario_id, pedido_id
        )
        return (
            None,
            "No se puede rechazar un pedido que ya se encuentra autorizado. Para dejarlo sin efecto, corrija su autorización marcando las solicitudes como no autorizadas.",
            409,
        )

    try:
        ahora = func.now()
        pedido.estado = EstadoPedidoEnum.rechazado
        pedido.motivo_rechazo = motivo
        pedido.usuario_autorizador_id = usuario_id
        pedido.fecha_autorizacion = ahora

        # Todos los detalles pendientes se marcan como no autorizados
        d: DetallePedido
        for d in pedido.detalles:
            if d.estado_autorizacion == EstadoAutorizacionEnum.pendiente:
                d.estado_autorizacion = EstadoAutorizacionEnum.no_autorizada
                d.usuario_autorizador_id = usuario_id
                d.fecha_autorizacion = ahora
        db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Error al rechazar el pedido %s (usuario %s)", pedido_id, usuario_id
        )
        return None, "No se pudo registrar el rechazo. Intente nuevamente.", 500

    current_app.logger.info(
        "Pedido %s rechazado por el usuario %s (motivo: %s)",
        pedido_id, usuario_id, motivo or "sin motivo",
    )
    return _serializar_detalle_autorizacion(pedido), None, 200


# FUNCIONES AUXILIARES PRIVADAS


def _obtener_totales_pedidos_y_autorizados(pedido_ids: List[int], cond_detalle: list) -> dict:
    """Calcula cantidades pedidas y autorizadas agrupadas por pedido, comida y menú."""
    if not pedido_ids:
        return {}

    stmt = (
        select(
            DetallePedido.pedido_id,
            DetallePedido.tipo_comida,
            TipoMenu.id,
            TipoMenu.nombre,
            func.count(DetallePedido.id).label("total_pedido"),
            func.count(DetallePedido.id)
            .filter(DetallePedido.estado_autorizacion == EstadoAutorizacionEnum.autorizada)
            .label("total_autorizado"),
        )
        .join(TipoMenu, TipoMenu.id == DetallePedido.tipo_menu_id)
        .where(DetallePedido.pedido_id.in_(pedido_ids), *cond_detalle)
        .group_by(
            DetallePedido.pedido_id,
            DetallePedido.tipo_comida,
            TipoMenu.id,
            TipoMenu.nombre,
        )
        .order_by(DetallePedido.pedido_id, DetallePedido.tipo_comida, TipoMenu.id)
    )

    resultado = defaultdict(lambda: {"pedidos": [], "autorizados": []})
    for p_id, comida, menu_id, menu_nom, cant_pedida, cant_autorizada in db.session.execute(stmt):
        resultado[p_id]["pedidos"].append({
            "tipo_comida": comida.value,
            "tipo_menu_id": menu_id,
            "tipo_menu": menu_nom,
            "cantidad": cant_pedida,
        })
        if cant_autorizada > 0:
            resultado[p_id]["autorizados"].append({
                "tipo_comida": comida.value,
                "tipo_menu_id": menu_id,
                "tipo_menu": menu_nom,
                "cantidad": cant_autorizada,
            })

    return resultado


def _serializar_resumen_autorizacion(pedido: Pedido, totales: dict) -> dict:
    """Serializa la vista resumida de un pedido para la bandeja de autorizaciones."""
    creador_nombre = (
        f"{pedido.creador.nombre} {pedido.creador.apellido}"
        if pedido.creador
        else "Desconocido"
    )
    autorizador_nombre = (
        f"{pedido.autorizador.nombre} {pedido.autorizador.apellido}"
        if pedido.autorizador
        else None
    )

    return {
        "id": pedido.id,
        "sector_id": pedido.sector_id,
        "sector": pedido.sector.nombre if pedido.sector else None,
        "periodicidad": pedido.periodicidad.value,
        "fecha_desde": pedido.fecha_desde.isoformat(),
        "fecha_hasta": pedido.fecha_hasta.isoformat(),
        "estado": pedido.estado.value,
        "motivo_rechazo": pedido.motivo_rechazo,
        "creado_por": creador_nombre,
        "autorizado_por": autorizador_nombre,
        "fecha_creacion": pedido.fecha_creacion.isoformat() if pedido.fecha_creacion else None,
        "fecha_autorizacion": pedido.fecha_autorizacion.isoformat() if pedido.fecha_autorizacion else None,
        "fecha_modificacion": pedido.fecha_modificacion.isoformat() if pedido.fecha_modificacion else None,
        "totales_pedidos": totales["pedidos"],
        "totales_autorizados": totales["autorizados"],
    }


def _serializar_detalle_autorizacion(pedido: Pedido) -> dict:
    """Serializa el detalle exhaustivo del pedido para revisión nominada."""
    totales_dict = _obtener_totales_pedidos_y_autorizados([pedido.id], []).get(
        pedido.id, {"pedidos": [], "autorizados": []}
    )
    resumen = _serializar_resumen_autorizacion(pedido, totales_dict)

    detalles_personas = []
    d: DetallePedido
    for d in sorted(pedido.detalles, key=lambda x: (x.fecha, x.tipo_comida.value)):
        persona_rel = d.personal
        tipo_pers = (
            persona_rel.tipo_personal.nombre
            if (persona_rel and persona_rel.tipo_personal)
            else None
        )

        detalles_personas.append({
            "id": d.id,
            "personal_id": d.personal_id,
            "nombre": persona_rel.nombre if persona_rel else "",
            "apellido": persona_rel.apellido if persona_rel else "",
            "dni": persona_rel.dni if persona_rel else "",
            "tipo_personal": tipo_pers,
            "fecha": d.fecha.isoformat(),
            "tipo_comida": d.tipo_comida.value,
            "tipo_menu_id": d.tipo_menu_id,
            "tipo_menu": d.tipo_menu.nombre if d.tipo_menu else None,
            "condicion": d.condicion.value,
            "estado_autorizacion": d.estado_autorizacion.value,
            "usuario_autorizador_id": d.usuario_autorizador_id,
            "fecha_autorizacion": d.fecha_autorizacion.isoformat() if d.fecha_autorizacion else None,
        })

    resumen["detalles"] = detalles_personas
    return resumen