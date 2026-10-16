"""Controlador de la aplicación privada: módulo de usuarios."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from src.core.services.usuario_service import UsuarioService
from src.core.models.Rol import Rol
from src.core.models.Sector import Sector
from src.web.decorators.auth import permission_required
from src.core.services.ajuste_service import AjusteService
from src.core.database import db

# Blueprint para el módulo de usuarios dentro de la aplicación privada
bp = Blueprint("usuarios", __name__, url_prefix="/admin/usuarios")


@bp.route("/", methods=["GET"])
@permission_required("user_index")
def index():
    """
    Lista principal de usuarios con filtros combinados, paginación del lado del servidor
    y ordenamiento configurable.
    """
    # Lectura de parámetros de búsqueda y filtros desde la query string
    busqueda = request.args.get("busqueda", "").strip()
    email = request.args.get("email", "").strip()
    dni = request.args.get("dni", "").strip()
    
    activo_param = request.args.get("activo", "")
    activo = None
    if activo_param.lower() in ["true", "1", "si"]:
        activo = True
    elif activo_param.lower() in ["false", "0", "no"]:
        activo = False

    rol_id = request.args.get("rol_id", type=int)
    sector_id = request.args.get("sector_id", type=int)
    
    # Criterios de ordenamiento y paginación
    ordenar_por = request.args.get("ordenar_por", "fecha_creacion")
    sentido = request.args.get("sentido", "desc")
    pagina = request.args.get("page", 1, type=int)
    por_pagina = AjusteService.items_por_pagina()  # Requerimiento: máximo 25 registros por página

    # Consulta mediante el servicio
    usuarios, total_registros = UsuarioService.listar_usuarios_paginados(
        busqueda=busqueda,
        email=email,
        dni=dni,
        activo=activo,
        rol_id=rol_id,
        sector_id=sector_id,
        ordenar_por=ordenar_por,
        sentido=sentido,
        pagina=pagina,
        por_pagina=por_pagina
    )

    # Cálculo de total de páginas
    total_paginas = (total_registros + por_pagina - 1) // por_pagina

    # Datos auxiliares para los desplegables de filtros
    roles = db.session.query(Rol).all()
    sectores = db.session.query(Sector).filter(Sector.activo == True).all()

    return render_template(
        "usuarios/index.html",
        usuarios=usuarios,
        total_registros=total_registros,
        pagina=pagina,
        total_paginas=total_paginas,
        por_pagina=por_pagina,
        roles=roles,
        sectores=sectores,
        busqueda=busqueda,
        email=email,
        dni=dni,
        activo_param=activo_param,
        rol_id=rol_id,
        sector_id=sector_id,
        ordenar_por=ordenar_por,
        sentido=sentido
    )


@bp.route("/new", methods=["GET", "POST"])
@permission_required("user_new")
def new():
    """Formulario y acción para crear un nuevo usuario."""
    if request.method == "POST":
        datos = {
            "email": request.form.get("email"),
            "nombre": request.form.get("nombre"),
            "apellido": request.form.get("apellido"),
            "dni": request.form.get("dni"),
            "password": request.form.get("password"),
            "rol_id": request.form.get("rol_id", type=int),
            "sector_id": request.form.get("sector_id", type=int),
            "activo": request.form.get("activo") == "on" or request.form.get("activo") == "true"
        }

        usuario, error = UsuarioService.crear_usuario(datos)

        if error:
            flash(error, "danger")
            roles = db.session.query(Rol).all()
            sectores = db.session.query(Sector).filter(Sector.activo == True).all()
            return render_template("usuarios/new.html", roles=roles, sectores=sectores, datos=datos)

        flash(f"Usuario '{usuario.nombre} {usuario.apellido}' creado exitosamente.", "success")
        return redirect(url_for("usuarios.index"))

    roles = db.session.query(Rol).all()
    sectores = db.session.query(Sector).filter(Sector.activo == True).all()
    return render_template("usuarios/new.html", roles=roles, sectores=sectores, datos={})


@bp.route("/<int:id_usuario>/edit", methods=["GET", "POST"])
@permission_required("user_update")
def edit(id_usuario: int):
    """Formulario y acción para editar un usuario existente."""
    usuario = UsuarioService.obtener_por_id(id_usuario)
    if not usuario:
        flash("El usuario solicitado no existe.", "warning")
        return redirect(url_for("usuarios.index"))

    if request.method == "POST":
        datos = {
            "email": request.form.get("email"),
            "nombre": request.form.get("nombre"),
            "apellido": request.form.get("apellido"),
            "dni": request.form.get("dni"),
            "password": request.form.get("password"),
            "rol_id": request.form.get("rol_id", type=int),
            "sector_id": request.form.get("sector_id", type=int),
            "activo": request.form.get("activo") == "on" or request.form.get("activo") == "true"
        }

        usuario_actualizado, error = UsuarioService.actualizar_usuario(id_usuario, datos)

        if error:
            flash(error, "danger")
            roles = db.session.query(Rol).all()
            sectores = db.session.query(Sector).filter(Sector.activo == True).all()
            return render_template("usuarios/edit.html", usuario=usuario, roles=roles, sectores=sectores)

        flash(f"Usuario '{usuario_actualizado.nombre} {usuario_actualizado.apellido}' actualizado exitosamente.", "success")
        return redirect(url_for("usuarios.index"))

    roles = db.session.query(Rol).all()
    sectores = db.session.query(Sector).filter(Sector.activo == True).all()
    return render_template("usuarios/edit.html", usuario=usuario, roles=roles, sectores=sectores)


@bp.route("/<int:id_usuario>/toggle_block", methods=["POST"])
@permission_required("user_block")
def toggle_block(id_usuario: int):
    """Acción rápida para bloquear o desbloquear la cuenta de un usuario."""
    usuario = UsuarioService.obtener_por_id(id_usuario)
    if not usuario:
        flash("Usuario no encontrado.", "warning")
        return redirect(url_for("usuarios.index"))

    nuevo_estado = not usuario.activo
    exito, error = UsuarioService.cambiar_estado_bloqueo(id_usuario, nuevo_estado)

    if error:
        flash(error, "danger")
    else:
        estado_str = "desbloqueado" if nuevo_estado else "bloqueado"
        flash(f"El usuario '{usuario.nombre} {usuario.apellido}' ha sido {estado_str}.", "success")

    return redirect(url_for("usuarios.index"))

@bp.route("/<int:id_usuario>/delete", methods=["POST"])
@permission_required("user_destroy")
def delete(id_usuario: int):
    """Elimina al usuario si no tiene operaciones o lo desactiva si tiene historial."""

    # Evitar que el usuario elimine su propia cuenta.
    usuario_actual_id = session.get("user_id")

    if usuario_actual_id is not None and str(usuario_actual_id) == str(id_usuario):
        flash("No podés eliminar tu propia cuenta.", "danger")
        return redirect(url_for("usuarios.index"))

    usuario = UsuarioService.obtener_por_id(id_usuario)

    if not usuario:
        flash("El usuario no existe.", "warning")
        return redirect(url_for("usuarios.index"))

    nombre_completo = f"{usuario.nombre} {usuario.apellido}"

    exito, accion, error = UsuarioService.eliminar_o_desactivar(id_usuario)

    if not exito:
        flash(error or "No se pudo procesar la solicitud.", "danger")

    elif accion == "eliminado":
        flash(
            f"El usuario '{nombre_completo}' fue eliminado correctamente.",
            "success",
        )

    elif accion == "desactivado":
        flash(
            f"El usuario '{nombre_completo}' tiene operaciones asociadas. "
            "Por eso, no se eliminó: su cuenta fue desactivada para "
            "conservar el historial.",
            "warning",
        )

    return redirect(url_for("usuarios.index"))
