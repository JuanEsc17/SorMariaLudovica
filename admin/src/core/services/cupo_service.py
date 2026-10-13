from typing import Optional
from sqlalchemy.exc import SQLAlchemyError

from src.core.database import db
from src.core.models.Cupo import Cupo
from src.core.models.Sector import Sector
from src.core.models.DetallePedido import TipoComidaEnum
from src.core.models.DetallePedido import DetallePedido
from src.core.models.DetalleEntrega import DetalleEntrega 
from sqlalchemy import func


MAX_POR_PAGINA = 25


class CupoService:
    """Lógica de negocio y consultas a la base de datos para Cupos."""

    @staticmethod
    def validar_datos(
        sector_id: int,
        tipo_comida: TipoComidaEnum,
        cantidad: int,
    ) -> Optional[str]:
        """Valida los datos comunes para crear y actualizar cupos."""

        if type(sector_id) is not int or sector_id <= 0:
            return "El sector debe ser un identificador entero positivo."

        if not isinstance(tipo_comida, TipoComidaEnum):
            return "El tipo de comida no es válido."

        if type(cantidad) is not int or cantidad <= 0:
            return "La cantidad debe ser un entero mayor que cero."

        sector = db.session.get(Sector, sector_id)
        if not sector:
            return "El sector especificado no existe."

        if not sector.activo:
            return "No se pueden configurar cupos para un sector inactivo."

        return None

    
    @staticmethod
    def obtener_cupos(
        sector_id: Optional[int] = None,
        tipo_comida: Optional[TipoComidaEnum] = None,
    ) -> list[Cupo]:
        """Obtiene cupos filtrando por sector y tipo de comida, si se especifican."""
        query = db.session.query(Cupo)

        if sector_id is not None:
            query = query.filter(Cupo.sector_id == sector_id)

        if tipo_comida is not None:
            query = query.filter(Cupo.tipo_comida == tipo_comida)

        return query.join(Cupo.sector).order_by(
            Sector.nombre.asc(),
            Cupo.tipo_comida.asc(),
        ).all()


    @staticmethod
    def obtener_cupo_por_id(id_cupo: int) -> Optional[Cupo]:
        """Obtiene un cupo por su identificador."""
        return db.session.get(Cupo, id_cupo)

    @staticmethod
    def crear_cupo(
        sector_id: int,
        tipo_comida: TipoComidaEnum,
        cantidad: int,
    ) -> tuple[Optional[Cupo], Optional[str], int]:
        """Crea un cupo si los datos y las reglas de negocio son válidos."""

        error = CupoService.validar_datos(
            sector_id, tipo_comida, cantidad
        )
        if error:
            return None, error, 400

        existente = (
            db.session.query(Cupo)
            .filter_by(sector_id=sector_id, tipo_comida=tipo_comida)
            .first()
        )

        if existente:
            return (
                None,
                "Ya existe un cupo para ese sector y tipo de comida.",
                409,
            )

        try:
            cupo = Cupo(
                sector_id=sector_id,
                tipo_comida=tipo_comida,
                cantidad=cantidad,
            )
            db.session.add(cupo)
            db.session.commit()
            return cupo, None, 201

        except SQLAlchemyError:
            db.session.rollback()
            return None, "No se pudo guardar el cupo.", 500

    @staticmethod
    def _obtener_cantidad_entregada_periodo(sector_id: int, tipo_comida: TipoComidaEnum) -> int:
        """
        Calcula la cantidad total de comidas entregadas/solicitadas
        para un sector y tipo de comida en el período activo/vigente.
        """
        # Ejemplo de consulta: Contar entregas realizadas o solicitudes activas del período
        total_entregado = (
            db.session.query(func.count(DetalleEntrega.id))
            .join(DetallePedido, DetalleEntrega.detalle_pedido_id == DetallePedido.id)
            .filter(
                DetallePedido.sector_id == sector_id,
                DetallePedido.tipo_comida == tipo_comida,
                DetallePedido.estado == "entregado" 
            )
            .scalar()
        ) or 0

        return total_entregado

    @staticmethod
    def actualizar_cupo(
        id_cupo: int,
        sector_id: int,
        tipo_comida: TipoComidaEnum,
        cantidad: int,
    ) -> tuple[Optional[Cupo], Optional[str], int]:
        """Actualiza un cupo existente sin modificar pedidos históricos."""

        cupo = db.session.get(Cupo, id_cupo)
        if not cupo:
            return None, "El cupo especificado no existe.", 404

        error = CupoService.validar_datos(sector_id, tipo_comida, cantidad)
        if error:
            return None, error, 400

        # 1. Validar no duplicar sector + tipo_comida con otro cupo existente
        duplicado = (
            db.session.query(Cupo)
            .filter(
                Cupo.sector_id == sector_id,
                Cupo.tipo_comida == tipo_comida,
                Cupo.id != id_cupo,
            )
            .first()
        )

        if duplicado:
            return None, "Ya existe otro cupo para ese sector y tipo de comida.", 409

        # Verificar que la nueva cantidad no sea menor a lo ya entregado en el período
        cant_entregada = CupoService._obtener_cantidad_entregada_periodo(sector_id, tipo_comida)
        if cantidad < cant_entregada:
            return (
                None,
                f"La cantidad ({cantidad}) no puede ser menor a las comidas ya entregadas en el período ({cant_entregada}).",
                400,
            )

        try:
            cupo.sector_id = sector_id
            cupo.tipo_comida = tipo_comida
            cupo.cantidad = cantidad
            db.session.commit()
            return cupo, None, 200

        except SQLAlchemyError:
            db.session.rollback()
            return None, "No se pudo actualizar el cupo.", 500

    
    @staticmethod
    def eliminar_cupo(id_cupo: int) -> tuple[bool, Optional[str], int]:
        cupo = db.session.get(Cupo, id_cupo)

        if cupo is None:
            return False, "El cupo no existe.", 404

        try:
            db.session.delete(cupo)
            db.session.commit()
            return True, None, 200

        except SQLAlchemyError:
            db.session.rollback()
            return False, (
                "No se pudo eliminar el cupo. "
                "Puede estar asociado a otros registros."
            ), 409


    @staticmethod
    def cupos_por_sector(sector_id: int) -> dict[str, int]:
        """Devuelve la cantidad configurada por tipo de comida."""

        cupos = (
            db.session.query(Cupo)
            .filter(Cupo.sector_id == sector_id)
            .all()
        )

        return {
            cupo.tipo_comida.value: cupo.cantidad
            for cupo in cupos
        }
