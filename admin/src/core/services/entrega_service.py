"""Lógica de negocio para registrar y consultar entregas de comidas."""
from datetime import date
from typing import List, Optional, Tuple

from flask import current_app
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy import func

from src.core.database import db
from src.core.models.DetalleEntrega import DetalleEntrega
from src.core.models.DetallePedido import DetallePedido, TipoComidaEnum
from src.core.models.Entrega import Entrega
from src.core.models.Personal import Personal
from src.core.models.TipoMenu import TipoMenu
from src.core.services.comidas_autorizadas_service import (
                                                            consulta_comidas_autorizadas,
                                                            serializar_persona)
# para obtener el valor de elementos_por_pagina en listar_entregas
from src.core import obtener_configuracion_sistema


class EntregaService:
    """Lógica de negocio y consultas a la base de datos para el módulo de Entregas."""

    @staticmethod
    def _nombres(personas: dict, ids: List[int]) -> str:
        """Arma 'Apellido, Nombre (DNI ...)' de cada persona para los mensajes de error."""
        return "; ".join(
            f"{personas[pid].apellido}, {personas[pid].nombre} (DNI {personas[pid].dni})"
            for pid in ids
        )

    # para el endpoint POST /api/deliveries
    @staticmethod
    def registrar_entrega(
        usuario_id: int,
        tipo_comida: TipoComidaEnum,
        personas_ids: List[int],
        responsable_id: int,
        tercero: Optional[dict] = None,
    ) -> Tuple[Optional[Entrega], Optional[str], int]:
        """
        Registra en una sola operación la entrega de una comida a una o varias personas.

        Reglas:
        - La fecha es la de hoy; la fecha/hora de registro la completa la base.
        - Cada persona debe tener la comida autorizada para hoy y aún no entregada.
        - Todo se guarda en una única transacción: o se registran todas o ninguna.

        Devuelve (entrega, None, 201) si sale bien, o (None, mensaje_error, status) si no.
        """
        hoy = date.today()

        # 1. Que existan todas las personas y el responsable
        ids_buscados = set(personas_ids)
        personas = {
            p.id: p
            for p in db.session.query(Personal).filter(Personal.id.in_(ids_buscados)).all()
        }
        inexistentes = sorted(ids_buscados - personas.keys())
        if inexistentes:
            return None, f"No existen personas con id: {inexistentes}.", 400
        # 1b. Un tercero no puede ser alguien registrado como personal
        if tercero:
            registrado = (
                db.session.query(Personal)
                .filter(Personal.dni == tercero["dni"])
                .first()
            )
            if registrado:
                return (None,
                        f"El DNI {tercero['dni']} pertenece a personal registrado "
                        f"({registrado.apellido}, {registrado.nombre}); "
                        f"no puede figurar como tercero.",
                        400)
        # 2. Autorizaciones de hoy para esa comida (misma consulta que /authorized-meals)
        filas = (
            consulta_comidas_autorizadas()
            .filter(
                DetallePedido.personal_id.in_(personas_ids),
                DetallePedido.fecha == hoy,
                DetallePedido.tipo_comida == tipo_comida,
            )
            .all()
        )

        pendientes = {}
        con_autorizacion = set()
        for detalle, entrega_id in filas:
            con_autorizacion.add(detalle.personal_id)
            if entrega_id is None:
                pendientes.setdefault(detalle.personal_id, detalle)

        # 3. Reglas: primero que estén autorizadas, después que no estén entregadas
        sin_autorizacion = [pid for pid in personas_ids if pid not in con_autorizacion]
        if sin_autorizacion:
            nombres = EntregaService._nombres(personas, sin_autorizacion)
            fecha = hoy.strftime('%d/%m/%Y')
            return (None,
                    f"Sin autorización vigente para {tipo_comida.value} "
                    f"del {fecha}: {nombres}.",
                    400)

        ya_entregadas = [pid for pid in personas_ids if pid not in pendientes]
        if ya_entregadas:
            nombres = EntregaService._nombres(personas, ya_entregadas)
            fecha = hoy.strftime('%d/%m/%Y')
            return None, f"Ya retiraron {tipo_comida.value} del {fecha}: {nombres}.", 409

        # 4. Guardar todo en una única transacción
        entrega = Entrega(usuario_entrega_id=usuario_id, personal_retiro_id=responsable_id)
        if tercero:
            entrega.retiro_tercero_dni = tercero["dni"]
            entrega.retiro_tercero_nombre = tercero["nombre"]
            entrega.retiro_tercero_apellido = tercero["apellido"]
        for pid in personas_ids:
            entrega.detalles.append(DetalleEntrega(detalle_pedido=pendientes[pid]))
        db.session.add(entrega)

        try:
            db.session.commit()
        except IntegrityError:
            # Dos usuarios registraron la misma comida a la vez: detalle_pedido_id es UNIQUE
            db.session.rollback()
            current_app.logger.warning(
                "Entrega simultánea detectada (usuario %s, personas %s)", usuario_id, personas_ids
            )
            return None, "La comida fue entregada por otra operación simultánea.", 409
        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.exception("Error al registrar la entrega (usuario %s)", usuario_id)
            raise

        return entrega, None, 201

    # para el endpoint GET /api/deliveries
    @staticmethod
    def listar_entregas(
        fecha=None, sector_id=None, tipo_comida=None, page: int = 1, per_page: Optional[int] = None
    ) -> Tuple[List[Entrega], int, int]:
        """
        Lista entregas paginadas, filtrando por los datos de la comida entregada.

        Si no se indica per_page, se usa el configurado en Ajustes del sistema (máx. 25).

        Devuelve (entregas de la página, total de entregas, per_page usado).
        """
        if not per_page:
            configuracion = obtener_configuracion_sistema()
            per_page = configuracion.elementos_por_pagina if configuracion else 25
        per_page = min(per_page, 25)

        query = (
            db.session.query(Entrega)
            .join(Entrega.detalles)
            .join(DetalleEntrega.detalle_pedido)
        )
        if fecha:
            query = query.filter(DetallePedido.fecha == fecha)
        if sector_id:
            query = query.filter(DetallePedido.sector_id == sector_id)
        if tipo_comida:
            query = query.filter(DetallePedido.tipo_comida == tipo_comida)

        query = query.distinct()
        total = query.count()
        entregas = (
            query.order_by(Entrega.fecha_entrega.desc(), Entrega.id.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )
        return entregas, total, per_page

    @staticmethod
    def obtener_entrega(entrega_id: int) -> Optional[Entrega]:
        """Obtiene una entrega por su ID o None si no existe."""
        return db.session.get(Entrega, entrega_id)

    @staticmethod
    def resumen_entregas(fecha, tipo_comida=None, sector_id=None) -> dict:
        """
        Totales de comidas autorizadas vs. entregadas de una fecha,
        discriminados por tipo de comida y tipo de menú.

        Args:
            fecha: date de las comidas.
            tipo_comida: TipoComidaEnum opcional; si no se envía, se incluyen las cuatro comidas.
            sector_id: id de sector opcional.

        Returns:
            Diccionario con los totales generales y la lista `por_comida`,
            cada una con su detalle `por_menu`.
        """
        consulta = (
            consulta_comidas_autorizadas()
            .join(TipoMenu, DetallePedido.tipo_menu_id == TipoMenu.id)
            .filter(DetallePedido.fecha == fecha)
        )
        if tipo_comida:
            consulta = consulta.filter(DetallePedido.tipo_comida == tipo_comida)
        if sector_id:
            consulta = consulta.filter(DetallePedido.sector_id == sector_id)

        filas = (
            consulta.with_entities(
                DetallePedido.tipo_comida,
                TipoMenu.id,
                TipoMenu.nombre,
                func.count(DetallePedido.id),
                func.count(DetalleEntrega.id),
            )
            .group_by(DetallePedido.tipo_comida, TipoMenu.id, TipoMenu.nombre)
            .order_by(DetallePedido.tipo_comida, TipoMenu.nombre)
            .all()
        )

        # Se muestran todas las comidas pedidas aunque tengan 0 autorizadas
        comidas = [tipo_comida] if tipo_comida else list(TipoComidaEnum)
        por_comida = {
            comida: {"tipo_comida": comida.value, "autorizadas": 0, "entregadas": 0,
                     "pendientes": 0, "por_menu": []}
            for comida in comidas
        }
        for comida, menu_id, menu_nombre, autorizadas, entregadas in filas:
            grupo = por_comida[comida]
            grupo["por_menu"].append({
                "tipo_menu": {"id": menu_id, "nombre": menu_nombre},
                "autorizadas": autorizadas,
                "entregadas": entregadas,
                "pendientes": autorizadas - entregadas,
            })
            grupo["autorizadas"] += autorizadas
            grupo["entregadas"] += entregadas
            grupo["pendientes"] += autorizadas - entregadas

        total_autorizadas = sum(grupo["autorizadas"] for grupo in por_comida.values())
        total_entregadas = sum(grupo["entregadas"] for grupo in por_comida.values())
        return {
            "total_autorizadas": total_autorizadas,
            "total_entregadas": total_entregadas,
            "total_pendientes": total_autorizadas - total_entregadas,
            "por_comida": list(por_comida.values()),
        }

    @staticmethod
    def _serializar_responsable(entrega: Entrega) -> dict:
        """Devuelve el responsable del retiro: una persona del personal o un tercero.
        Args:
            entrega: Entrega a serializar.
        Returns:
            Dict con los datos del responsable.
        """
        if entrega.personal_retiro:
            return {**serializar_persona(entrega.personal_retiro), "tercero": False}
        return {
            "id": None,
            "dni": entrega.retiro_tercero_dni,
            "nombre": entrega.retiro_tercero_nombre,
            "apellido": entrega.retiro_tercero_apellido,
            "tercero": True,
        }

    @staticmethod
    def serializar_entrega(entrega: Entrega, completo: bool = False) -> dict:
        """
        Convierte una entrega en un diccionario para la API.

        Si `completo` es True incluye cada persona con su comida, menú y sector.
        Args:
            entrega: Entrega a serializar.
            completo: bool, si se incluyen los detalles de cada persona.
        Returns:
            Dict con los datos de la entrega.
        """
        detalles = [d.detalle_pedido for d in entrega.detalles]
        datos = {
            "id": entrega.id,
            "fecha_hora": entrega.fecha_entrega.isoformat() if entrega.fecha_entrega else None,
            "registrada_por": {
                "id": entrega.usuario_entrega.id,
                "nombre": entrega.usuario_entrega.nombre,
                "apellido": entrega.usuario_entrega.apellido,
            },
            # Persona que retiró la comida (puede ser un tercero)
            "responsable": EntregaService._serializar_responsable(entrega),
            "tipo_comida": detalles[0].tipo_comida.value if detalles else None,
            "fecha_comida": detalles[0].fecha.isoformat() if detalles else None,
            "cantidad_personas": len(detalles),
        }
        if completo:
            datos["personas"] = [
                {
                    "detalle_pedido_id": d.id,
                    "persona": serializar_persona(d.personal),
                    "tipo_menu": {"id": d.tipo_menu.id, "nombre": d.tipo_menu.nombre},
                    "sector": {"id": d.sector.id, "nombre": d.sector.nombre},
                    "condicion": d.condicion.value,
                }
                for d in detalles
            ]
        return datos
