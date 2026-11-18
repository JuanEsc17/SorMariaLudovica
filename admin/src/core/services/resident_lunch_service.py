"""Servicio de dominio para la generación automática de almuerzos de residentes."""
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from flask import current_app
from sqlalchemy import func, select

from src.core.database import db
from src.core.models.DetallePedido import (
    CondicionEnum,
    DetallePedido,
    EstadoAutorizacionEnum,
    TipoComidaEnum,
)
from src.core.models.Pedido import EstadoPedidoEnum, Pedido, PeriodicidadEnum
from src.core.models.Personal import Personal
from src.core.models.RegistroOperacion import RegistroOperacion
from src.core.models.Sector import Sector
from src.core.models.TipoMenu import TipoMenu
from src.core.models.TipoPersonal import TipoPersonal
from src.core.services.ajuste_service import AjusteService


def generar_almuerzos_residentes(
    usuario_id: int, datos: dict
) -> Tuple[Optional[dict], Optional[str], int, Optional[Any]]:
    """Genera automáticamente las solicitudes de almuerzo ya autorizadas para todos los residentes activos.

    Reglas:
      - Rango de fechas no puede contener fechas pasadas o cuyo horario de corte haya expirado (400).
      - Requiere que exista el sector 'Residentes' (400).
      - No consume cupos de ningún sector.
      - Omite a residentes explícitamente excluidos en el payload o que ya tengan almuerzo asignado en esa fecha.
      - Si ya existe un pedido para la fecha en el sector Residentes, reutiliza dicho pedido agregando los faltantes.
      - Registra auditoría de la operación con fecha, hora y usuario.
    """
    f_desde: date = datos["fecha_desde"]
    f_hasta: date = datos["fecha_hasta"]
    excluidos_ids: set[int] = set(datos.get("excluidos", []))

    # 1. Validar fechas pasadas y horario de corte
    dias_total = (f_hasta - f_desde).days + 1
    fechas_a_cargar = [f_desde + timedelta(days=offset) for offset in range(dias_total)]
    fechas_con_corte = AjusteService.fechas_con_corte_superado(fechas_a_cargar)
    if fechas_con_corte:
        fechas_str = [f.isoformat() for f in fechas_con_corte]
        mensaje = (
            f"No se pueden generar almuerzos para fechas pasadas o cuyo horario de corte ya pasó: "
            f"{', '.join(fechas_str)}."
        )
        current_app.logger.warning(
            "Usuario %s intentó generar almuerzos con corte superado: %s",
            usuario_id, fechas_str,
        )
        return None, mensaje, 400, fechas_str

    # 2. Validar que exista el sector 'Residentes' activo
    sector_residentes = (
        db.session.execute(
            select(Sector).where(func.lower(Sector.nombre) == "residentes")
        )
        .scalars()
        .first()
    )
    if not sector_residentes or not sector_residentes.activo:
        current_app.logger.warning(
            "Intento de generar almuerzos de residentes pero el sector Residentes no existe o está inactivo."
        )
        return None, "No existe el sector Residentes configurado en el sistema.", 400, None

    # 3. Obtener residentes activos ordenados
    stmt_residentes = (
        select(Personal)
        .join(TipoPersonal, Personal.tipo_personal_id == TipoPersonal.id)
        .where(
            Personal.activo.is_(True),
            func.lower(TipoPersonal.nombre) == "residente",
        )
        .order_by(Personal.apellido.asc(), Personal.nombre.asc())
    )
    residentes = db.session.execute(stmt_residentes).scalars().all()

    # Menú por defecto si el residente no tuviese uno asignado
    menu_default_id = db.session.scalar(select(TipoMenu.id).limit(1)) or 1

    generados_count = 0
    omitidos: List[Dict[str, Any]] = []
    pedidos_afectados: List[int] = []

    try:
        # 4. Optimización de consultas en lote (Batch query):
        # A) Pre-obtener pedidos existentes de Residentes en el rango (1 sola consulta SQL)
        pedidos_existentes: Dict[date, Pedido] = {
            p.fecha_desde: p
            for p in db.session.execute(
                select(Pedido).where(
                    Pedido.sector_id == sector_residentes.id,
                    Pedido.fecha_desde.in_(fechas_a_cargar),
                    Pedido.fecha_hasta.in_(fechas_a_cargar),
                    Pedido.estado != EstadoPedidoEnum.rechazado,
                )
            ).scalars().all()
        }

        # B) Pre-obtener almuerzos ya asignados en el rango para cualquier sector (1 sola consulta SQL)
        stmt_ocupados = (
            select(
                DetallePedido.fecha,
                DetallePedido.personal_id,
                DetallePedido.pedido_id,
                Sector.nombre.label("sector_nombre"),
            )
            .join(Pedido, DetallePedido.pedido_id == Pedido.id)
            .outerjoin(Sector, DetallePedido.sector_id == Sector.id)
            .where(
                DetallePedido.fecha.in_(fechas_a_cargar),
                DetallePedido.tipo_comida == TipoComidaEnum.almuerzo,
                Pedido.estado != EstadoPedidoEnum.rechazado,
                DetallePedido.estado_autorizacion != EstadoAutorizacionEnum.no_autorizada,
            )
        )
        almuerzos_ocupados: Dict[Tuple[date, int], Tuple[int, str]] = {
            (row.fecha, row.personal_id): (row.pedido_id, row.sector_nombre or "Desconocido")
            for row in db.session.execute(stmt_ocupados).all()
        }

        ahora = datetime.now()
        # 5. Procesamiento eficiente día por día
        for fecha_actual in fechas_a_cargar:
            # Reutilizar pedido existente o crear uno nuevo
            pedido = pedidos_existentes.get(fecha_actual)
            if not pedido:
                pedido = Pedido(
                    sector_id=sector_residentes.id,
                    usuario_creador_id=usuario_id,
                    periodicidad=PeriodicidadEnum.diaria,
                    fecha_desde=fecha_actual,
                    fecha_hasta=fecha_actual,
                    estado=EstadoPedidoEnum.autorizado,
                    usuario_autorizador_id=usuario_id,
                    fecha_autorizacion=ahora,
                )
                db.session.add(pedido)
                db.session.flush()
                pedidos_existentes[fecha_actual] = pedido

            if pedido.id not in pedidos_afectados:
                pedidos_afectados.append(pedido.id)

            # Evaluar cada residente activo
            for res in residentes:
                nombre_completo = f"{res.apellido}, {res.nombre}".strip(", ")

                # Caso 1: Excluido explícitamente en la solicitud
                if res.id in excluidos_ids:
                    omitidos.append({
                        "personal_id": res.id,
                        "nombre": nombre_completo,
                        "fecha": fecha_actual.isoformat(),
                        "motivo": "Excluido en la solicitud",
                    })
                    continue

                # Caso 2: Ya tiene almuerzo asignado en esta fecha
                clave_ocupado = (fecha_actual, res.id)
                if clave_ocupado in almuerzos_ocupados:
                    ped_id, sec_nom = almuerzos_ocupados[clave_ocupado]
                    if sec_nom.strip().lower() == "residentes":
                        motivo = f"Ya registrado en el pedido de Residentes (pedido #{ped_id})"
                    else:
                        motivo = f"Ya tiene almuerzo asignado en el sector '{sec_nom}' (pedido #{ped_id})"
                    omitidos.append({
                        "personal_id": res.id,
                        "nombre": nombre_completo,
                        "fecha": fecha_actual.isoformat(),
                        "motivo": motivo,
                    })
                    continue

                # Caso 3: Generar almuerzo autorizado sin consumo de cupos
                tipo_menu = res.tipo_menu_id or menu_default_id
                detalle_nuevo = DetallePedido(
                    pedido_id=pedido.id,
                    personal_id=res.id,
                    sector_id=sector_residentes.id,
                    fecha=fecha_actual,
                    tipo_comida=TipoComidaEnum.almuerzo,
                    tipo_menu_id=tipo_menu,
                    condicion=CondicionEnum.regular,
                    estado_autorizacion=EstadoAutorizacionEnum.autorizada,
                    usuario_autorizador_id=usuario_id,
                    fecha_autorizacion=ahora,
                )
                db.session.add(detalle_nuevo)
                almuerzos_ocupados[clave_ocupado] = (pedido.id, sector_residentes.nombre)
                generados_count += 1

        # 6. Commit de los pedidos y detalles de almuerzo generados
        db.session.commit()

        # 7. Auditoría de la operación (aislada para que discrepancias de esquema no anulen los almuerzos)
        try:
            registro_auditoria = RegistroOperacion(
                usuario_id=usuario_id,
                tipo_operacion="GENERACION_ALMUERZOS_RESIDENTES",
                tabla_afectada="pedidos",
                id_registro=pedidos_afectados[0] if pedidos_afectados else None,
                fecha_hora=datetime.now(),
                descripcion=(
                    f"Generación de almuerzos de residentes ({f_desde.isoformat()} a {f_hasta.isoformat()}). "
                    f"Generados: {generados_count}, Omitidos: {len(omitidos)}."
                ),
            )
            db.session.add(registro_auditoria)
            db.session.commit()
        except Exception as audit_err:
            db.session.rollback()
            current_app.logger.warning(
                "No se pudo registrar la auditoría en registro_operaciones: %s", audit_err
            )

    except Exception as exc:
        db.session.rollback()
        current_app.logger.exception(
            "Error al generar almuerzos de residentes para el usuario %s", usuario_id
        )
        return None, f"Error en la base de datos o servidor: {str(exc)}", 500, str(exc)

    current_app.logger.info(
        "Usuario %s generó %s almuerzos de residentes (%s omitidos) entre %s y %s",
        usuario_id, generados_count, len(omitidos), f_desde, f_hasta,
    )

    return {
        "generados": generados_count,
        "omitidos": omitidos,
    }, None, 201, None
