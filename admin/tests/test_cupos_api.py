"""Pruebas unitarias para PUT /api/quotas/{id} y validaciones de Cupos (Etapa 2)."""
from unittest.mock import MagicMock, patch
from datetime import datetime, timezone
import pytest
from flask import Flask
from src.core.models.Permiso import Permiso
from src.core.models.Cupo import Cupo
from src.core.models.Sector import Sector
from src.core.models.DetallePedido import TipoComidaEnum
from src.core.models.Usuario import Usuario
from src.core.models.Rol import Rol
from src.core.database import db
from src.web.api.cupos import bp as cupos_bp


@pytest.fixture
def mock_app():
    """Aplicación Flask mínima configurada para tests de cupos."""
    app = Flask(__name__)
    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "test-secret-key"
    app.register_blueprint(cupos_bp, url_prefix="/api/quotas")
    return app


@pytest.fixture
def client(mock_app):
    return mock_app.test_client()


@pytest.fixture
def mock_admin_user():
    """Usuario simulado con rol Servicio de Alimentacion y permisos de cupo."""
    permiso_update = MagicMock()
    permiso_update.name = "cupo_update"

    rol = MagicMock(spec=Rol)
    rol.nombre = "Servicio de Alimentacion"
    rol.permisos = [permiso_update]

    user = MagicMock(spec=Usuario)
    user.id = 1
    user.nombre = "Nutricionista"
    user.activo = True
    user.rol = rol
    user.tiene_permiso = lambda p: p == "cupo_update"
    return user


def test_put_quota_not_found(mock_app, client, mock_admin_user):
    """Debe responder 404 si el cupo a modificar no existe."""
    mock_session = MagicMock()
    mock_session.get.return_value = None

    with patch("src.web.decorators.auth.obtener_usuario_desde_peticion", return_value=mock_admin_user):
        with patch.object(db, "get_session", return_value=mock_session):
            res = client.put("/api/quotas/999", json={
                "sector_id": 1,
                "tipo_comida": "almuerzo",
                "cantidad": 15
            }, headers={"Authorization": "Bearer mock_token"})
            assert res.status_code == 404
            assert "no existe" in res.get_json()["error"]


def test_put_quota_invalid_quantity(mock_app, client, mock_admin_user):
    """Debe responder 400 si la cantidad no es un entero positivo mayor a cero."""
    with patch("src.web.decorators.auth.obtener_usuario_desde_peticion", return_value=mock_admin_user):
        res = client.put("/api/quotas/1", json={
            "sector_id": 1,
            "tipo_comida": "almuerzo",
            "cantidad": 0
        }, headers={"Authorization": "Bearer mock_token"})
        assert res.status_code == 400
        assert "mayor que cero" in res.get_json()["error"]


def test_put_quota_inactive_sector(mock_app, client, mock_admin_user):
    """Debe responder 400 si el sector está inactivo."""
    cupo_existente = Cupo(id=1, sector_id=1, tipo_comida=TipoComidaEnum.almuerzo, cantidad=10)
    sector_inactivo = Sector(id=1, nombre="Sector Inactivo", activo=False)

    mock_session = MagicMock()
    def fake_get(model, pk):
        if model is Cupo:
            return cupo_existente
        if model is Sector:
            return sector_inactivo
        return None
    mock_session.get.side_effect = fake_get

    with patch("src.web.decorators.auth.obtener_usuario_desde_peticion", return_value=mock_admin_user):
        with patch.object(db, "get_session", return_value=mock_session):
            res = client.put("/api/quotas/1", json={
                "sector_id": 1,
                "tipo_comida": "almuerzo",
                "cantidad": 20
            }, headers={"Authorization": "Bearer mock_token"})
            assert res.status_code == 400
            assert "sector inactivo" in res.get_json()["error"]


def test_put_quota_duplicate_conflict(mock_app, client, mock_admin_user):
    """Debe responder 409 si ya existe otro cupo para ese sector y tipo de comida."""
    cupo_a_modificar = Cupo(id=1, sector_id=1, tipo_comida=TipoComidaEnum.desayuno, cantidad=10)
    otro_cupo_duplicado = Cupo(id=2, sector_id=1, tipo_comida=TipoComidaEnum.almuerzo, cantidad=15)
    sector_activo = Sector(id=1, nombre="Cirugía", activo=True)

    mock_session = MagicMock()
    def fake_get(model, pk):
        if model is Cupo:
            return cupo_a_modificar
        if model is Sector:
            return sector_activo
        return None
    mock_session.get.side_effect = fake_get

    mock_query = MagicMock()
    mock_query.filter.return_value.first.return_value = otro_cupo_duplicado
    mock_session.query.return_value = mock_query

    with patch("src.web.decorators.auth.obtener_usuario_desde_peticion", return_value=mock_admin_user):
        with patch.object(db, "get_session", return_value=mock_session):
            res = client.put("/api/quotas/1", json={
                "sector_id": 1,
                "tipo_comida": "almuerzo",
                "cantidad": 25
            }, headers={"Authorization": "Bearer mock_token"})
            assert res.status_code == 409
            assert "Ya existe otro cupo" in res.get_json()["error"]


def test_put_quota_success(mock_app, client, mock_admin_user):
    """Debe responder 200 y actualizar el cupo exitosamente."""
    sector_activo = Sector(id=1, nombre="Cirugía", activo=True)
    cupo = Cupo(
        id=1,
        sector_id=1,
        tipo_comida=TipoComidaEnum.almuerzo,
        cantidad=10,
        fecha_creacion=datetime.now(timezone.utc),
        fecha_modificacion=datetime.now(timezone.utc)
    )
    cupo.sector = sector_activo

    mock_session = MagicMock()
    def fake_get(model, pk):
        if model is Cupo:
            return cupo
        if model is Sector:
            return sector_activo
        return None
    mock_session.get.side_effect = fake_get

    mock_query = MagicMock()
    mock_query.filter.return_value.first.return_value = None
    mock_session.query.return_value = mock_query

    with patch("src.web.decorators.auth.obtener_usuario_desde_peticion", return_value=mock_admin_user):
        with patch.object(db, "get_session", return_value=mock_session):
            res = client.put("/api/quotas/1", json={
                "sector_id": 1,
                "tipo_comida": "almuerzo",
                "cantidad": 30
            }, headers={"Authorization": "Bearer mock_token"})
            assert res.status_code == 200
            data = res.get_json()
            assert data["mensaje"] == "Cupo actualizado exitosamente."
            assert data["cupo"]["cantidad"] == 30
            assert data["cupo"]["tipo_comida"] == "almuerzo"
            assert mock_session.commit.called
