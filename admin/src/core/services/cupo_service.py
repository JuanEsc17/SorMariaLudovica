from typing import List, Optional, Tuple
from src.core.database import db
from src.core.models.Cupo import Cupo
from src.core.models.Sector import Sector


class CupoService:
    """Lógica de negocio y consultas a la base de datos para el módulo de Cupos."""

    @staticmethod
    def obtener_cupos(sector_id: Optional[int] = None, tipo_comida: Optional[str] = None) -> List[Cupo]:
        """Obtiene el listado de cupos aplicando filtros opcionales."""
        query = db.session.query(Cupo)

        if sector_id:
            query = query.filter(Cupo.sector_id == sector_id)
        if tipo_comida:
            query = query.filter(Cupo.tipo_comida == tipo_comida)

        return query.all()

    @staticmethod
    def obtener_cupo_por_id(id_cupo: int) -> Optional[Cupo]:
        """Obtiene un cupo específico por su ID."""
        return db.session.get(Cupo, id_cupo)

    @staticmethod
    def crear_cupo(sector_id: int, tipo_comida: str, cantidad: int) -> Tuple[Optional[Cupo], Optional[str]]:
        """
        Crea un nuevo cupo aplicando las reglas de negocio:
        - Cantidad estrictamente mayor a 0.
        - Sector existente y en estado activo.
        - Unicidad por combinación (sector_id + tipo_comida).
        """
        if not sector_id or not tipo_comida or cantidad is None:
            return None, "Faltan datos obligatorios (sector_id, tipo_comida, cantidad)."

        if cantidad <= 0:
            return None, "La cantidad del cupo debe ser mayor a cero."

        # Validar que el sector exista y esté activo
        sector = db.session.get(Sector, sector_id)
        if not sector or not sector.activo:
            return None, "El sector especificado no existe o se encuentra inactivo."

        # Validar que no exista ya un cupo para ese sector y tipo de comida
        cupo_existente = db.session.query(Cupo).filter(
            Cupo.sector_id == sector_id,
            Cupo.tipo_comida == tipo_comida
        ).first()

        if cupo_existente:
            return None, "Ya existe un cupo configurado para este sector y tipo de comida."

        try:
            nuevo_cupo = Cupo(
                sector_id=sector_id,
                tipo_comida=tipo_comida,
                cantidad=cantidad
            )
            db.session.add(nuevo_cupo)
            db.session.commit()
            return nuevo_cupo, None
        except Exception as e:
            db.session.rollback()
            return None, f"Error al guardar en la base de datos: {str(e)}"

    @staticmethod
    def actualizar_cupo(id_cupo: int, sector_id: int, tipo_comida: str, cantidad: int) -> Tuple[Optional[Cupo], Optional[str]]:
        """Modifica un cupo existente validando reglas de negocio."""
        cupo = db.session.get(Cupo, id_cupo)
        if not cupo:
            return None, "El cupo especificado no existe."

        if cantidad <= 0:
            return None, "La cantidad del cupo debe ser mayor a cero."

        # Validar no duplicar sector + tipo_comida con otro cupo existente
        cupo_duplicado = db.session.query(Cupo).filter(
            Cupo.sector_id == sector_id,
            Cupo.tipo_comida == tipo_comida,
            Cupo.id != id_cupo
        ).first()

        if cupo_duplicado:
            return None, "Ya existe otro cupo configurado para este sector y tipo de comida."

        cupo.sector_id = sector_id
        cupo.tipo_comida = tipo_comida
        cupo.cantidad = cantidad

        db.session.commit()
        return cupo, None

    @staticmethod
    def cupos_por_sector(sector_id: int) -> dict:
        """Devuelve {tipo_comida: cantidad} con el cupo regular de cada comida del sector."""
        cupos = db.session.query(Cupo).filter(Cupo.sector_id == sector_id).all()
        return {c.tipo_comida: c.cantidad for c in cupos}