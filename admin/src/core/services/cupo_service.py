from typing import Optional
from flask import current_app
from sqlalchemy.exc import SQLAlchemyError

from src.core.database import db
from src.core.models.Cupo import Cupo
from src.core.models.Sector import Sector
from src.core.models.DetallePedido import TipoComidaEnum

MAX_POR_PAGINA = 25


class CupoService:
    """Lógica de negocio y consultas a la base de datos para Cupos."""

    @staticmethod
    def validar_datos(
        sector_id: int,
        tipo_comida: TipoComidaEnum,
        cantidad: int,
    ) -> Optional[str]:
        """
        Valida los datos comunes para crear y actualizar cupos.

        Args:
            sector_id: Identificador del sector.
            tipo_comida: Enum de tipo de comida.
            cantidad: Cantidad de comensales.

        Returns:
            Optional[str]: Mensaje de error de validación o None si es válido.
        """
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
        """
        Obtiene cupos filtrando por sector y tipo de comida.

        Args:
            sector_id: Filtro opcional por sector.
            tipo_comida: Filtro opcional por tipo de comida.

        Returns:
            list[Cupo]: Lista de cupos encontrados.
        """
        query = db.session.query(Cupo)

        if sector_id is not None:
            query = query.filter(Cupo.sector_id == sector_id)

        if tipo_comida is not None:
            query = query.filter(Cupo.tipo_comida == tipo_comida)

        return (
            query.join(Cupo.sector)
            .order_by(Cupo.sector_id, Cupo.id)
            .all()
        )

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
        """
        Crea un cupo si los datos son válidos y no existe otro cupo para el mismo sector y comida.

        Returns:
            tuple[Optional[Cupo], Optional[str], int]: (cupo, error, status_code)
        """
        error = CupoService.validar_datos(sector_id, tipo_comida, cantidad)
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

            current_app.logger.info(
                "Cupo %s creado correctamente para el sector %s, tipo de comida %s.",
                cupo.id,
                sector_id,
                tipo_comida.value,
            )
            return cupo, None, 201

        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.exception(
                "Error de base de datos al crear un cupo para el sector %s.",
                sector_id,
            )
            return None, "No se pudo guardar el cupo.", 500

    @staticmethod
    def actualizar_cupo(
        id_cupo: int,
        sector_id: int,
        tipo_comida: TipoComidaEnum,
        cantidad: int,
    ) -> tuple[Optional[Cupo], Optional[str], int]:
        """
        Actualiza un cupo existente según los requerimientos de Etapa 2.

        Reglas de negocio:
        - La modificación sólo aplica a pedidos posteriores al cambio y no afecta
          pedidos ni entregas existentes (se eliminó la restricción de cantidad menor a entregados).
        - Errores:
          - 400 si la cantidad no es mayor que cero o el sector está inactivo.
          - 404 si el cupo no existe.
          - 409 si ya existe otro cupo para el mismo sector y tipo de comida.

        Returns:
            tuple[Optional[Cupo], Optional[str], int]: (cupo, error, status_code)
        """
        cupo = db.session.get(Cupo, id_cupo)
        if cupo is None:
            return None, "El cupo especificado no existe.", 404

        error = CupoService.validar_datos(sector_id, tipo_comida, cantidad)
        if error:
            return None, error, 400

        # No puede existir otro cupo distinto con el mismo sector y tipo de comida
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
            return (
                None,
                "Ya existe otro cupo para ese sector y tipo de comida.",
                409,
            )

        try:
            cupo.sector_id = sector_id
            cupo.tipo_comida = tipo_comida
            cupo.cantidad = cantidad

            db.session.commit()
            current_app.logger.info(
                "Cupo %s actualizado correctamente: sector %s, tipo %s, cantidad %s.",
                cupo.id,
                sector_id,
                tipo_comida.value,
                cantidad,
            )
            return cupo, None, 200

        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.exception(
                "Error de base de datos al actualizar el cupo %s.",
                id_cupo,
            )
            return None, "No se pudo actualizar el cupo.", 500

    @staticmethod
    def eliminar_cupo(id_cupo: int) -> tuple[bool, Optional[str], int]:
        """Elimina un cupo si existe y no está asociado a otros registros."""
        cupo = db.session.get(Cupo, id_cupo)
        if cupo is None:
            return False, "El cupo no existe.", 404

        try:
            db.session.delete(cupo)
            db.session.commit()
            current_app.logger.info(
                "Cupo %s eliminado correctamente.",
                id_cupo,
            )
            return True, None, 200

        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.exception(
                "Error de base de datos al eliminar el cupo %s.",
                id_cupo,
            )
            return (
                False,
                "No se pudo eliminar el cupo. Puede estar asociado a otros registros.",
                409,
            )

    @staticmethod
    def cupos_por_sector(sector_id: int) -> dict[str, int]:
        """Devuelve la cantidad configurada por tipo de comida para un sector."""
        cupos = (
            db.session.query(Cupo)
            .filter(Cupo.sector_id == sector_id)
            .all()
        )
        return {cupo.tipo_comida.value: cupo.cantidad for cupo in cupos}
