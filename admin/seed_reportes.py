"""Seed idempotente de datos históricos y actuales para poblar los reportes."""
import os
import random
import sys
from datetime import date, datetime, time, timedelta, timezone

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from sqlalchemy import func

from src.core.database import db
from src.core.models.Cupo import Cupo
from src.core.models.DetalleEntrega import DetalleEntrega
from src.core.models.DetallePedido import (
    CondicionEnum,
    DetallePedido,
    EstadoAutorizacionEnum,
    TipoComidaEnum,
)
from src.core.models.Entrega import Entrega
from src.core.models.Pedido import EstadoPedidoEnum, Pedido, PeriodicidadEnum
from src.core.models.Personal import Personal
from src.core.models.Sector import Sector
from src.core.models.TipoMenu import TipoMenu
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.Usuario import Usuario
from src.web import create_app

SECTORES_OBJETIVO = [
    ("Quirófano", 4),
    ("Pediatría", 4),
    ("Terapia Intensiva (UTI)", 5),
    ("Cirugía General", 4),
    ("Guardia y Emergencias", 5),
    ("Neonatología", 4),
    ("Laboratorio Central", 3),
]

NOMBRES = [
    "Sofía", "Martín", "Lucía", "Mateo", "Valentina", "Diego", "Camila", "Tomás",
    "Paula", "Nicolás", "Julieta", "Santiago", "Agustina", "Federico", "Florencia", "Joaquín",
]
APELLIDOS = [
    "González", "Rodríguez", "Gómez", "Fernández", "López", "Díaz", "Martínez", "Pérez",
    "Sánchez", "Romero", "Sosa", "Torres", "Álvarez", "Ruiz", "Ramírez", "Flores",
]
HORAS_COMIDA = {
    TipoComidaEnum.desayuno: time(8, 20),
    TipoComidaEnum.almuerzo: time(12, 35),
    TipoComidaEnum.merienda: time(16, 40),
    TipoComidaEnum.cena: time(20, 30),
}
TZ_AR = timezone(timedelta(hours=-3))


def _ensure_cupos(sectores, rng):
    creados = 0
    for sector, cupo_base in sectores:
        for comida in TipoComidaEnum:
            existe = db.session.query(Cupo).filter_by(sector_id=sector.id, tipo_comida=comida).first()
            if not existe:
                delta = 0 if comida in (TipoComidaEnum.almuerzo, TipoComidaEnum.cena) else -1
                db.session.add(Cupo(
                    sector_id=sector.id,
                    tipo_comida=comida,
                    cantidad=max(2, cupo_base + delta),
                ))
                creados += 1
    db.session.flush()
    return {
        (c.sector_id, c.tipo_comida): c.cantidad
        for c in db.session.query(Cupo).all()
    }, creados


