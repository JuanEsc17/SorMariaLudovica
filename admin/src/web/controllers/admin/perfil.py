"""Blueprint del perfil del usuario autenticado."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from src.core.database import db                 
from src.web.decorators.auth import login_required ,get_current_user

bp = Blueprint("perfil", __name__, url_prefix="/perfil")


@bp.get("/")
@login_required
def ver():
    """Muestra los datos del usuario autenticado."""
    return render_template("perfil.html", usuario=get_current_user())


@bp.post("/password")
@login_required
def cambiar_password():
    """Cambia la contraseña del usuario autenticado."""
    usuario = get_current_user()
    actual = request.form.get("password_actual", "")
    nueva = request.form.get("password_nueva", "")
    confirmar = request.form.get("password_confirmar", "")

    if not check_password_hash(usuario.password, actual):
        flash("La contraseña actual es incorrecta.", "error")
    elif len(nueva) < 8:
        flash("La nueva contraseña debe tener al menos 8 caracteres.", "error")
    elif nueva != confirmar:
        flash("La confirmación no coincide con la nueva contraseña.", "error")
    else:
        usuario.password = generate_password_hash(nueva)
        db.session.commit()
        flash("Contraseña actualizada correctamente.", "success")

    return redirect(url_for("perfil.ver"))