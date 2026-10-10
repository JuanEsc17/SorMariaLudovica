"""Controlador de la aplicación privada: Autenticación y Sesiones del Administrador."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from src.core.services.auth_service import AuthService

bp = Blueprint("admin_auth", __name__, url_prefix="/admin")


@bp.route("/login", methods=["GET", "POST"])
def login():
    """Formulario y procesamiento del inicio de sesión web para el Administrador."""
    # Si el usuario ya tiene sesión iniciada como Administrador, redirigir al módulo de usuarios/inicio
    if "user_id" in session and session.get("user_role") == "Administrador":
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
        if not usuario.rol or usuario.rol.nombre != "Administrador":
            flash("Acceso denegado. Solo usuarios con rol Administrador pueden acceder a este panel.", "danger")
            return render_template("auth/login.html", email=email)

        # Iniciar sesión guardando los datos en Flask-Session (servidor)
        session["user_id"] = usuario.id
        session["user_name"] = f"{usuario.nombre} {usuario.apellido}"
        session["user_role"] = usuario.rol.nombre

        flash(f"¡Bienvenido/a {usuario.nombre}!", "success")
        return redirect(url_for("usuarios.index"))

    return render_template("auth/login.html")


@bp.route("/logout", methods=["GET", "POST"])
def logout():
    """Cierra la sesión del usuario en la aplicación privada."""
    session.clear()
    flash("Ha cerrado sesión correctamente.", "info")
    return redirect(url_for("admin_auth.login"))