def _ensure_personal(sectores, menus, tipos_personal, rng):
    fijo = tipos_personal["Personal Fijo"]
    guardia = tipos_personal.get("Personal de Guardia", fijo)
    residente_tipo = tipos_personal["Residente"]

    menu_pesos = [menus["General"]] * 5 + [menus["Vegetariano"]] * 2 + [menus["Bajo en Sodio"]] * 2 + [menus["Celíaco"]]
    dni_seq = 41000001
    existentes_dni = {d for (d,) in db.session.query(Personal.dni).all()}

    def next_dni():
        nonlocal dni_seq
        while str(dni_seq) in existentes_dni:
            dni_seq += 1
        d = str(dni_seq)
        existentes_dni.add(d)
        return d

    por_sector = {}
    for s_idx, (sector, cupo_base) in enumerate(sectores):
        actuales = db.session.query(Personal).filter_by(sector_id=sector.id, activo=True).all()
        faltan = max(0, (cupo_base + 3) - len(actuales))
        for i in range(faltan):
            tipo_p = guardia if ("Guardia" in sector.nombre or "UTI" in sector.nombre) and i % 2 == 0 else fijo
            p = Personal(
                dni=next_dni(),
                nombre=NOMBRES[(s_idx * 5 + i) % len(NOMBRES)],
                apellido=APELLIDOS[(s_idx * 7 + i * 3) % len(APELLIDOS)],
                tipo_personal_id=tipo_p.id,
                sector_id=sector.id,
                tipo_menu_id=menu_pesos[(s_idx + i) % len(menu_pesos)].id,
                activo=True,
            )
            db.session.add(p)
            actuales.append(p)
        por_sector[sector.id] = actuales

    # Residentes globales (sector_id=None) para almuerzos automáticos
    res_sin_sector = (
        db.session.query(Personal)
        .filter_by(tipo_personal_id=residente_tipo.id, sector_id=None, activo=True)
        .all()
    )
    for i in range(max(0, 8 - len(res_sin_sector))):
        p = Personal(
            dni=next_dni(),
            nombre=NOMBRES[(i + 3) % len(NOMBRES)],
            apellido=APELLIDOS[(i * 2 + 5) % len(APELLIDOS)],
            tipo_personal_id=residente_tipo.id,
            sector_id=None,
            tipo_menu_id=menu_pesos[i % len(menu_pesos)].id,
            activo=True,
        )
        db.session.add(p)
        res_sin_sector.append(p)

    db.session.flush()
    return por_sector, res_sin_sector


