"""
Script de Seed para la Defensa Oral: Módulo de Carga e Historial de Pedidos.
Sector asignado: 'Admisión de Camas' (rol Jefe de Servicio).

Idempotente y seguro: se puede ejecutar múltiples veces sin duplicar registros.
Prepara:
1. Rol 'Jefe de Servicio' y Sector 'Admisión de Camas' (activo).
2. Sector alternativo 'Guardia y Emergencias' (para prueba de colisión 409).
3. Usuarios de prueba (jefe.admision@hospital.com y jefe.quirofano@hospital.com) con contraseña 'jefe123'.
4. Cupos para Admisión de Camas (D:4, A:5, M:4, C:3).
5. Catálogos (Tipos de Personal y Tipos de Menú).
6. Personal Fijo activo en 'Admisión de Camas' con distintos tipos de menú.
7. Residentes disponibles en el padrón (Sofía Martínez y Martín Díaz).
8. Limpieza de nombres ficticios (A1, B2) reemplazándolos por nombres profesionales.
9. Pedidos de demostración en el Historial para 'Admisión de Camas':
   - Autorizado: Lo solicitado vs lo autorizado (solo lectura).
   - Rechazado: Con motivo de rechazo visible.
   - Confirmado vencido: Para mostrar bloqueo por horario de corte.
   - Confirmado vigente: Para mostrar edición, eliminación y colisión de fechas.
   - Conflicto de comensal en otro sector (Guardia) con el residente Martín Díaz.
"""
import os
import sys
from datetime import date, datetime, time, timedelta, timezone

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from werkzeug.security import generate_password_hash
from sqlalchemy import select, func

from src.web import create_app
from src.core.database import db
from src.core.models.Rol import Rol
from src.core.models.Sector import Sector
from src.core.models.Usuario import Usuario
from src.core.models.Cupo import Cupo
from src.core.models.Personal import Personal
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.TipoMenu import TipoMenu
from src.core.models.Pedido import Pedido, EstadoPedidoEnum, PeriodicidadEnum
from src.core.models.DetallePedido import DetallePedido, TipoComidaEnum, CondicionEnum, EstadoAutorizacionEnum
from src.core.models.ConfiguracionSistema import ConfiguracionSistema

app = create_app()

