"""Lógica de negocio y reglas del dominio para pedidos de comidas (requests)."""
from collections import defaultdict
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import joinedload

from src.core.database import db
from src.core.models.Cupo import Cupo
from src.core.models.DetallePedido import (
    CondicionEnum,
    DetallePedido,
    EstadoAutorizacionEnum,
    TipoComidaEnum,
)
from src.core.models.Pedido import EstadoPedidoEnum, Pedido, PeriodicidadEnum
from src.core.models.Personal import Personal
from src.core.models.TipoMenu import TipoMenu


def listar_pedidos(sector_id: int, filtros: dict) -> dict:
    """Lista los pedidos de un sector con filtros y paginación del servidor.
        sector_id: ID del sector del Jefe de Servicio autenticado.
        filtros: Diccionario con filtros limpios provenientes de request_validator.
    """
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

    # 1. Total de registros para paginación (SQLAlchemy 2.0)
    count_stmt = select(func.count(Pedido.id)).where(*base_conds)
    total = db.session.scalar(count_stmt) or 0

    # 2. Paginación de registros
    page = filtros.get("page", 1)
    per_page = filtros.get("per_page", 25)

    stmt = (
        select(Pedido)
        .options(joinedload(Pedido.creador))
        .where(*base_conds)
        .order_by(Pedido.fecha_creacion.desc(), Pedido.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    items = db.session.execute(stmt).scalars().all()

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
    """Obtiene el detalle completo de un pedido perteneciente al sector del Jefe.
        pedido_id: ID del pedido a consultar.
        sector_id: ID del sector del Jefe de Servicio autenticado.
    """
    stmt = (
        select(Pedido)
        .options(
            joinedload(Pedido.creador),
            joinedload(Pedido.detalles).joinedload(DetallePedido.personal),
            joinedload(Pedido.detalles).joinedload(DetallePedido.tipo_menu),
        )
        .where(Pedido.id == pedido_id)
    )
    pedido = db.session.execute(stmt).scalars().first()

    if not pedido:
        return None, "El pedido solicitado no existe.", 404

    # Regla: Jefe de Servicio solo puede ver pedidos de su propio sector
    if pedido.sector_id != sector_id:
        return None, "No tiene permisos para consultar pedidos de otro sector.", 403

    return _serializar_pedido_completo(pedido), None, 200


def crear_pedido(
    sector_id: int, usuario_id: int, datos: dict
) -> Tuple[Optional[dict], Optional[str], int]:
    """Crea un nuevo pedido de comida para un sector calculando cupos automáticamente."""
    f_desde = datos["fecha_desde"]
    f_hasta = datos["fecha_hasta"]
    comidas_data: Dict[TipoComidaEnum, List[int]] = datos["comidas"]

    # 1. Regla de conflicto: No debe existir otro pedido para el mismo sector en las mismas fechas
    conflicto_stmt = select(Pedido.id).where(
        Pedido.sector_id == sector_id,
        Pedido.fecha_desde <= f_hasta,
        Pedido.fecha_hasta >= f_desde,
    )
    if db.session.execute(conflicto_stmt).first():
        return (
            None,
            "Ya existe un pedido registrado para este sector que coincide con las fechas indicadas.",
            409,
        )

    # 2. Validar las personas a incluir en el pedido
    todas_personas_ids = set()
    for p_ids in comidas_data.values():
        todas_personas_ids.update(p_ids)

    personas_stmt = (
        select(Personal)
        .options(joinedload(Personal.tipo_personal))
        .where(Personal.id.in_(todas_personas_ids))
    )
    personas_dict = {p.id: p for p in db.session.execute(personas_stmt).scalars().all()}

    # Verificar que existan y cumplan las reglas de asignación y estado
    for p_id in todas_personas_ids:
        persona = personas_dict.get(p_id)
        if not persona:
            return None, f"La persona con ID {p_id} no existe en el sistema.", 400
        if not persona.activo:
            return None, f"La persona {persona.nombre} {persona.apellido} está inactiva y no puede recibir comidas.", 400

        # Regla: Personal Fijo debe coincidir con el sector del Jefe de Servicio
        es_residente = persona.tipo_personal and persona.tipo_personal.nombre.strip().lower() == "residente"
        if not es_residente and persona.sector_id != sector_id:
            return (
                None,
                f"La persona {persona.nombre} {persona.apellido} no pertenece a su sector.",
                400,
            )

    # 3. Crear cabecera del Pedido
    nuevo_pedido = Pedido(
        sector_id=sector_id,
        usuario_creador_id=usuario_id,
        periodicidad=datos["periodicidad"],
        fecha_desde=f_desde,
        fecha_hasta=f_hasta,
        estado=EstadoPedidoEnum.confirmado,
    )
    db.session.add(nuevo_pedido)
    db.session.flush()

    # 4. Generar detalles de comida día por día aplicando cupos vigentes
    try:
        _generar_detalles_pedido(nuevo_pedido, comidas_data, personas_dict, sector_id, f_desde, f_hasta)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return None, f"Error al registrar las líneas del pedido: {str(e)}", 400

    return _serializar_pedido_completo(nuevo_pedido), None, 201


def modificar_pedido(
    pedido_id: int, sector_id: int, datos: dict
) -> Tuple[Optional[dict], Optional[str], int]:
    """Modifica un pedido en estado confirmado recalculando cupos Regular/Excepción)"""
    pedido = db.session.get(Pedido, pedido_id)
    if not pedido:
        return None, "El pedido no existe.", 404

    if pedido.sector_id != sector_id:
        return None, "No tiene permisos para modificar un pedido de otro sector.", 403

    # Regla: Solo puede modificarse un pedido en estado 'confirmado'
    if pedido.estado != EstadoPedidoEnum.confirmado:
        return (
            None,
            f"El pedido no puede modificarse porque ya se encuentra en estado '{pedido.estado.value}'.",
            409,
        )

    f_desde = datos["fecha_desde"]
    f_hasta = datos["fecha_hasta"]
    comidas_data = datos["comidas"]

    # Validar que si cambiaron las fechas no colisione con otro pedido del sector
    conflicto_stmt = select(Pedido.id).where(
        Pedido.sector_id == sector_id,
        Pedido.id != pedido_id,
        Pedido.fecha_desde <= f_hasta,
        Pedido.fecha_hasta >= f_desde,
    )
    if db.session.execute(conflicto_stmt).first():
        return (
            None,
            "El nuevo rango de fechas entra en conflicto con otro pedido existente del sector.",
            409,
        )

    # Validar personas para recalcular cupos y condiciones (Regular/Excepció)
    todas_personas_ids = set()
    for p_ids in comidas_data.values():
        todas_personas_ids.update(p_ids)

    personas_stmt = (
        select(Personal)
        .options(joinedload(Personal.tipo_personal))
        .where(Personal.id.in_(todas_personas_ids))
    )
    personas_dict = {p.id: p for p in db.session.execute(personas_stmt).scalars().all()}

    for p_id in todas_personas_ids:
        persona = personas_dict.get(p_id)
        if not persona:
            return None, f"La persona con ID {p_id} no existe.", 400
        if not persona.activo:
            return None, f"La persona {persona.nombre} {persona.apellido} se encuentra inactiva.", 400
        es_residente = persona.tipo_personal and persona.tipo_personal.nombre.strip().lower() == "residente"
        if not es_residente and persona.sector_id != sector_id:
            return None, f"La persona {persona.nombre} {persona.apellido} no pertenece a su sector.", 400

    # Actualizar cabecera
    pedido.periodicidad = datos["periodicidad"]
    pedido.fecha_desde = f_desde
    pedido.fecha_hasta = f_hasta

    # Limpiar detalles anteriores y regenerar con recálculo de cupos
    pedido.detalles.clear()
    db.session.flush()

    try:
        _generar_detalles_pedido(pedido, comidas_data, personas_dict, sector_id, f_desde, f_hasta)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return None, f"Error al actualizar el pedido: {str(e)}", 400

    return _serializar_pedido_completo(pedido), None, 200


def eliminar_pedido(pedido_id: int, sector_id: int) -> Tuple[bool, Optional[str], int]:
    """Elimina un pedido únicamente si se encuentra en estado confirmado."""
    pedido = db.session.get(Pedido, pedido_id)
    if not pedido:
        return False, "El pedido no existe.", 404
    if pedido.sector_id != sector_id:
        return False, "No tiene permisos para eliminar pedidos de otro sector.", 403

    # Regla: Solo puede eliminarse en estado 'confirmado'
    if pedido.estado != EstadoPedidoEnum.confirmado:
        return (
            False,
            f"No se puede eliminar un pedido que ya fue {pedido.estado.value} por el Servicio de Alimentación.",
            409,
        )

    try:
        db.session.delete(pedido)
        db.session.commit()
        return True, None, 200
    except Exception as e:
        db.session.rollback()
        return False, f"Error al eliminar el pedido: {str(e)}", 400


#Funcionea auxiliares internas para la lógica de negocio de pedidos
def _obtener_cupos_sector(sector_id: int) -> Dict[TipoComidaEnum, int]:
    """Obtiene el límite de comensales regulares para cada comida en el sector."""
    cupos = db.session.query(Cupo).filter(Cupo.sector_id == sector_id).all()
    return {c.tipo_comida: c.cantidad for c in cupos}


def _generar_detalles_pedido(
    pedido: Pedido,
    comidas_data: Dict[TipoComidaEnum, List[int]],
    personas_dict: Dict[int, Personal],
    sector_id: int,
    f_desde: date,
    f_hasta: date,
) -> None:
    """Genera las líneas nominadas de DetallePedido calculando cupo regular/excepción."""
    cupos_sector = _obtener_cupos_sector(sector_id)
    dias_total = (f_hasta - f_desde).days + 1

    for offset in range(dias_total):
        fecha_actual = f_desde + timedelta(days=offset)

        for tipo_comida, personas_ids in comidas_data.items():
            cupo_max_regular = cupos_sector.get(tipo_comida, 0)

            for index, p_id in enumerate(personas_ids):
                persona = personas_dict[p_id]
                # Los primeros dentro del cupo son Regulares; los excedentes son Excepción
                condicion = (
                    CondicionEnum.regular if index < cupo_max_regular else CondicionEnum.excepcion
                )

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

    # Detalle nominado de cada comensal tipando explícitamente la variable 'd'
    detalles_personas = []
    d: DetallePedido
    for d in sorted(pedido.detalles, key=lambda item: (item.fecha, item.tipo_comida.value)):
        persona_rel = d.personal
        tipo_pers = persona_rel.tipo_personal.nombre if (persona_rel and persona_rel.tipo_personal) else None
        menu_rel = d.tipo_menu.nombre if d.tipo_menu else None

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
            "tipo_menu": menu_rel,
            "condicion": d.condicion.value,
            "estado_autorizacion": d.estado_autorizacion.value,
        })

    resumen["detalles"] = detalles_personas
    return resumen