"""Lógica de negocio y reglas del dominio para pedidos de comidas (requests)."""
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List, Optional, Tuple
from flask import current_app
from sqlalchemy import exists, func, select
from sqlalchemy.orm import joinedload
from src.core.database import db
from src.core.models.DetallePedido import (CondicionEnum,DetallePedido,EstadoAutorizacionEnum,TipoComidaEnum)
from src.core.models.Pedido import EstadoPedidoEnum, Pedido
from src.core.models.Personal import Personal
from src.core.models.Sector import Sector
from src.core.models.TipoMenu import TipoMenu
from src.core.services.ajuste_service import AjusteService
from src.core.services.cupo_service import CupoService

def listar_pedidos(sector_id: int, filtros: dict) -> dict:
    """Lista los pedidos de un sector con filtros y paginación del servidor."""
    cond_detalle = []
    if "tipo_comida" in filtros:
        cond_detalle.append(DetallePedido.tipo_comida == filtros["tipo_comida"])
    if "tipo_menu_id" in filtros:
        cond_detalle.append(DetallePedido.tipo_menu_id == filtros["tipo_menu_id"])

    # Consulta base filtrada por el sector del usuario
    base_conds = [Pedido.sector_id == sector_id]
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

    # 2. el tamaño de página lo define el ajuste del sistema, no el cliente
    page = filtros.get("page", 1)
    per_page = AjusteService.items_por_pagina()

    stmt = (
        select(Pedido)
        .options(joinedload(Pedido.creador))
        .where(*base_conds)
        .order_by(Pedido.fecha_creacion.desc(), Pedido.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    items = db.session.execute(stmt).scalars().all()
    current_app.logger.debug(
        "Listado de pedidos del sector %s: %s de %s (página %s)",
        sector_id, len(items), total, page,
    )

    totales = _totales_por_pedido([p.id for p in items], cond_detalle)
    pages = (total + per_page - 1) // per_page if total > 0 else 1

    return {
        "items": [_serializar_pedido(p, totales.get(p.id, [])) for p in items],
        "total": total,
        "page": page,
        "pages": pages,
        "per_page": per_page,
    }

def obtener_pedido(pedido_id: int, sector_id: int) -> Tuple[Optional[dict], Optional[str], int]:
    """Obtiene el detalle completo de un pedido perteneciente al sector del Jefe."""
    stmt = (
        select(Pedido)
        .options(
            joinedload(Pedido.creador),
            joinedload(Pedido.detalles).joinedload(DetallePedido.personal),
            joinedload(Pedido.detalles).joinedload(DetallePedido.tipo_menu),
        )
        .where(Pedido.id == pedido_id)
    )
    pedido = db.session.execute(stmt).unique().scalars().first()

    if not pedido:
        current_app.logger.warning(
            "Sector %s consultó un pedido inexistente: %s", sector_id, pedido_id
        )
        return None, "El pedido solicitado no existe.", 404

    # Regla: Jefe de Servicio solo puede ver pedidos de su propio sector
    if pedido.sector_id != sector_id:
        current_app.logger.warning(
            "Sector %s intentó consultar el pedido %s del sector %s",
            sector_id, pedido_id, pedido.sector_id,
        )
        return None, "No tiene permisos para consultar pedidos de otro sector.", 403

    return _serializar_pedido_completo(pedido), None, 200

def crear_pedido(
    sector_id: int, usuario_id: int, datos: dict) -> Tuple[Optional[Any], Optional[str], int, Optional[Any]]:
    """Crea un nuevo pedido de comida para un sector calculando cupos automáticamente."""
    f_desde = datos["fecha_desde"]
    f_hasta = datos["fecha_hasta"]
    comidas_data: Dict[TipoComidaEnum, List[int]] = datos["comidas"]

    # Regla: el sector debe estar activo
    sector = db.session.get(Sector, sector_id)
    if sector is None or not sector.activo:
        current_app.logger.warning(
            "Usuario %s intentó crear un pedido en el sector inactivo %s",
            usuario_id, sector_id,
        )
        return None, "El sector está inactivo y no puede registrar nuevos pedidos.", 409, None

    # Regla: no se pueden crear pedidos para fechas pasadas ni cuyo horario de corte ya pasó.
    # En cargas semanales o mensuales, si algún día superó el corte, no se registra ningún día.
    dias_total = (f_hasta - f_desde).days + 1
    fechas_a_cargar = [f_desde + timedelta(days=offset) for offset in range(dias_total)]
    fechas_con_corte = _fechas_con_corte_superado(fechas_a_cargar)
    if fechas_con_corte:
        fechas_str = [f.isoformat() for f in fechas_con_corte]
        mensaje = (
            f"No se pueden registrar pedidos para fechas pasadas o cuyo horario de corte ya pasó: "
            f"{', '.join(fechas_str)}."
        )
        current_app.logger.warning(
            "Usuario %s intentó crear pedido con corte superado (sector %s): %s",
            usuario_id, sector_id, fechas_str,
        )
        return None, mensaje, 400, fechas_str
    # Regla: si alguno de los días del período ya tiene pedido para el sector,
    # no se registra ningún día de la carga (409 indicando fechas y request_id existentes).
    conflictos = _buscar_conflictos_fechas(sector_id, f_desde, f_hasta)
    if conflictos:
        fechas_desc = ", ".join(f"{c['fecha']} (pedido #{c['request_id']})" for c in conflictos)
        current_app.logger.warning(
            "Usuario %s: conflicto de fechas al crear pedido (sector %s): %s",
            usuario_id, sector_id, fechas_desc,
        )
        mensaje = (
            f"Ya existen pedidos registrados para este sector en las siguientes fechas: {fechas_desc}. "
            f"Para agregar comidas o personas use PUT /api/requests/{{request_id}}."
        )
        return None, mensaje, 409, conflictos

    # Validar las personas a incluir en el pedido
    personas_dict, error, status = _validar_personas(comidas_data, sector_id)
    if error:
        current_app.logger.warning(
            "Usuario %s: personas inválidas al crear pedido (sector %s): %s",
            usuario_id, sector_id, error,
        )
        return None, error, status, None

    # Regla: una persona no puede solicitarse dos veces para la misma fecha y comida
    mensaje = _persona_ya_solicitada(comidas_data, f_desde, f_hasta)
    if mensaje:
        current_app.logger.warning(
            "Usuario %s: solicitud duplicada al crear pedido (sector %s): %s",
            usuario_id, sector_id, mensaje,
        )
        return None, mensaje, 409, None

    dias_total = (f_hasta - f_desde).days + 1
    pedidos_creados: List[Pedido] = []

    try:
        for offset in range(dias_total):
            fecha_actual = f_desde + timedelta(days=offset)
            nuevo_pedido = Pedido(
                sector_id=sector_id,
                usuario_creador_id=usuario_id,
                periodicidad=datos["periodicidad"],
                fecha_desde=fecha_actual,
                fecha_hasta=fecha_actual,
                estado=EstadoPedidoEnum.confirmado,
            )
            db.session.add(nuevo_pedido)
            db.session.flush()
            _generar_detalles_pedido(
                nuevo_pedido, comidas_data, personas_dict, sector_id, fecha_actual, fecha_actual
            )
            pedidos_creados.append(nuevo_pedido)

        db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Error al crear el pedido (sector %s, usuario %s)", sector_id, usuario_id
        )
        return None, "No se pudo registrar el pedido. Intente nuevamente.", 500, None

    for p in pedidos_creados:
        current_app.logger.info(
            "Pedido %s creado por el usuario %s (sector %s, fecha %s)",
            p.id, usuario_id, sector_id, p.fecha_desde,
        )

    if dias_total == 1:
        resultado = _serializar_pedido_completo(pedidos_creados[0])
    else:
        resultado = [_serializar_pedido_completo(p) for p in pedidos_creados]

    return resultado, None, 201, None

def modificar_pedido(
    pedido_id: int, sector_id: int, datos: dict) -> Tuple[Optional[dict], Optional[str], int, Optional[Any]]:
    """Modifica un pedido en estado confirmado recalculando cupos Regular/Excepción."""
    pedido = db.session.get(Pedido, pedido_id, with_for_update=True)
    if not pedido:
        current_app.logger.warning(
            "Sector %s intentó modificar un pedido inexistente: %s", sector_id, pedido_id
        )
        return None, "El pedido no existe.", 404, None

    if pedido.sector_id != sector_id:
        current_app.logger.warning(
            "Sector %s intentó modificar el pedido %s del sector %s",
            sector_id, pedido_id, pedido.sector_id,
        )
        return None, "No tiene permisos para modificar un pedido de otro sector.", 403, None

    # Regla: solo puede modificarse un pedido en estado 'confirmado'
    if pedido.estado != EstadoPedidoEnum.confirmado:
        current_app.logger.warning(
            "Intento de modificar el pedido %s en estado '%s'",
            pedido_id, pedido.estado.value,
        )
        return (
            None,
            f"El pedido no puede modificarse porque ya se encuentra en estado '{pedido.estado.value}'.",
            409,
            None,
        )

    # Regla: el sector debe estar activo
    sector = db.session.get(Sector, sector_id)
    if sector is None or not sector.activo:
        current_app.logger.warning(
            "Intento de modificar el pedido %s con el sector %s inactivo",
            pedido_id, sector_id,
        )
        return None, "El sector está inactivo y no puede modificar pedidos.", 409, None

    f_desde = datos.get("fecha_desde", pedido.fecha_desde)
    f_hasta = datos.get("fecha_hasta", pedido.fecha_hasta)
    comidas_data = datos["comidas"]

    # Regla: no puede modificarse si ya superó su corte, ni asignarle fechas pasadas o con corte superado
    fechas_a_validar = {pedido.fecha_desde, f_desde, f_hasta}
    fechas_invalidas = _fechas_con_corte_superado(list(fechas_a_validar))
    if fechas_invalidas:
        fechas_str = [f.isoformat() for f in fechas_invalidas]
        mensaje = (
            f"El pedido no puede modificarse porque superó su horario de corte o se asignaron fechas pasadas: "
            f"{', '.join(fechas_str)}."
        )
        current_app.logger.warning(
            "Intento de modificar pedido %s con horario de corte superado: %s",
            pedido_id, fechas_str,
        )
        return None, mensaje, 400, fechas_str

    # Si cambiaron las fechas, no deben colisionar con otro pedido del sector
    conflictos = _buscar_conflictos_fechas(sector_id, f_desde, f_hasta, excluir_id=pedido_id)
    if conflictos:
        current_app.logger.warning(
            "Conflicto de fechas al modificar el pedido %s (%s a %s)",
            pedido_id, f_desde, f_hasta,
        )
        mensaje = f"La fecha indicada entra en conflicto con otro pedido existente (pedido #{conflictos[0]['request_id']})."
        return None, mensaje, 409, conflictos

    # Validar personas para recalcular cupos y condiciones (Regular/Excepción)
    personas_dict, error, status = _validar_personas(comidas_data, sector_id)
    if error:
        current_app.logger.warning(
            "Personas inválidas al modificar el pedido %s: %s", pedido_id, error
        )
        return None, error, status, None

    # Validar duplicados contra otros pedidos
    mensaje = _persona_ya_solicitada(comidas_data, f_desde, f_hasta, excluir_id=pedido_id)
    if mensaje:
        current_app.logger.warning(
            "Solicitud duplicada al modificar el pedido %s: %s", pedido_id, mensaje
        )
        return None, mensaje, 409, None

    try:
        if "periodicidad" in datos:
            pedido.periodicidad = datos["periodicidad"]
        pedido.fecha_desde = f_desde
        pedido.fecha_hasta = f_hasta

        # Regla: las solicitudes que se mantienen conservan su orden de incorporación
        # y las nuevas se agregan al final. Si se quita una regular, la primera excepción pasa a ser regular.
        _actualizar_detalles_con_orden_incorporacion(
            pedido, comidas_data, personas_dict, sector_id, f_desde
        )
        db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Error al modificar el pedido %s", pedido_id)
        return None, "No se pudo actualizar el pedido. Intente nuevamente.", 500, None

    current_app.logger.info(
        "Pedido %s modificado (sector %s, %s a %s)", pedido_id, sector_id, f_desde, f_hasta
    )
    return _serializar_pedido_completo(pedido), None, 200, None


def eliminar_pedido(pedido_id: int, sector_id: int) -> Tuple[bool, Optional[str], int, Optional[Any]]:
    """Elimina un pedido únicamente si se encuentra en estado confirmado y no superó su horario de corte."""
    pedido = db.session.get(Pedido, pedido_id, with_for_update=True)
    if not pedido:
        current_app.logger.warning(
            "Sector %s intentó eliminar un pedido inexistente: %s", sector_id, pedido_id
        )
        return False, "El pedido no existe.", 404, None
    if pedido.sector_id != sector_id:
        current_app.logger.warning(
            "Sector %s intentó eliminar el pedido %s del sector %s",
            sector_id, pedido_id, pedido.sector_id,
        )
        return False, "No tiene permisos para eliminar pedidos de otro sector.", 403, None

    # Regla: solo puede eliminarse en estado 'confirmado'
    if pedido.estado != EstadoPedidoEnum.confirmado:
        current_app.logger.warning(
            "Intento de eliminar el pedido %s en estado '%s'",
            pedido_id, pedido.estado.value,
        )
        return (
            False,
            f"No se puede eliminar un pedido que ya fue {pedido.estado.value} por el Servicio de Alimentación.",
            409,
            None,
        )

    # Regla: no puede eliminarse una vez pasado su horario de corte
    fechas_invalidas = _fechas_con_corte_superado([pedido.fecha_desde])
    if fechas_invalidas:
        fecha_str = pedido.fecha_desde.isoformat()
        mensaje = (
            f"El pedido no puede eliminarse porque ya superó su horario de corte (fecha: {fecha_str})."
        )
        current_app.logger.warning(
            "Intento de eliminar el pedido %s con horario de corte superado (%s)",
            pedido_id, fecha_str,
        )
        return False, mensaje, 400, [fecha_str]

    try:
        db.session.delete(pedido)
        db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Error al eliminar el pedido %s", pedido_id)
        return False, "No se pudo eliminar el pedido. Intente nuevamente.", 500, None

    current_app.logger.info("Pedido %s eliminado (sector %s)", pedido_id, sector_id)
    return True, None, 200, None

# FUNCIONES AUXILIARES PRIVADAS
def _persona_ya_solicitada(
    comidas_data: Dict[TipoComidaEnum, List[int]],
    desde: date,
    hasta: date,
    excluir_id: Optional[int] = None,
) -> Optional[str]:
    """Devuelve un mensaje si alguna persona ya fue solicitada (en cualquier sector)
    para la misma fecha y comida en un pedido no rechazado ni desautorizado; None si no hay conflicto."""
    for comida, personas_ids in comidas_data.items():
        stmt = (
            select(
                Personal.apellido,
                Personal.nombre,
                DetallePedido.fecha,
                Sector.nombre.label("sector_nombre"),
            )
            .select_from(DetallePedido)
            .join(Personal, Personal.id == DetallePedido.personal_id)
            .join(Pedido, Pedido.id == DetallePedido.pedido_id)
            .join(Sector, Sector.id == DetallePedido.sector_id)
            .where(
                DetallePedido.personal_id.in_(personas_ids),
                DetallePedido.tipo_comida == comida,
                DetallePedido.fecha.between(desde, hasta),
                Pedido.estado != EstadoPedidoEnum.rechazado,
                DetallePedido.estado_autorizacion != EstadoAutorizacionEnum.no_autorizada,
            )
        )
        if excluir_id is not None:
            stmt = stmt.where(Pedido.id != excluir_id)

        fila = db.session.execute(stmt).first()
        if fila:
            return (
                f"{fila.apellido}, {fila.nombre} ya está solicitado para "
                f"{comida.value} del {fila.fecha:%d/%m/%Y} en el sector {fila.sector_nombre}."
            )
    return None

def _buscar_conflictos_fechas(
    sector_id: int, desde: date, hasta: date, excluir_id: Optional[int] = None
) -> List[Dict[str, Any]]:
    """Busca si alguna fecha del rango ya tiene un pedido no rechazado para el sector.
    Devuelve la lista de conflictos: [{'fecha': 'YYYY-MM-DD', 'request_id': int}, ...]
    """
    stmt = (
        select(Pedido)
        .where(
            Pedido.sector_id == sector_id,
            Pedido.estado != EstadoPedidoEnum.rechazado,
            Pedido.fecha_desde <= hasta,
            Pedido.fecha_hasta >= desde,
        )
        .order_by(Pedido.fecha_desde.asc(), Pedido.id.asc())
    )
    if excluir_id is not None:
        stmt = stmt.where(Pedido.id != excluir_id)

    pedidos_existentes = db.session.execute(stmt).scalars().all()
    if not pedidos_existentes:
        return []

    conflictos = []
    dias_total = (hasta - desde).days + 1
    for offset in range(dias_total):
        dia = desde + timedelta(days=offset)
        for p in pedidos_existentes:
            if p.fecha_desde <= dia <= p.fecha_hasta:
                conflictos.append({
                    "fecha": dia.isoformat(),
                    "request_id": p.id,
                })
                break

    return conflictos

def _hay_conflicto_fechas(sector_id: int, desde: date, hasta: date, excluir_id: Optional[int] = None) -> bool:
    """True si el sector ya tiene un pedido vigente que se superpone con el rango."""
    return len(_buscar_conflictos_fechas(sector_id, desde, hasta, excluir_id)) > 0

def _validar_personas(
    comidas_data: Dict[TipoComidaEnum, List[int]], sector_id: int
) -> Tuple[Optional[Dict[int, Personal]], Optional[str], int]:
    """Carga y valida las personas incluidas en un pedido."""
    ids = {p_id for lista in comidas_data.values() for p_id in lista}

    stmt = (
        select(Personal)
        .options(joinedload(Personal.tipo_personal))
        .where(Personal.id.in_(ids))
    )
    personas = {p.id: p for p in db.session.execute(stmt).scalars().all()}

    for p_id in sorted(ids):
        persona = personas.get(p_id)
        if persona is None:
            return None, f"La persona con ID {p_id} no existe en el sistema.", 400

        nombre = f"{persona.nombre} {persona.apellido}"
        if not persona.activo:
            return None, f"La persona {nombre} está inactiva y no puede recibir comidas.", 400

        es_residente = (
            persona.tipo_personal is not None
            and persona.tipo_personal.nombre.strip().lower() == "residente"
        )
        if not es_residente and persona.sector_id != sector_id:
            return None, f"La persona {nombre} no pertenece a su sector.", 400

    return personas, None, 200

def _generar_detalles_pedido(
    pedido: Pedido,
    comidas_data: Dict[TipoComidaEnum, List[int]],
    personas_dict: Dict[int, Personal],
    sector_id: int,
    f_desde: date,
    f_hasta: date,
) -> None:
    """Genera las líneas nominadas de DetallePedido calculando cupo regular/excepción."""
    cupos_sector = CupoService.cupos_por_sector(sector_id)
    dias_total = (f_hasta - f_desde).days + 1

    for offset in range(dias_total):
        fecha_actual = f_desde + timedelta(days=offset)

        for tipo_comida, personas_ids in comidas_data.items():
            comida_key = tipo_comida.value if hasattr(tipo_comida, "value") else str(tipo_comida)
            cupo_max_regular = cupos_sector.get(comida_key, cupos_sector.get(tipo_comida, 0))

            for index, p_id in enumerate(personas_ids):
                persona = personas_dict[p_id]
                condicion = (CondicionEnum.regular if index < cupo_max_regular else CondicionEnum.excepcion)
                detalle = DetallePedido(
                    pedido_id=pedido.id,
                    personal_id=persona.id,
                    sector_id=sector_id,
                    fecha=fecha_actual,
                    tipo_comida=tipo_comida,
                    tipo_menu_id=persona.tipo_menu_id,  # Menú por defecto de la persona
                    condicion=condicion,
                    estado_autorizacion=EstadoAutorizacionEnum.pendiente,
                )
                pedido.detalles.append(detalle)


def _actualizar_detalles_con_orden_incorporacion(
    pedido: Pedido,
    comidas_data: Dict[TipoComidaEnum, List[int]],
    personas_dict: Dict[int, Personal],
    sector_id: int,
    fecha_pedido: date,
) -> None:
    """Actualiza los detalles del pedido preservando el orden de incorporación previo.
    Las solicitudes que se mantienen conservan su orden relativo; las nuevas se
    agregan al final. Luego se recalculan regular/excepción según el cupo del sector.
    """
    cupos_sector = CupoService.cupos_por_sector(sector_id)

    # Mapeo de comensales existentes por tipo de comida, preservando orden de incorporación
    existentes_por_comida: Dict[TipoComidaEnum, List[DetallePedido]] = defaultdict(list)
    for d in sorted(pedido.detalles, key=lambda item: item.id or 0):
        existentes_por_comida[d.tipo_comida].append(d)

    # Limpiamos los detalles actuales
    pedido.detalles.clear()
    db.session.flush()

    for tipo_comida, nuevas_personas_ids in comidas_data.items():
        comida_key = tipo_comida.value if hasattr(tipo_comida, "value") else str(tipo_comida)
        cupo_max_regular = cupos_sector.get(comida_key, cupos_sector.get(tipo_comida, 0))
        detalles_previos = existentes_por_comida.get(tipo_comida, [])
        ids_previos_ordenados = [d.personal_id for d in detalles_previos]

        # Personas que ya estaban y se conservan (mantienen su orden relativo original)
        mantenidas = [p_id for p_id in ids_previos_ordenados if p_id in nuevas_personas_ids]
        # Nuevas personas que se incorporan (se agregan al final)
        nuevas = [p_id for p_id in nuevas_personas_ids if p_id not in mantenidas]

        orden_final = mantenidas + nuevas

        for index, p_id in enumerate(orden_final):
            persona = personas_dict[p_id]
            condicion = (
                CondicionEnum.regular if index < cupo_max_regular else CondicionEnum.excepcion
            )
            detalle = DetallePedido(
                pedido_id=pedido.id,
                personal_id=persona.id,
                sector_id=sector_id,
                fecha=fecha_pedido,
                tipo_comida=tipo_comida,
                tipo_menu_id=persona.tipo_menu_id,
                condicion=condicion,
                estado_autorizacion=EstadoAutorizacionEnum.pendiente,
            )
            pedido.detalles.append(detalle)


def _totales_por_pedido(pedido_ids: list, cond_detalle: list) -> dict:
    """Calcula las cantidades pedidas por pedido, tipo de comida y menú."""
    if not pedido_ids:
        return {}
    stmt = (
        select(
            DetallePedido.pedido_id,
            DetallePedido.tipo_comida,
            TipoMenu.id,
            TipoMenu.nombre,
            func.count(DetallePedido.id),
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
    resultado = defaultdict(list)
    for pedido_id, comida, menu_id, menu_nombre, cantidad in db.session.execute(stmt):
        resultado[pedido_id].append({
            "tipo_comida": comida.value,
            "tipo_menu_id": menu_id,
            "tipo_menu": menu_nombre,
            "cantidad": cantidad,
        })
    return resultado


def _totales_autorizados_pedido(pedido_id: int) -> list:
    """Calcula las cantidades autorizadas efectivas para un pedido ya revisado."""
    stmt = (
        select(
            DetallePedido.tipo_comida,
            TipoMenu.id,
            TipoMenu.nombre,
            func.count(DetallePedido.id),
        )
        .join(TipoMenu, TipoMenu.id == DetallePedido.tipo_menu_id)
        .where(
            DetallePedido.pedido_id == pedido_id,
            DetallePedido.estado_autorizacion == EstadoAutorizacionEnum.autorizada,
        )
        .group_by(DetallePedido.tipo_comida, TipoMenu.id, TipoMenu.nombre)
        .order_by(DetallePedido.tipo_comida, TipoMenu.id)
    )
    totales = []
    for comida, menu_id, menu_nombre, cantidad in db.session.execute(stmt):
        totales.append({
            "tipo_comida": comida.value,
            "tipo_menu_id": menu_id,
            "tipo_menu": menu_nombre,
            "cantidad": cantidad,
        })
    return totales


def _serializar_pedido(pedido: Pedido, totales: list) -> dict:
    """Serializa la información resumida de un pedido para listados."""
    creador_nombre = (
        f"{pedido.creador.nombre} {pedido.creador.apellido}"
        if pedido.creador
        else "Desconocido"
    )
    return {
        "id": pedido.id,
        "sector_id": pedido.sector_id,
        "periodicidad": pedido.periodicidad.value,
        "fecha_desde": pedido.fecha_desde.isoformat(),
        "fecha_hasta": pedido.fecha_hasta.isoformat(),
        "estado": pedido.estado.value,
        "motivo_rechazo": pedido.motivo_rechazo,
        "creado_por": creador_nombre,
        "fecha_creacion": pedido.fecha_creacion.isoformat() if pedido.fecha_creacion else None,
        "totales": totales,
    }


def _serializar_pedido_completo(pedido: Pedido) -> dict:
    """Serializa el detalle exhaustivo del pedido, personas y cantidades autorizadas."""
    totales_pedidos = _totales_por_pedido([pedido.id], []).get(pedido.id, [])
    resumen = _serializar_pedido(pedido, totales_pedidos)

    # Si fue revisado por Alimentación, agregar totales autorizados (solo lectura)
    if pedido.estado != EstadoPedidoEnum.confirmado:
        resumen["totales_autorizados"] = _totales_autorizados_pedido(pedido.id)

    detalles_personas = []
    d: DetallePedido
    for d in sorted(pedido.detalles, key=lambda item: (item.fecha, item.tipo_comida.value)):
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
        })

    resumen["detalles"] = detalles_personas
    return resumen

def _calcular_corte_fecha(fecha: date, horario_str: str) -> datetime:
    """Calcula el datetime límite para una fecha dada (día anterior a las HH:MM)."""
    try:
        partes = horario_str.split(":")
        hora = int(partes[0])
        minuto = int(partes[1])
    except (ValueError, IndexError, AttributeError):
        hora, minuto = 18, 0
    dia_limite = fecha - timedelta(days=1)
    return datetime.combine(dia_limite, time(hora, minuto))


def _fechas_con_corte_superado(fechas: List[date], ahora: Optional[datetime] = None) -> List[date]:
    """Devuelve las fechas pasadas o cuyo horario de corte ya fue superado según el horario del sistema."""
    if ahora is None:
        ahora = datetime.now()
    horario_str = AjusteService.horario_corte()
    fechas_invalidas = []
    for f in fechas:
        corte_dt = _calcular_corte_fecha(f, horario_str)
        if ahora > corte_dt:
            fechas_invalidas.append(f)
    return fechas_invalidas
