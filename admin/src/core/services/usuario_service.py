from typing import Optional, Tuple, Dict, Any
from sqlalchemy import or_, asc, desc
from werkzeug.security import generate_password_hash
from sqlalchemy.exc import IntegrityError
from src.core.database import db
from src.core.models.Usuario import Usuario
from src.core.models.Rol import Rol
from src.core.models.Sector import Sector
from src.core.models.Pedido import Pedido
from src.core.models.DetallePedido import DetallePedido
from src.core.models.Entrega import Entrega
from src.core.validators.validaciones_usuario import (
    validar_nombre, 
    validar_apellido,
    validar_dni,
    validar_email,
)


class UsuarioService:
    """Servicio con la lógica de negocio y consultas SQLAlchemy para el Módulo de Usuarios."""

    @staticmethod
    def listar_usuarios_paginados(
        busqueda: Optional[str] = None,
        email: Optional[str] = None,
        dni: Optional[str] = None,
        activo: Optional[bool] = None,
        rol_id: Optional[int] = None,
        sector_id: Optional[int] = None,
        ordenar_por: str = "fecha_creacion",
        sentido: str = "desc",
        pagina: int = 1,
        por_pagina: int = 25
    ) -> Tuple[list[Usuario], int]:
        """
        Consulta y retorna la lista de usuarios paginados aplicando filtros combinados y ordenamiento.
        Devuelve una tupla: (lista_de_usuarios, total_de_registros)
        """
        query = db.session.query(Usuario)

        # 1. Filtros combinables
        if busqueda:
            termino = f"%{busqueda.strip()}%"
            query = query.filter(
                or_(
                    Usuario.nombre.ilike(termino),
                    Usuario.apellido.ilike(termino)
                )
            )

        if email:
            query = query.filter(Usuario.email.ilike(f"%{email.strip()}%"))

        if dni:
            query = query.filter(Usuario.dni.like(f"%{dni.strip()}%"))

        if activo is not None:
            query = query.filter(Usuario.activo == activo)

        if rol_id:
            query = query.filter(Usuario.rol_id == rol_id)

        if sector_id:
            query = query.filter(Usuario.sector_id == sector_id)

        # 2. Criterio de ordenamiento
        columna_orden = Usuario.fecha_creacion  # Por defecto
        if ordenar_por == "apellido_nombre":
            columna_orden = Usuario.apellido
        elif ordenar_por == "email":
            columna_orden = Usuario.email

        criterio_orden = desc(columna_orden) if sentido.lower() == "desc" else asc(columna_orden)
        
        # Para orden secundario si se elige apellido
        if ordenar_por == "apellido_nombre":
            criterio_secundario = desc(Usuario.nombre) if sentido.lower() == "desc" else asc(Usuario.nombre)
            query = query.order_by(criterio_orden, criterio_secundario)
        else:
            query = query.order_by(criterio_orden)

        # 3. Paginación del lado del servidor
        total = query.count()
        registros = query.offset((pagina - 1) * por_pagina).limit(por_pagina).all()

        return registros, total

    @staticmethod
    def obtener_por_id(id_usuario: int) -> Optional[Usuario]:
        """Obtiene un usuario por su clave primaria."""
        return db.session.get(Usuario, id_usuario)

    @staticmethod
    def crear_usuario(datos: Dict[str, Any]) -> Tuple[Optional[Usuario], Optional[str]]:
        """Crea un usuario validando unicidad, contraseñas y asignación de sectores."""
        email = datos.get("email", "").strip().lower()
        nombre = datos.get("nombre", "").strip()
        apellido = datos.get("apellido", "").strip()
        dni = datos.get("dni", "").strip()
        password = datos.get("password", "")
        rol_id = datos.get("rol_id")
        sector_id = datos.get("sector_id")
        activo = datos.get("activo", True)

        # Validaciones de campos obligatorios
        if not email or not nombre or not apellido or not dni or not password or not rol_id:
            return None, "Todos los campos obligatorios deben estar completos."

        # Validaciones de formato mediante validators
        if not validar_nombre(nombre):
            return None, "El nombre solo puede contener letras."

        if not validar_apellido(apellido):
            return None, "El apellido solo puede contener letras."

        if not validar_dni(dni):
            return None, "El DNI debe contener únicamente números."

        if not validar_email(email):
            return None, "Ingresá un correo electrónico válido."

        # Validar unicidad de Correo Electrónico
        if db.session.query(Usuario).filter(Usuario.email == email).first():
            return None, "Ya existe un usuario registrado con ese correo electrónico."

        # Validar unicidad de DNI
        if db.session.query(Usuario).filter(Usuario.dni == dni).first():
            return None, "Ya existe un usuario registrado con ese DNI."

        # Verificar Rol
        rol = db.session.get(Rol, rol_id)
        if not rol:
            return None, "El rol especificado no es válido."

        # Reglas de Negocio para Asignación de Sectores
        if rol.nombre == "Jefe de Servicio":
            if not sector_id:
                return None, "La selección de un sector es obligatoria para el rol Jefe de Servicio."
            
            sector = db.session.get(Sector, sector_id)
            if not sector or not sector.activo:
                return None, "No se puede asociar un usuario a un sector inactivo o inexistente."
        else:
            # Los demás roles no llevan sector
            sector_id = None

        # Creación del usuario con hash seguro
        nuevo_usuario = Usuario(
            email=email,
            nombre=nombre,
            apellido=apellido,
            dni=dni,
            password=generate_password_hash(password),
            activo=activo,
            rol_id=rol_id,
            sector_id=sector_id
        )

        db.session.add(nuevo_usuario)
        db.session.commit()
        return nuevo_usuario, None

    @staticmethod
    def actualizar_usuario(id_usuario: int, datos: Dict[str, Any]) -> Tuple[Optional[Usuario], Optional[str]]:
        """Actualiza la información de un usuario conservando o cambiando su contraseña."""
        usuario = db.session.get(Usuario, id_usuario)
        if not usuario:
            return None, "El usuario especificado no existe."

        email = datos.get("email", "").strip().lower()
        nombre = datos.get("nombre", "").strip()
        apellido = datos.get("apellido", "").strip()
        dni = datos.get("dni", "").strip()
        password = datos.get("password", "")
        rol_id = datos.get("rol_id")
        sector_id = datos.get("sector_id")
        activo = datos.get("activo", True)

        # Validaciones de formato mediante validators
        if not validar_nombre(nombre):
            return None, "El nombre solo puede contener letras."
        
        if not validar_apellido(apellido):
            return None, "El apellido solo puede contener letras."
        
        if not validar_dni(dni):
            return None, "El DNI debe contener únicamente números."
        
        if not validar_email(email):
            return None, "Ingresá un correo electrónico válido."

        # Validar unicidad del correo electrónico si cambia
        if email != usuario.email:
            if db.session.query(Usuario).filter(Usuario.email == email, Usuario.id != id_usuario).first():
                return None, "Ya existe otro usuario registrado con ese correo electrónico."

        # Validar unicidad del DNI si cambia
        if dni != usuario.dni:
            if db.session.query(Usuario).filter(Usuario.dni == dni, Usuario.id != id_usuario).first():
                return None, "Ya existe otro usuario registrado con ese DNI."

        rol = db.session.get(Rol, rol_id)
        if not rol:
            return None, "El rol especificado no es válido."
        # Regla: los Administradores no pueden ser bloqueados/desactivados
        if rol.nombre == "Administrador" and not activo:
            return None, "Los usuarios con rol Administrador no pueden ser bloqueados."
        
        # Reglas de Negocio para Asignación de Sectores
        if rol.nombre == "Jefe de Servicio":
            if not sector_id:
                return None, "La selección de un sector es obligatoria para el rol Jefe de Servicio."
            
            sector = db.session.get(Sector, sector_id)
            if not sector or not sector.activo:
                return None, "No se puede asociar un usuario a un sector inactivo o inexistente."
        else:
            sector_id = None  # Si cambia de rol, se elimina la asociación con el sector

        # Actualizar campos
        usuario.email = email
        usuario.nombre = nombre
        usuario.apellido = apellido
        usuario.dni = dni
        usuario.rol_id = rol_id
        usuario.sector_id = sector_id
        usuario.activo = activo

        # Si se ingresó una nueva contraseña, se encripta. Si quedó vacía, se conserva la actual.
        if password and len(password.strip()) > 0:
            usuario.password = generate_password_hash(password)

        db.session.commit()
        return usuario, None

    @staticmethod
    def cambiar_estado_bloqueo(id_usuario: int, activo: bool) -> Tuple[bool, Optional[str]]:
        """Bloquea o desbloquea una cuenta de usuario."""
        usuario = db.session.get(Usuario, id_usuario)
        if not usuario:
            return False, "Usuario no encontrado."

        if usuario.rol and usuario.rol.nombre == "Administrador" and not activo:
            return False, "Los usuarios con rol Administrador no pueden ser bloqueados."

        usuario.activo = activo
        db.session.commit()
        return True, None

    @staticmethod
    def eliminar_o_desactivar(
        id_usuario: int,
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Elimina al usuario si no tiene operaciones asociadas.
        Si tiene operaciones, lo desactiva para conservar el historial.

        Retorna: (éxito, acción realizada, mensaje de error).
        La acción puede ser 'eliminado' o 'desactivado'.
        """
        usuario = db.session.get(Usuario, id_usuario)

        if not usuario:
            return False, None, "El usuario no existe."

        # Comprobar si creó o autorizó algún pedido.
        tiene_pedidos = (
            db.session.query(Pedido.id)
            .filter(
                or_(
                    Pedido.usuario_creador_id == id_usuario,
                    Pedido.usuario_autorizador_id == id_usuario,
                )
            )
            .first()
            is not None
        )

        # Comprobar si autorizó algún detalle de pedido.
        tiene_autorizaciones = (
            db.session.query(DetallePedido.id)
            .filter(
                DetallePedido.usuario_autorizo_id == id_usuario
            )
            .first()
            is not None
        )

        # Comprobar si registró alguna entrega.
        tiene_entregas = (
            db.session.query(Entrega.id)
            .filter(Entrega.usuario_entrega_id == id_usuario)
            .first()
            is not None
        )

        tiene_operaciones = (
            tiene_pedidos or tiene_autorizaciones or tiene_entregas
        )

        # Si tiene operaciones, preservar sus registros históricos.
        if tiene_operaciones:
            exito, error = UsuarioService.cambiar_estado_bloqueo(
                id_usuario, False
            )

            if not exito:
                return False, None, error
            
            return (
                True,
                "desactivado",
                None,
            )

        # Intentar eliminar si no encontramos operaciones asociadas.

        try:
            db.session.delete(usuario)
            db.session.commit()
            return True, "eliminado", None

        except IntegrityError:
            # Si otra tabla tiene una FK que todavía no contemplamos.
            db.session.rollback()

            usuario = db.session.get(Usuario, id_usuario)

            if not usuario:
                return True, "eliminado", None

            # Si existen referencias no contempladas, conservar la cuenta.
            exito, error = UsuarioService.cambiar_estado_bloqueo(
                id_usuario, False
            )

            if not exito:
                return (
                    False,
                    None,
                    "No se pudo eliminar la cuenta porque tiene "
                    "referencias asociadas, y tampoco se pudo desactivar: "
                    + error,
                )

            return (
                True,
                "desactivado",
                None,
            )

        except Exception:
            db.session.rollback()
            return (
                False,
                None,
                "Ocurrió un error al intentar eliminar el usuario.",
            )