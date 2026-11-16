"""Controlador de la aplicación privada: ajustes del sistema."""
from flask import Blueprint, flash, redirect, render_template, request, url_for,current_app

from src.core.services.ajuste_service import MAX_ITEMS_POR_PAGINA, AjusteService
from src.web.decorators.auth import permission_required

bp = Blueprint("ajustes", __name__, url_prefix="/admin/ajustes")


@bp.get("/")
@permission_required("setting_index")
def index():
    """Muestra el formulario con los ajustes actuales"""
    return render_template(
        "ajustes/index.html",
        items=AjusteService.items_por_pagina(),
        mantenimiento=AjusteService.mantenimiento_activo(),
        mensaje=AjusteService.mensaje_mantenimiento(),
        max_items=MAX_ITEMS_POR_PAGINA,
        horario_corte=AjusteService.horario_corte(),
        horarios_comida=AjusteService.horarios_comida()
    )


@bp.post("/preferencias")
@permission_required("setting_update")
def actualizar_preferencias():
    """Guarda solo las preferencias de visualización."""
    ok, error = AjusteService.guardar_preferencias(request.form.get("items_por_pagina"))
    if ok:
        current_app.logger.info("Preferencias de visualización actualizadas correctamente.")
    else:
        current_app.logger.warning("Error al actualizar preferencias: %s", error)
    flash("Preferencias guardadas correctamente." if ok else error,"success" if ok else "danger")
    return redirect(url_for("ajustes.index"))


@bp.post("/mantenimiento")
@permission_required("setting_update")
def actualizar_mantenimiento():
    """Guarda solo la configuración de mantenimiento."""
    ok, error = AjusteService.guardar_mantenimiento(
        request.form.get("mantenimiento_activo") == "on",
        request.form.get("mensaje_mantenimiento"),
    )
    flash("Configuración de mantenimiento guardada." if ok else error,
            "success" if ok else "danger")
    return redirect(url_for("ajustes.index"))

@bp.post("/horarios")
@permission_required("setting_update")
def actualizar_horarios():
    """Guarda el horario de corte y las franjas horarias de cada comida."""
    ok_corte, err_corte = AjusteService.guardar_horario_corte(
        request.form.get("horario_corte")
    )
    if not ok_corte:
        flash(err_corte, "danger")
        return redirect(url_for("ajustes.index"))
    comidas = {
        c: {
            "inicio": request.form.get(f"{c}_inicio"),
            "fin": request.form.get(f"{c}_fin"),
        }
        for c in ("desayuno", "almuerzo", "merienda", "cena")
    }
    ok_comidas, err_comidas = AjusteService.guardar_horarios_comida(comidas)
    if ok_comidas:
        current_app.logger.info("Horarios de corte y comidas actualizados.")
    else:
        current_app.logger.warning("Error al actualizar horarios: %s", err_comidas)
    flash(
        "Horarios guardados correctamente." if ok_comidas else err_comidas,
        "success" if ok_comidas else "danger",
    )
    return redirect(url_for("ajustes.index"))