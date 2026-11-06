import pytest
from src.web import create_app
from src.core.database import db
from src.core.services.ajuste_service import AjusteService


@pytest.fixture
def app():
    app = create_app("development")
    app.config["TESTING"] = True
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


def test_get_configuration_sin_token(client, app):
    """GET /api/configuration debe ser público y devolver 200 sin autenticación."""
    res = client.get("/api/configuration/")
    assert res.status_code == 200
    data = res.get_json()

    assert "items_por_pagina" in data
    assert "horario_corte" in data
    assert "modo_mantenimiento" in data
    assert "horarios_comida" in data

    # Validar estructura de comidas
    horarios = data["horarios_comida"]
    for comida in ("desayuno", "almuerzo", "merienda", "cena"):
        assert comida in horarios
        assert "inicio" in horarios[comida]
        assert "fin" in horarios[comida]


def test_modo_mantenimiento_bloquea_api_pero_permite_configuracion(client, app):
    """En modo mantenimiento, /api/* responde 503, pero /api/configuration responde 200."""
    with app.app_context():
        # Guardar estado original
        estado_previo = AjusteService.mantenimiento_activo()
        mensaje_previo = AjusteService.mensaje_mantenimiento()

        try:
            # Activar modo mantenimiento
            AjusteService.guardar_mantenimiento(True, "Servidor en mantenimiento programado.")

            # /api/configuration debe seguir respondiendo 200
            res_config = client.get("/api/configuration/")
            assert res_config.status_code == 200
            data_config = res_config.get_json()
            assert data_config["modo_mantenimiento"] is True

            # Otro endpoint de API debe responder 503 con JSON estructurado
            res_api = client.get("/api/sectors/")
            assert res_api.status_code == 503
            data_error = res_api.get_json()
            assert "error" in data_error
            assert data_error["error"]["code"] == 503
            assert data_error["error"]["description"] == "Servidor en mantenimiento programado."

            # OPTIONS (preflight CORS) debe permitirse
            res_options = client.options("/api/sectors/")
            assert res_options.status_code in (200, 204)

        finally:
            # Restaurar estado previo
            AjusteService.guardar_mantenimiento(estado_previo, mensaje_previo)

