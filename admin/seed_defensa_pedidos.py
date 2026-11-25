"""
Script de Seed para la Defensa Oral: Módulo de Carga e Historial de Pedidos (Jefe de Servicio).
Idempotente: se puede ejecutar múltiples veces sin duplicar registros ni romper datos existentes.

Prepara:
1. Rol 'Jefe de Servicio' y Sector 'Quirófano'.
2. Sector alternativo 'Guardia y Emergencias' (para pruebas de colisión 409 entre sectores).
3. Usuario 'jefe.quirofano@hospital.com' con contraseña 'password123'.
4. Cupos para Quirófano (Desayuno: 4, Almuerzo: 5, Merienda: 4, Cena: 3).
5. Catálogos (Tipos de Personal y Tipos de Menú).
6. Personal Fijo en Quirófano (5 comensales con distintos tipos de menú).
7. Residentes disponibles en el padrón del hospital (Sofía Martínez y Martín Díaz).
8. Pedidos en el Historial con distintos estados:
   - Pedido Autorizado (histórico): para mostrar 'Lo Pedido' vs 'Lo Autorizado (solo lectura)'.
   - Pedido Rechazado (histórico): con motivo de rechazo visible.
   - Pedido Confirmado Vencido (ayer): para demostrar bloqueo por horario de corte.
   - Pedido Confirmado Vigente (futuro): para demostrar edición, baja y colisión 409 de fechas.
   - Pedido en otro sector (Guardia): asignando al residente Martín Díaz para probar colisión 409 de comensales.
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
        print("  INICIANDO PREPARACIÓN DE BASE DE DATOS PARA LA DEFENSA ORAL  ")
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

            # 2. Sectores
            sector_quirofano = db.session.scalar(select(Sector).filter_by(nombre='Quirófano'))
            if not sector_quirofano:
                sector_quirofano = Sector(nombre='Quirófano', descripcion='Sector de cirugías programadas y de guardia', activo=True)
                db.session.add(sector_quirofano)
                db.session.flush()
                print("[+] Sector 'Quirófano' creado.")
            else:
                sector_quirofano.activo = True
                print("[✓] Sector 'Quirófano' verificado.")

            sector_guardia = db.session.scalar(select(Sector).filter_by(nombre='Guardia y Emergencias'))
            if not sector_guardia:
                sector_guardia = Sector(nombre='Guardia y Emergencias', descripcion='Sector de urgencias', activo=True)
                db.session.add(sector_guardia)
                db.session.flush()
                print("[+] Sector 'Guardia y Emergencias' creado.")
            else:
                sector_guardia.activo = True

            # 3. Usuario Jefe de Servicio
            email_jefe = "jefe.quirofano@hospital.com"
            pass_plana = "password123"
            jefe_user = db.session.scalar(select(Usuario).filter_by(email=email_jefe))
            if not jefe_user:
                jefe_user = Usuario(
                    nombre="Carlos",
                    apellido="Rossi",
                    dni="35123456",
                    email=email_jefe,
                    password=generate_password_hash(pass_plana),
                    rol_id=rol_jefe.id,
                    sector_id=sector_quirofano.id,
                    activo=True
                )
                db.session.add(jefe_user)
                db.session.flush()
                print(f"[+] Usuario '{email_jefe}' creado con éxito.")
            else:
                jefe_user.password = generate_password_hash(pass_plana)
                jefe_user.rol_id = rol_jefe.id
                jefe_user.sector_id = sector_quirofano.id
                jefe_user.activo = True
                print(f"[✓] Usuario '{email_jefe}' actualizado (password: '{pass_plana}').")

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

            # 5. Cupos para Quirófano (moderados para demostrar excepciones con facilidad)
            cupos_config = [
                (TipoComidaEnum.desayuno, 4),
                (TipoComidaEnum.almuerzo, 5),
                (TipoComidaEnum.merienda, 4),
                (TipoComidaEnum.cena, 3),
            ]
            for comida, cant in cupos_config:
                cupo_item = db.session.scalar(select(Cupo).filter_by(sector_id=sector_quirofano.id, tipo_comida=comida))
                if not cupo_item:
                    db.session.add(Cupo(sector_id=sector_quirofano.id, tipo_comida=comida, cantidad=cant))
                else:
                    cupo_item.cantidad = cant
            db.session.flush()
            print("[✓] Cupos de Quirófano fijados: D:4, A:5, M:4, C:3.")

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

            # 7. Personal Fijo de Quirófano y Residentes
            personal_data = [
                {"dni": "35123456", "nombre": "Gonzalo", "apellido": "Pérez", "tipo_id": tipo_fijo.id, "menu_id": menu_general.id, "sector_id": sector_quirofano.id},
                {"dni": "38987654", "nombre": "Mariana", "apellido": "Gómez", "tipo_id": tipo_fijo.id, "menu_id": menu_celiaco.id, "sector_id": sector_quirofano.id},
                {"dni": "40111222", "nombre": "Lucas", "apellido": "Fernández", "tipo_id": tipo_fijo.id, "menu_id": menu_vegetariano.id, "sector_id": sector_quirofano.id},
                {"dni": "36444555", "nombre": "Andrea", "apellido": "Morales", "tipo_id": tipo_fijo.id, "menu_id": menu_general.id, "sector_id": sector_quirofano.id},
                {"dni": "37888999", "nombre": "Juan", "apellido": "Domínguez", "tipo_id": tipo_fijo.id, "menu_id": menu_sodio.id, "sector_id": sector_quirofano.id},
                # Residentes rotativos (sin sector asignado en su ficha, se buscan e incorporan dinámicamente)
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
                    p_obj.sector_id = p_dict["sector_id"]
                    p_obj.activo = True
                    p_obj.tipo_menu_id = p_dict["menu_id"]
                personas_map[p_dict["dni"]] = p_obj
            print("[✓] Personal Fijo y Residentes de prueba preparados.")

            # 8. Pedidos de Demostración en el Historial
            hoy = date.today()
            f_autorizado = hoy - timedelta(days=3)
            f_rechazado = hoy - timedelta(days=2)
            f_vencido = hoy - timedelta(days=1)
            # Fecha futura asegurada (pasado mañana para estar siempre después del horario de corte)
            f_vigente = hoy + timedelta(days=2)

            def get_or_create_pedido(sector_id, fecha, estado, periodicidad=PeriodicidadEnum.diaria, motivo=None):
                ped = db.session.scalar(
                    select(Pedido).filter_by(sector_id=sector_id, fecha_desde=fecha, estado=estado)
                )
                if not ped:
                    ped = Pedido(
                        sector_id=sector_id,
                        usuario_creador_id=jefe_user.id,
                        periodicidad=periodicidad,
                        fecha_desde=fecha,
                        fecha_hasta=fecha,
                        estado=estado,
                        motivo_rechazo=motivo,
                        fecha_creacion=datetime.now(timezone.utc) - timedelta(days=4)
                    )
                    db.session.add(ped)
                    db.session.flush()
                return ped

            # Pedido 1: AUTORIZADO (histórico)
            ped_autorizado = get_or_create_pedido(
                sector_quirofano.id, f_autorizado, EstadoPedidoEnum.autorizado
            )
            # Crear detalles para ped_autorizado si no tiene
            if not ped_autorizado.detalles:
                detalles_a = [
                    (personas_map["35123456"], TipoComidaEnum.almuerzo, CondicionEnum.regular, EstadoAutorizacionEnum.autorizada),
                    (personas_map["38987654"], TipoComidaEnum.almuerzo, CondicionEnum.regular, EstadoAutorizacionEnum.autorizada),
                    (personas_map["40111222"], TipoComidaEnum.almuerzo, CondicionEnum.regular, EstadoAutorizacionEnum.autorizada),
                    (personas_map["36444555"], TipoComidaEnum.almuerzo, CondicionEnum.regular, EstadoAutorizacionEnum.no_autorizada), # para mostrar no autorizada
                    (personas_map["35123456"], TipoComidaEnum.cena, CondicionEnum.regular, EstadoAutorizacionEnum.autorizada),
                ]
                for pers, comida, cond, est_auth in detalles_a:
                    db.session.add(DetallePedido(
                        pedido_id=ped_autorizado.id,
                        personal_id=pers.id,
                        sector_id=sector_quirofano.id,
                        fecha=f_autorizado,
                        tipo_comida=comida,
                        tipo_menu_id=pers.tipo_menu_id,
                        condicion=cond,
                        estado_autorizacion=est_auth
                    ))
                db.session.flush()
                print(f"[+] Pedido #{ped_autorizado.id} AUTORIZADO creado para {f_autorizado}.")
            else:
                print(f"[✓] Pedido #{ped_autorizado.id} AUTORIZADO verificado.")

            # Pedido 2: RECHAZADO (histórico con motivo)
            motivo_rechazo = "Supera la capacidad operativa de cocina para el turno asignado."
            ped_rechazado = get_or_create_pedido(
                sector_quirofano.id, f_rechazado, EstadoPedidoEnum.rechazado, motivo=motivo_rechazo
            )
            if not ped_rechazado.detalles:
                for pers in [personas_map["35123456"], personas_map["38987654"]]:
                    db.session.add(DetallePedido(
                        pedido_id=ped_rechazado.id,
                        personal_id=pers.id,
                        sector_id=sector_quirofano.id,
                        fecha=f_rechazado,
                        tipo_comida=TipoComidaEnum.almuerzo,
                        tipo_menu_id=pers.tipo_menu_id,
                        condicion=CondicionEnum.regular,
                        estado_autorizacion=EstadoAutorizacionEnum.no_autorizada
                    ))
                db.session.flush()
                print(f"[+] Pedido #{ped_rechazado.id} RECHAZADO creado para {f_rechazado}.")
            else:
                print(f"[✓] Pedido #{ped_rechazado.id} RECHAZADO verificado.")

            # Pedido 3: CONFIRMADO VENCIDO (ayer) -> Para mostrar que NO se puede editar ni borrar
            ped_vencido = get_or_create_pedido(
                sector_quirofano.id, f_vencido, EstadoPedidoEnum.confirmado
            )
            if not ped_vencido.detalles:
                db.session.add(DetallePedido(
                    pedido_id=ped_vencido.id,
                    personal_id=personas_map["35123456"].id,
                    sector_id=sector_quirofano.id,
                    fecha=f_vencido,
                    tipo_comida=TipoComidaEnum.almuerzo,
                    tipo_menu_id=personas_map["35123456"].tipo_menu_id,
                    condicion=CondicionEnum.regular,
                    estado_autorizacion=EstadoAutorizacionEnum.pendiente
                ))
                db.session.flush()
                print(f"[+] Pedido #{ped_vencido.id} CONFIRMADO VENCIDO creado para {f_vencido}.")
            else:
                print(f"[✓] Pedido #{ped_vencido.id} CONFIRMADO VENCIDO verificado.")

            # Pedido 4: CONFIRMADO VIGENTE (futuro: pasado mañana) -> Para mostrar que SÍ se puede editar y eliminar
            ped_vigente = get_or_create_pedido(
                sector_quirofano.id, f_vigente, EstadoPedidoEnum.confirmado
            )
            if not ped_vigente.detalles:
                for pers in [personas_map["35123456"], personas_map["38987654"], personas_map["40111222"]]:
                    db.session.add(DetallePedido(
                        pedido_id=ped_vigente.id,
                        personal_id=pers.id,
                        sector_id=sector_quirofano.id,
                        fecha=f_vigente,
                        tipo_comida=TipoComidaEnum.almuerzo,
                        tipo_menu_id=pers.tipo_menu_id,
                        condicion=CondicionEnum.regular,
                        estado_autorizacion=EstadoAutorizacionEnum.pendiente
                    ))
                db.session.flush()
                print(f"[+] Pedido #{ped_vigente.id} CONFIRMADO VIGENTE creado para {f_vigente}.")
            else:
                print(f"[✓] Pedido #{ped_vigente.id} CONFIRMADO VIGENTE verificado.")

            # Pedido 5: En OTRO SECTOR (Guardia) con el residente Martín Díaz para probar CONFLICTO 409
            ped_guardia = db.session.scalar(
                select(Pedido).filter_by(sector_id=sector_guardia.id, fecha_desde=f_vigente)
            )
            if not ped_guardia:
                ped_guardia = Pedido(
                    sector_id=sector_guardia.id,
                    usuario_creador_id=jefe_user.id,
                    periodicidad=PeriodicidadEnum.diaria,
                    fecha_desde=f_vigente,
                    fecha_hasta=f_vigente,
                    estado=EstadoPedidoEnum.confirmado,
                    fecha_creacion=datetime.now(timezone.utc)
                )
                db.session.add(ped_guardia)
                db.session.flush()
            
            residente_martin = personas_map["43888999"]
            det_martin = db.session.scalar(
                select(DetallePedido).filter_by(
                    personal_id=residente_martin.id,
                    fecha=f_vigente,
                    tipo_comida=TipoComidaEnum.almuerzo
                )
            )
            if not det_martin:
                db.session.add(DetallePedido(
                    pedido_id=ped_guardia.id,
                    personal_id=residente_martin.id,
                    sector_id=sector_guardia.id,
                    fecha=f_vigente,
                    tipo_comida=TipoComidaEnum.almuerzo,
                    tipo_menu_id=residente_martin.tipo_menu_id,
                    condicion=CondicionEnum.regular,
                    estado_autorizacion=EstadoAutorizacionEnum.pendiente
                ))
                db.session.flush()
                print(f"[+] Residente Martín Díaz solicitado para Almuerzo en {sector_guardia.nombre} el {f_vigente} (listo para prueba de conflicto 409).")
            else:
                print("[✓] Conflicto de residente en otro sector ya preparado.")

            db.session.commit()
            print("================================================================")
            print("  ¡BASE DE DATOS PREPARADA CON ÉXITO PARA LA DEFENSA ORAL!     ")
            print("================================================================")
            print(f"  Usuario:  {email_jefe}")
            print(f"  Password: {pass_plana}")
            print(f"  Sector:   {sector_quirofano.nombre}")
            print(f"  Fecha Pedido Vigente: {f_vigente} (Pedido #{ped_vigente.id})")
            print("================================================================")

        except Exception as e:
            db.session.rollback()
            print(f"[-] ERROR durante la preparación: {e}")
            raise e

if __name__ == "__main__":
    run_seed_defensa()