def poblar_reportes(dias=45):
    rng = random.Random(20261115)
    hoy = date.today()
    fecha_inicio = hoy - timedelta(days=dias - 1)

    alim = db.session.query(Usuario).filter_by(email="alimentacion@hospital.com").first()
    comedor = db.session.query(Usuario).filter_by(email="comedor@hospital.com").first()
    if not alim or not comedor:
        raise RuntimeError("Faltan usuarios base (alimentacion@hospital.com / comedor@hospital.com).")

    jefes_por_sector = {
        u.sector_id: u
        for u in db.session.query(Usuario).filter(Usuario.sector_id.isnot(None)).all()
    }
    jefe_fallback = db.session.query(Usuario).filter_by(email="jefe.quirofano@hospital.com").first() or alim

    sectores = []
    for nombre, cupo_base in SECTORES_OBJETIVO:
        s = db.session.query(Sector).filter_by(nombre=nombre, activo=True).first()
        if s:
            sectores.append((s, cupo_base))

    sector_residentes = db.session.query(Sector).filter(func.lower(Sector.nombre) == "residentes").first()
    menus = {m.nombre: m for m in db.session.query(TipoMenu).all()}
    tipos_personal = {t.nombre: t for t in db.session.query(TipoPersonal).all()}

    cupos_map, cupos_creados = _ensure_cupos(sectores, rng)
    personal_sector, residentes = _ensure_personal(sectores, menus, tipos_personal, rng)

    # Evitar duplicados contra pedidos o líneas existentes
    pedidos_existentes = {
        (p.sector_id, d)
        for p in db.session.query(Pedido).all()
        for d in [p.fecha_desde + timedelta(days=k) for k in range((p.fecha_hasta - p.fecha_desde).days + 1)]
    }
    ocupados_persona_comida = {
        (d.personal_id, d.sector_id, d.fecha, d.tipo_comida)
        for d in db.session.query(DetallePedido).all()
    }

    pedidos_creados = 0
    detalles_creados = 0
    entregas_creadas = 0
    detalles_entrega_creados = 0

    for offset in range(dias):
        dia = fecha_inicio + timedelta(days=offset)
        es_finde = dia.weekday() >= 5
        es_reciente = (hoy - dia).days <= 1

        # 1. Pedidos por sector clínico
        for s_idx, (sector, _) in enumerate(sectores):
            if (sector.id, dia) in pedidos_existentes:
                continue
            if es_finde and sector.nombre in ("Laboratorio Central", "Pediatría") and rng.random() < 0.5:
                continue

            creador = jefes_por_sector.get(sector.id, jefe_fallback)
            roll = rng.random()
            if es_reciente and roll < 0.14:
                estado_ped = EstadoPedidoEnum.confirmado
            elif not es_reciente and roll < 0.05:
                estado_ped = EstadoPedidoEnum.rechazado
            else:
                estado_ped = EstadoPedidoEnum.autorizado

            periodicidad = (
                PeriodicidadEnum.semanal if offset % 7 < 5 and s_idx % 2 == 0
                else PeriodicidadEnum.mensual if s_idx == 2 and offset < 25
                else PeriodicidadEnum.diaria
            )
            ts_creacion = datetime.combine(dia - timedelta(days=1), time(14 + (s_idx % 4), 10), tzinfo=TZ_AR)
            ts_auth = ts_creacion + timedelta(hours=2) if estado_ped != EstadoPedidoEnum.confirmado else None

            pedido = Pedido(
                sector_id=sector.id,
                usuario_creador_id=creador.id,
                periodicidad=periodicidad,
                fecha_desde=dia,
                fecha_hasta=dia,
                estado=estado_ped,
                motivo_rechazo="Carga duplicada o fuera de programación de guardia" if estado_ped == EstadoPedidoEnum.rechazado else None,
                usuario_autorizador_id=alim.id if estado_ped != EstadoPedidoEnum.confirmado else None,
                fecha_autorizacion=ts_auth,
                fecha_creacion=ts_creacion,
                fecha_modificacion=ts_auth or ts_creacion,
            )
            db.session.add(pedido)
            db.session.flush()
            pedidos_creados += 1

            gente = personal_sector[sector.id]
            for comida in TipoComidaEnum:
                # Algunos sectores sin guardia nocturna no piden cena ciertos días
                if comida == TipoComidaEnum.cena and sector.nombre == "Laboratorio Central" and rng.random() < 0.6:
                    continue

                cupo_max = cupos_map.get((sector.id, comida), 3)
                base_n = max(2, cupo_max - (1 if es_finde else 0))
                extra = rng.choice([0, 0, 1, 2]) if not es_finde else rng.choice([0, 1])
                cantidad = min(len(gente), base_n + extra)

                elegidos = list(gente)
                rng.shuffle(elegidos)
                elegidos = elegidos[:cantidad]

                autorizados_comida = []
                for idx, persona in enumerate(elegidos):
                    clave = (persona.id, sector.id, dia, comida)
                    if clave in ocupados_persona_comida:
                        continue
                    ocupados_persona_comida.add(clave)

                    condicion = CondicionEnum.regular if idx < cupo_max else CondicionEnum.excepcion
                    if estado_ped == EstadoPedidoEnum.confirmado:
                        est_det = EstadoAutorizacionEnum.pendiente
                    elif estado_ped == EstadoPedidoEnum.rechazado:
                        est_det = EstadoAutorizacionEnum.no_autorizada
                    else:
                        prob_ok = 0.96 if condicion == CondicionEnum.regular else 0.72
                        est_det = (
                            EstadoAutorizacionEnum.autorizada
                            if rng.random() < prob_ok
                            else EstadoAutorizacionEnum.no_autorizada
                        )

                    det = DetallePedido(
                        pedido_id=pedido.id,
                        personal_id=persona.id,
                        sector_id=sector.id,
                        fecha=dia,
                        tipo_comida=comida,
                        tipo_menu_id=persona.tipo_menu_id,
                        condicion=condicion,
                        estado_autorizacion=est_det,
                        usuario_autorizador_id=alim.id if estado_ped != EstadoPedidoEnum.confirmado else None,
                        fecha_autorizacion=ts_auth,
                    )
                    db.session.add(det)
                    detalles_creados += 1
                    if estado_ped == EstadoPedidoEnum.autorizado and est_det == EstadoAutorizacionEnum.autorizada:
                        autorizados_comida.append(det)

                db.session.flush()
                ent, det_ent = _crear_entregas_comida(
                    autorizados_comida, comida, dia, hoy, comedor.id, rng
                )
                entregas_creadas += ent
                detalles_entrega_creados += det_ent

        # 2. Almuerzos automáticos de Residentes
        if sector_residentes and (sector_residentes.id, dia) not in pedidos_existentes:
            ts_res = datetime.combine(dia - timedelta(days=1), time(16, 0), tzinfo=TZ_AR)
            ped_res = Pedido(
                sector_id=sector_residentes.id,
                usuario_creador_id=alim.id,
                periodicidad=PeriodicidadEnum.diaria,
                fecha_desde=dia,
                fecha_hasta=dia,
                estado=EstadoPedidoEnum.autorizado,
                usuario_autorizador_id=alim.id,
                fecha_autorizacion=ts_res,
                fecha_creacion=ts_res,
                fecha_modificacion=ts_res,
            )
            db.session.add(ped_res)
            db.session.flush()
            pedidos_creados += 1

            n_res = len(residentes) if not es_finde else max(3, len(residentes) // 2)
            autorizados_res = []
            for res in residentes[:n_res]:
                clave = (res.id, sector_residentes.id, dia, TipoComidaEnum.almuerzo)
                if clave in ocupados_persona_comida:
                    continue
                ocupados_persona_comida.add(clave)
                det = DetallePedido(
                    pedido_id=ped_res.id,
                    personal_id=res.id,
                    sector_id=sector_residentes.id,
                    fecha=dia,
                    tipo_comida=TipoComidaEnum.almuerzo,
                    tipo_menu_id=res.tipo_menu_id,
                    condicion=CondicionEnum.regular,
                    estado_autorizacion=EstadoAutorizacionEnum.autorizada,
                    usuario_autorizador_id=alim.id,
                    fecha_autorizacion=ts_res,
                )
                db.session.add(det)
                detalles_creados += 1
                autorizados_res.append(det)

            db.session.flush()
            ent, det_ent = _crear_entregas_comida(
                autorizados_res, TipoComidaEnum.almuerzo, dia, hoy, comedor.id, rng
            )
            entregas_creadas += ent
            detalles_entrega_creados += det_ent

    db.session.commit()
    return {
        "cupos_creados": cupos_creados,
        "pedidos_creados": pedidos_creados,
        "detalles_pedido_creados": detalles_creados,
        "entregas_creadas": entregas_creadas,
        "detalles_entrega_creados": detalles_entrega_creados,
        "rango": (fecha_inicio.isoformat(), hoy.isoformat()),
    }


def _crear_entregas_comida(autorizados, comida, dia, hoy, comedor_id, rng):
    if not autorizados:
        return 0, 0
    if dia == hoy:
        if comida == TipoComidaEnum.cena:
            return 0, 0
        tasa = 0.85 if comida in (TipoComidaEnum.desayuno, TipoComidaEnum.almuerzo) else 0.5
    else:
        tasa = rng.uniform(0.72, 0.92)

    a_entregar = [d for d in autorizados if rng.random() < tasa]
    if not a_entregar:
        return 0, 0

    hora_base = HORAS_COMIDA[comida]
    ts_entrega = datetime.combine(dia, hora_base, tzinfo=TZ_AR) + timedelta(minutes=rng.randint(0, 25))
    usa_tercero = rng.random() < 0.1
    if usa_tercero:
        entrega = Entrega(
            usuario_entrega_id=comedor_id,
            personal_retiro_id=None,
            retiro_tercero_dni="95123456",
            retiro_tercero_nombre="Camila",
            retiro_tercero_apellido="Vega",
            fecha_entrega=ts_entrega,
        )
    else:
        entrega = Entrega(
            usuario_entrega_id=comedor_id,
            personal_retiro_id=a_entregar[0].personal_id,
            fecha_entrega=ts_entrega,
        )
    db.session.add(entrega)
    db.session.flush()

    for det in a_entregar:
        db.session.add(DetalleEntrega(entrega_id=entrega.id, detalle_pedido_id=det.id))
    return 1, len(a_entregar)


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        resumen = poblar_reportes()
        print("Resultado seed reportes:", resumen)