def run_seed_defensa():
    with app.app_context():
        print("================================================================")
        print("  INICIANDO PREPARACIÓN DE DATOS: SECTOR 'ADMISIÓN DE CAMAS'   ")
        print("================================================================")

        try:
            # 1. Rol 'Jefe de Servicio'
            rol_jefe = db.session.scalar(select(Rol).filter_by(nombre='Jefe de Servicio'))
            if not rol_jefe:
                rol_jefe = Rol(nombre='Jefe de Servicio')
                db.session.add(rol_jefe)
                db.session.flush()
                print("[+] Rol 'Jefe de Servicio' creado.")
            else:
                print("[✓] Rol 'Jefe de Servicio' verificado.")

            # 2. Sector principal: 'Admisión de Camas'
            sector_admision = db.session.scalar(
                select(Sector).filter(Sector.nombre.ilike("%Admisi%Cama%"))
            )
            if not sector_admision:
                sector_admision = Sector(
                    nombre="Admisión de Camas",
                    descripcion="Gestión y asignación de camas de internación",
                    activo=True
                )
                db.session.add(sector_admision)
                db.session.flush()
                print("[+] Sector 'Admisión de Camas' creado.")
            else:
                sector_admision.activo = True
                print(f"[✓] Sector '{sector_admision.nombre}' verificado (ID: {sector_admision.id}).")

            sector_guardia = db.session.scalar(
                select(Sector).filter(Sector.nombre.ilike("%Guardia%"))
            )
            if not sector_guardia:
                sector_guardia = Sector(nombre='Guardia y Emergencias', descripcion='Sector de urgencias', activo=True)
                db.session.add(sector_guardia)
                db.session.flush()
                print("[+] Sector 'Guardia y Emergencias' creado.")
            else:
                sector_guardia.activo = True

            # 3. Usuarios Jefe de Servicio (aseguramos tanto jefe.admision como jefe.quirofano)
            pass_plana = "jefe123"
            hashed_pass = generate_password_hash(pass_plana)

            def ensure_jefe_user(email, nombre, apellido, dni):
                u = db.session.scalar(select(Usuario).filter_by(email=email))
                if not u:
                    u = Usuario(
                        nombre=nombre,
                        apellido=apellido,
                        dni=dni,
                        email=email,
                        password=hashed_pass,
                        rol_id=rol_jefe.id,
                        sector_id=sector_admision.id,
                        activo=True
                    )
                    db.session.add(u)
                    db.session.flush()
                    print(f"[+] Usuario '{email}' creado para '{sector_admision.nombre}'.")
                else:
                    u.password = hashed_pass
                    u.rol_id = rol_jefe.id
                    u.sector_id = sector_admision.id
                    u.activo = True
                    print(f"[✓] Usuario '{email}' actualizado para '{sector_admision.nombre}'.")
                return u

            user_admision = ensure_jefe_user("jefe.admision@hospital.com", "Gonzalo", "Martínez", "38111222")
            user_quirofano = ensure_jefe_user("jefe.quirofano@hospital.com", "Carlos", "Rossi", "35123456")
            
            # Cualquier otro usuario asignado a este sector con rol Jefe de Servicio se actualiza la clave
            otros_jefes = db.session.query(Usuario).filter_by(sector_id=sector_admision.id, rol_id=rol_jefe.id).all()
            for uj in otros_jefes:
                uj.password = hashed_pass
                uj.activo = True

            jefe_actor = user_admision or user_quirofano

            # 4. Configuración del sistema (horario de corte a las 18:00)
            config = db.session.scalar(select(ConfiguracionSistema).limit(1))
            if not config:
                config = ConfiguracionSistema(
                    registros_por_pagina=10,
                    horario_corte="18:00",
                    desayuno_inicio="07:00",
                    desayuno_fin="09:00",
                    almuerzo_inicio="12:00",
                    almuerzo_fin="14:30",
                    merienda_inicio="16:00",
                    merienda_fin="18:00",
                    cena_inicio="20:00",
                    cena_fin="22:30",
                )
                db.session.add(config)
                db.session.flush()
                print("[+] Configuración del sistema creada (horario de corte 18:00).")
            else:
                config.horario_corte = "18:00"
                print("[✓] Horario de corte del sistema fijado en 18:00 hs.")

            # 5. Cupos para Admisión de Camas
            cupos_config = [
                (TipoComidaEnum.desayuno, 4),
                (TipoComidaEnum.almuerzo, 5),
                (TipoComidaEnum.merienda, 4),
                (TipoComidaEnum.cena, 3),
            ]
            for comida, cant in cupos_config:
                cupo_item = db.session.scalar(select(Cupo).filter_by(sector_id=sector_admision.id, tipo_comida=comida))
                if not cupo_item:
                    db.session.add(Cupo(sector_id=sector_admision.id, tipo_comida=comida, cantidad=cant))
                else:
                    cupo_item.cantidad = cant
            db.session.flush()
            print(f"[✓] Cupos de {sector_admision.nombre} fijados: D:4, A:5, M:4, C:3.")

            # 6. Catálogos (Tipos de Personal y Menú)
            def ensure_catalog(model, nombre):
                inst = db.session.scalar(select(model).filter_by(nombre=nombre))
                if not inst:
                    inst = model(nombre=nombre)
                    db.session.add(inst)
                    db.session.flush()
                return inst

            tipo_fijo = ensure_catalog(TipoPersonal, "Personal Fijo")
            tipo_residente = ensure_catalog(TipoPersonal, "Residente")

            menu_general = ensure_catalog(TipoMenu, "General")
            menu_vegetariano = ensure_catalog(TipoMenu, "Vegetariano")
            menu_celiaco = ensure_catalog(TipoMenu, "Celíaco")
            menu_sodio = ensure_catalog(TipoMenu, "Bajo en Sodio")

            # 7. Personal Fijo para Admisión de Camas
            personal_data = [
                {"dni": "35123456", "nombre": "Gonzalo", "apellido": "Pérez", "tipo_id": tipo_fijo.id, "menu_id": menu_general.id, "sector_id": sector_admision.id},
                {"dni": "38987654", "nombre": "Mariana", "apellido": "Gómez", "tipo_id": tipo_fijo.id, "menu_id": menu_celiaco.id, "sector_id": sector_admision.id},
                {"dni": "40111222", "nombre": "Lucas", "apellido": "Fernández", "tipo_id": tipo_fijo.id, "menu_id": menu_vegetariano.id, "sector_id": sector_admision.id},
                {"dni": "36444555", "nombre": "Andrea", "apellido": "Morales", "tipo_id": tipo_fijo.id, "menu_id": menu_general.id, "sector_id": sector_admision.id},
                {"dni": "37888999", "nombre": "Juan", "apellido": "Domínguez", "tipo_id": tipo_fijo.id, "menu_id": menu_sodio.id, "sector_id": sector_admision.id},
                # Residentes rotativos (sin sector en ficha, se buscan e incorporan dinámicamente)
                {"dni": "41555666", "nombre": "Sofía", "apellido": "Martínez", "tipo_id": tipo_residente.id, "menu_id": menu_general.id, "sector_id": None},
                {"dni": "43888999", "nombre": "Martín", "apellido": "Díaz", "tipo_id": tipo_residente.id, "menu_id": menu_celiaco.id, "sector_id": None},
            ]

            personas_map = {}
            for p_dict in personal_data:
                p_obj = db.session.scalar(select(Personal).filter_by(dni=p_dict["dni"]))
                if not p_obj:
                    p_obj = Personal(
                        dni=p_dict["dni"],
                        nombre=p_dict["nombre"],
                        apellido=p_dict["apellido"],
                        tipo_personal_id=p_dict["tipo_id"],
                        tipo_menu_id=p_dict["menu_id"],
                        sector_id=p_dict["sector_id"],
                        activo=True
                    )
                    db.session.add(p_obj)
                    db.session.flush()
                else:
                    p_obj.nombre = p_dict["nombre"]
                    p_obj.apellido = p_dict["apellido"]
                    p_obj.sector_id = p_dict["sector_id"]
                    p_obj.activo = True
                    p_obj.tipo_menu_id = p_dict["menu_id"]
                personas_map[p_dict["dni"]] = p_obj

            # Limpiar comensales con nombres ficticios o con números (ej. 'A1', 'B2')
            nombres_reemplazo = [
                ("Alejandro", "Morales"),
                ("Beatriz", "Navarro"),
                ("Carlos", "Benítez"),
                ("Daniela", "Gutiérrez"),
                ("Emiliano", "Castro"),
                ("Florencia", "Ríos"),
            ]
            idx_reemplazo = 0
            for p in db.session.query(Personal).all():
                nom = p.nombre or ""
                ape = p.apellido or ""
                if any(char.isdigit() for char in (nom + ape)) or len(nom.strip()) <= 2 or len(ape.strip()) <= 2:
                    rep_nom, rep_ape = nombres_reemplazo[idx_reemplazo % len(nombres_reemplazo)]
                    p.nombre = rep_nom
                    p.apellido = rep_ape
                    idx_reemplazo += 1
                    print(f"[✓] Comensal DNI {p.dni} renombrado a {rep_nom} {rep_ape}.")
            db.session.flush()
            print(f"[✓] Personal Fijo de '{sector_admision.nombre}' y Residentes preparados.")

            # 8. Pedidos de Demostración en el Historial para Admisión de Camas
            hoy = date.today()
            f_autorizado = hoy - timedelta(days=3)
            f_rechazado = hoy - timedelta(days=2)
            f_vencido = hoy - timedelta(days=1)
            # Fecha futura asegurada (pasado mañana para estar siempre después del horario de corte)
            f_vigente = hoy + timedelta(days=2)

            def get_or_create_pedido(sector_id, fecha, estado, periodicidad=PeriodicidadEnum.diaria, motivo=None):
                ped = db.session.scalar(
                    select(Pedido).filter_by(sector_id=sector_id, fecha_desde=fecha)
                )
                if not ped:
                    ped = Pedido(
                        sector_id=sector_id,
                        usuario_creador_id=jefe_actor.id,
                        periodicidad=periodicidad,
                        fecha_desde=fecha,
                        fecha_hasta=fecha,
                        estado=estado,
                        motivo_rechazo=motivo,
                        fecha_creacion=datetime.now(timezone.utc) - timedelta(days=4)
                    )
                    db.session.add(ped)
                    db.session.flush()
                else:
                    ped.estado = estado
                    if motivo:
                        ped.motivo_rechazo = motivo
                    db.session.flush()
                return ped

            def ensure_detalle(pedido_id, personal_id, sector_id, fecha, tipo_comida, tipo_menu_id, condicion, estado_autorizacion):
                det = db.session.scalar(
                    select(DetallePedido).filter_by(
                        personal_id=personal_id,
                        sector_id=sector_id,
                        fecha=fecha,
                        tipo_comida=tipo_comida
                    )
                )
                if not det:
                    det = DetallePedido(
                        pedido_id=pedido_id,
                        personal_id=personal_id,
                        sector_id=sector_id,
                        fecha=fecha,
                        tipo_comida=tipo_comida,
                        tipo_menu_id=tipo_menu_id,
                        condicion=condicion,
                        estado_autorizacion=estado_autorizacion
                    )
                    db.session.add(det)
                else:
                    det.pedido_id = pedido_id
                    det.condicion = condicion
                    det.estado_autorizacion = estado_autorizacion
                return det

            # Pedido 1: AUTORIZADO (histórico en Admisión de Camas)
            ped_autorizado = get_or_create_pedido(
                sector_admision.id, f_autorizado, EstadoPedidoEnum.autorizado
            )
            # Limpiar detalles viejos con nombres ficticios en este pedido
            ids_admision_validos = [p.id for p in personas_map.values()]
            db.session.query(DetallePedido).filter(
                DetallePedido.pedido_id == ped_autorizado.id,
                ~DetallePedido.personal_id.in_(ids_admision_validos)
            ).delete(synchronize_session=False)

            detalles_a = [
                (personas_map["35123456"], TipoComidaEnum.almuerzo, CondicionEnum.regular, EstadoAutorizacionEnum.autorizada),
                (personas_map["38987654"], TipoComidaEnum.almuerzo, CondicionEnum.regular, EstadoAutorizacionEnum.autorizada),
                (personas_map["40111222"], TipoComidaEnum.almuerzo, CondicionEnum.regular, EstadoAutorizacionEnum.autorizada),
                (personas_map["36444555"], TipoComidaEnum.almuerzo, CondicionEnum.regular, EstadoAutorizacionEnum.no_autorizada), # para mostrar no autorizada
                (personas_map["35123456"], TipoComidaEnum.cena, CondicionEnum.regular, EstadoAutorizacionEnum.autorizada),
            ]
            for pers, comida, cond, est_auth in detalles_a:
                ensure_detalle(
                    ped_autorizado.id, pers.id, sector_admision.id, f_autorizado,
                    comida, pers.tipo_menu_id, cond, est_auth
                )
            db.session.flush()
            print(f"[+] Pedido #{ped_autorizado.id} AUTORIZADO verificado para {f_autorizado}.")

            # Pedido 2: RECHAZADO (histórico con motivo)
            motivo_rechazo = "Supera la capacidad operativa de cocina para el turno asignado."
            ped_rechazado = get_or_create_pedido(
                sector_admision.id, f_rechazado, EstadoPedidoEnum.rechazado, motivo=motivo_rechazo
            )
            for pers in [personas_map["35123456"], personas_map["38987654"]]:
                ensure_detalle(
                    ped_rechazado.id, pers.id, sector_admision.id, f_rechazado,
                    TipoComidaEnum.almuerzo, pers.tipo_menu_id, CondicionEnum.regular, EstadoAutorizacionEnum.no_autorizada
                )
            db.session.flush()
            print(f"[+] Pedido #{ped_rechazado.id} RECHAZADO verificado para {f_rechazado}.")

            # Pedido 3: CONFIRMADO VENCIDO (ayer) -> Para mostrar que NO se puede editar ni borrar
            ped_vencido = get_or_create_pedido(
                sector_admision.id, f_vencido, EstadoPedidoEnum.confirmado
            )
            ensure_detalle(
                ped_vencido.id, personas_map["35123456"].id, sector_admision.id, f_vencido,
                TipoComidaEnum.almuerzo, personas_map["35123456"].tipo_menu_id, CondicionEnum.regular, EstadoAutorizacionEnum.pendiente
            )
            db.session.flush()
            print(f"[+] Pedido #{ped_vencido.id} CONFIRMADO VENCIDO verificado para {f_vencido}.")

            # Pedido 4: CONFIRMADO VIGENTE (futuro: pasado mañana) -> Para mostrar que SÍ se puede editar y eliminar
            ped_vigente = get_or_create_pedido(
                sector_admision.id, f_vigente, EstadoPedidoEnum.confirmado
            )
            for pers in [personas_map["35123456"], personas_map["38987654"], personas_map["40111222"]]:
                ensure_detalle(
                    ped_vigente.id, pers.id, sector_admision.id, f_vigente,
                    TipoComidaEnum.almuerzo, pers.tipo_menu_id, CondicionEnum.regular, EstadoAutorizacionEnum.pendiente
                )
            db.session.flush()
            print(f"[+] Pedido #{ped_vigente.id} CONFIRMADO VIGENTE verificado para {f_vigente}.")

            # Pedido 5: En OTRO SECTOR (Guardia) con el residente Martín Díaz para probar CONFLICTO 409
            ped_guardia = get_or_create_pedido(
                sector_guardia.id, f_vigente, EstadoPedidoEnum.confirmado
            )
            
            residente_martin = personas_map["43888999"]
            ensure_detalle(
                ped_guardia.id, residente_martin.id, sector_guardia.id, f_vigente,
                TipoComidaEnum.almuerzo, residente_martin.tipo_menu_id, CondicionEnum.regular, EstadoAutorizacionEnum.pendiente
            )
            db.session.flush()
            print(f"[+] Residente Martín Díaz solicitado para Almuerzo en {sector_guardia.nombre} el {f_vigente} (listo para prueba de conflicto 409).")

            db.session.commit()
            print("================================================================")
            print("  ¡BASE DE DATOS PREPARADA CON ÉXITO PARA LA DEFENSA ORAL!     ")
            print("================================================================")
            print(f"  Sector:   {sector_admision.nombre}")
            print(f"  Usuarios: jefe.admision@hospital.com / jefe.quirofano@hospital.com")
            print(f"  Password: {pass_plana}")
            print(f"  Fecha Pedido Vigente: {f_vigente} (Pedido #{ped_vigente.id})")
            print("================================================================")

        except Exception as e:
            db.session.rollback()
            print(f"[-] ERROR durante la preparación: {e}")
            raise e

if __name__ == "__main__":
    run_seed_defensa()
