"""Pruebas para el filtro `estado` y la exportación consolidada en resúmenes."""
import csv
import io
from datetime import date, timedelta
import pytest

from src.core.database import db
from src.core.models.Usuario import Usuario
from src.web import create_app
from src.web.api.auth import generar_token_acceso


@pytest.fixture
def client():
    app = create_app("development")
    app.config["TESTING"] = True
    return app.test_client()


@pytest.fixture
def alim_headers(client):
    with client.application.app_context():
        alim = db.session.query(Usuario).filter(Usuario.email == "alimentacion@hospital.com").first()
        assert alim is not None
        return {"Authorization": f"Bearer {generar_token_acceso(alim.id)}"}


def test_summaries_filtro_estado_valido(client, alim_headers):
    hoy = date.today()
    desde = (hoy - timedelta(days=44)).isoformat()
    hasta = hoy.isoformat()
    base_qs = f"fecha_desde={desde}&fecha_hasta={hasta}"

    total_resp = client.get(f"/api/summaries/authorizations?{base_qs}", headers=alim_headers)
    assert total_resp.status_code == 200
    total_pedidas = total_resp.get_json()["total_pedidas"]

    suma_por_estado = 0
    for estado in ("confirmado", "autorizado", "rechazado"):
        resp = client.get(
            f"/api/summaries/authorizations?{base_qs}&estado={estado}",
            headers=alim_headers,
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["filtros"]["estado"] == estado
        suma_por_estado += data["total_pedidas"]
        if estado != "autorizado":
            assert data["total_autorizadas"] == 0

    assert suma_por_estado == total_pedidas


def test_summaries_filtro_estado_invalido(client, alim_headers):
    resp = client.get(
        "/api/summaries/authorizations?estado=cualquiera",
        headers=alim_headers,
    )
    assert resp.status_code == 400
    assert "estado" in resp.get_json()["error"]["details"]


def test_summaries_consolidado_json_y_csv(client, alim_headers):
    hoy = date.today()
    desde = (hoy - timedelta(days=6)).isoformat()
    hasta = hoy.isoformat()
    qs = f"fecha_desde={desde}&fecha_hasta={hasta}&agrupar_por=sector"

    json_resp = client.get(f"/api/summaries/consolidated?{qs}", headers=alim_headers)
    assert json_resp.status_code == 200
    payload = json_resp.get_json()
    assert payload["grupos"]

    csv_resp = client.get(f"/api/summaries/consolidated?{qs}&formato=csv", headers=alim_headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.content_type

    filas = list(csv.reader(io.StringIO(csv_resp.data.decode("utf-8-sig"))))
    assert filas[0] == [
        "Grupo",
        "Pedidas",
        "Autorizadas",
        "No Autorizadas / Pend.",
        "Entregadas",
        "No Retiradas",
    ]
    g0 = payload["grupos"][0]
    assert filas[1] == [
        g0["grupo"]["nombre"],
        str(g0["pedidas"]),
        str(g0["autorizadas"]),
        str(g0["no_autorizadas"]),
        str(g0["entregadas"]),
        str(g0["no_retiradas"]),
    ]
    assert filas[-1] == [
        "Total general",
        str(payload["total_pedidas"]),
        str(payload["total_autorizadas"]),
        str(payload["diferencia_autorizacion"]),
        str(payload["total_entregadas"]),
        str(payload["diferencia_entrega"]),
    ]


def test_summaries_consolidado_csv_requiere_fechas_y_rol(client, alim_headers):
    sin_fechas = client.get("/api/summaries/consolidated?formato=csv", headers=alim_headers)
    assert sin_fechas.status_code == 400

    with client.application.app_context():
        jefe = db.session.query(Usuario).filter(Usuario.email == "jefe.quirofano@hospital.com").first()
        jefe_headers = {"Authorization": f"Bearer {generar_token_acceso(jefe.id)}"}
    prohibido = client.get("/api/summaries/consolidated", headers=jefe_headers)
    assert prohibido.status_code == 403
