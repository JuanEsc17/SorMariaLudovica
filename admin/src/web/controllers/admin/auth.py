from flask import Blueprint, redirect, url_for, session
#Todo lo necesario para login ,logout,perfil de usuarios del panel de administración
bp = Blueprint("auth", __name__, url_prefix="/admin")


@bp.get("/perfil")
def perfil():
    return "Perfil (pendiente)"


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.perfil"))