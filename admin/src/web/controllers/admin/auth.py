"""Controlador de la aplicación privada: Autenticación y Sesiones del Administrador."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from src.core.services.auth_service import AuthService
from src.web.decorators.auth import get_current_user

bp = Blueprint("admin_auth", __name__, url_prefix="/admin")


@bp.route("/login", methods=["GET", "POST"])
def login():
    """Formulario y procesamiento del inicio de sesión web para el Administrador."""
    # Si el usuario ya tiene sesión iniciada y permiso  redirigir al módulo de usuarios/inicio
    usuario_actual = get_current_user()
    if usuario_actual and usuario_actual.activo and usuario_actual.tiene_permiso("user_index"):
        return redirect(url_for("usuarios.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        # Validar credenciales usando la capa de servicios
        usuario, error = AuthService.authenticate_user(email, password)

        if error:
            flash(error, "danger")
            return render_template("auth/login.html", email=email)

        # Regla de Negocio: Verificar que tenga rol Administrador para entrar a la app privada
        if not usuario.tiene_permiso("user_index"):
            flash("Acceso denegado. Solo usuarios con rol Administrador pueden acceder a este panel.", "danger")
            return render_template("auth/login.html", email=email)

        session.clear() #evita la fijacion de sesion 
        # Iniciar sesión guardando los datos en Flask-Session (servidor)
        session["user_id"] = usuario.id
        session["user_name"] = f"{usuario.nombre} {usuario.apellido}"
        session["user_role"] = usuario.rol.nombre

        flash(f"¡Bienvenido/a {usuario.nombre}!", "success")
        return redirect(url_for("usuarios.index"))

    return render_template("auth/login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    """Cierra la sesión del usuario en la aplicación privada."""
    session.clear()
    flash("Ha cerrado sesión correctamente.", "info")
    return redirect(url_for("admin_auth.login"))