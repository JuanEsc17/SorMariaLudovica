import pytest
from src.web import create_app
from src.core.database import db
from src.core.models.Usuario import Usuario
from src.core.models.Sector import Sector
from src.core.models.Personal import Personal
from src.web.api.auth import generar_token_acceso


@pytest.fixture
def app():
    app = create_app("development")
    app.config["TESTING"] = True
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin_token(app):
    with app.app_context():
        admin = db.session.query(Usuario).filter(Usuario.email == "admin@hospital.com").first()
        assert admin is not None, "El usuario admin@hospital.com debe existir"
        return generar_token_acceso(admin.id)


@pytest.fixture
def comedor_token(app):
    with app.app_context():
        user = db.session.query(Usuario).filter(Usuario.email == "comedor@hospital.com").first()
        assert user is not None, "El usuario comedor@hospital.com debe existir"
        return generar_token_acceso(user.id)


@pytest.fixture
def jefe_token_and_sector(app):
    with app.app_context():
        jefe = db.session.query(Usuario).filter(Usuario.email == "jefe.quirofano@hospital.com").first()
        assert jefe is not None, "El usuario jefe.quirofano@hospital.com debe existir"
        token = generar_token_acceso(jefe.id)
        return token, jefe.sector_id


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


# ============================================================================
# 1. PRUEBAS DE AUTENTICACIÓN Y AUTORIZACIÓN (RBAC) EN /api/sectors
# ============================================================================

def test_sectors_unauthenticated(client):
    """Acceso a /api/sectors sin token JWT debe retornar 401."""
    res = client.get("/api/sectors")
    assert res.status_code == 401
    assert res.json["error"]["code"] == 401


def test_sectors_forbidden_for_jefe(client, jefe_token_and_sector):
    """Jefe de Servicio no posee el permiso sector_index, debe retornar 403."""
    jefe_token, _ = jefe_token_and_sector
    res = client.get("/api/sectors", headers=auth_headers(jefe_token))
    assert res.status_code == 403
    assert res.json["error"]["code"] == 403


def test_sectors_authorized_for_comedor(client, comedor_token):
    """Sector Comedor sí tiene permiso sector_index, debe retornar 200."""
    res = client.get("/api/sectors", headers=auth_headers(comedor_token))
    assert res.status_code == 200
    assert isinstance(res.json, list)


# ============================================================================
# 2. PRUEBAS DE LISTADO Y ORDENAMIENTO POR ID EN /api/sectors
# ============================================================================

def test_get_sectors_default_active_and_ordered_by_id(client, admin_token):
    """
    GET /api/sectors por defecto:
    - Retorna status 200 con o sin trailing slash.
    - Solo incluye sectores activos (activo == True).
    - La lista está estrictamente ordenada de forma ascendente por 'id'.
    - Cada sector incluye todos los campos obligatorios del esquema to_dict().
    """
    # Con y sin barra final
    for path in ("/api/sectors", "/api/sectors/"):
        res = client.get(path, headers=auth_headers(admin_token))
        assert res.status_code == 200, f"Falló en ruta {path}"
        sectores = res.json
        assert isinstance(sectores, list)
        assert len(sectores) > 0, "Debe existir al menos un sector activo"

        # Validar orden ascendente por ID
        ids = [s["id"] for s in sectores]
        assert ids == sorted(ids), f"Los sectores no están ordenados por ID: {ids}"

        # Validar que todos estén activos y schema correcto
        for sector in sectores:
            assert sector["activo"] is True
            assert "id" in sector
            assert "nombre" in sector
            assert "descripcion" in sector
            assert "fecha_creacion" in sector
            assert "fecha_modificacion" in sector


def test_get_sectors_status_todos_includes_inactives_and_ordered(client, admin_token, app):
    """
    GET /api/sectors?status=todos:
    - Incluye tanto sectores activos como inactivos.
    - Todos los elementos se devuelven ordenados ascendentemente por 'id'.
    """
    # Creamos temporalmente un sector inactivo
    with app.app_context():
        inactivo = Sector(
            nombre="Sector Inactivo Test",
            descripcion="Sector creado para prueba de status=todos",
            activo=False
        )
        db.session.add(inactivo)
        db.session.commit()
        inactivo_id = inactivo.id

    try:
        # Consulta por defecto: NO debe aparecer el inactivo
        res_default = client.get("/api/sectors", headers=auth_headers(admin_token))
        assert res_default.status_code == 200
        ids_default = [s["id"] for s in res_default.json]
        assert inactivo_id not in ids_default, "El sector inactivo no debería aparecer en el listado por defecto"

        # Consulta con status=todos: SÍ debe aparecer
        res_todos = client.get("/api/sectors?status=todos", headers=auth_headers(admin_token))
        assert res_todos.status_code == 200
        sectores_todos = res_todos.json
        assert isinstance(sectores_todos, list)

        ids_todos = [s["id"] for s in sectores_todos]
        assert inactivo_id in ids_todos, "El sector inactivo debe aparecer con status=todos"

        # Validar orden por ID con status=todos
        assert ids_todos == sorted(ids_todos), f"Con status=todos los sectores deben estar ordenados por id: {ids_todos}"

    finally:
        # Limpieza
        with app.app_context():
            sec_to_del = db.session.get(Sector, inactivo_id)
            if sec_to_del:
                db.session.delete(sec_to_del)
                db.session.commit()


# ============================================================================
# 3. PRUEBAS DE DETALLE /api/sectors/<id>
# ============================================================================

def test_get_sector_by_id_success(client, admin_token, app):
    """GET /api/sectors/<id> con ID existente retorna 200 y datos correctos."""
    with app.app_context():
        sector = db.session.query(Sector).filter(Sector.activo == True).first()
        assert sector is not None
        target_id = sector.id
        target_nombre = sector.nombre

    res = client.get(f"/api/sectors/{target_id}", headers=auth_headers(admin_token))
    assert res.status_code == 200
    data = res.json
    assert data["id"] == target_id
    assert data["nombre"] == target_nombre
    assert data["activo"] is True


def test_get_sector_by_id_unauthenticated(client):
    """GET /api/sectors/<id> sin token debe retornar 401."""
    res = client.get("/api/sectors/1")
    assert res.status_code == 401
    assert res.json["error"]["code"] == 401


def test_get_sector_by_id_forbidden_for_jefe(client, jefe_token_and_sector):
    """GET /api/sectors/<id> con Jefe de Servicio (sin sector_show) debe retornar 403."""
    jefe_token, _ = jefe_token_and_sector
    res = client.get("/api/sectors/1", headers=auth_headers(jefe_token))
    assert res.status_code == 403
    assert res.json["error"]["code"] == 403


def test_get_sector_by_id_not_found(client, admin_token):
    """GET /api/sectors/<id> con ID inexistente debe retornar 404."""
    res = client.get("/api/sectors/99999999", headers=auth_headers(admin_token))
    assert res.status_code == 404
    assert res.json["error"]["code"] == 404


def test_get_sector_by_id_invalid_id_zero(client, admin_token):
    """GET /api/sectors/0 debe retornar 400 por no ser un entero positivo."""
    res = client.get("/api/sectors/0", headers=auth_headers(admin_token))
    assert res.status_code == 400
    assert res.json["error"]["code"] == 400


# ============================================================================
# 4. PRUEBAS DE PERSONAL POR SECTOR: /api/sectors/<sector_id>/personnel
# ============================================================================

def test_sectors_personnel_endpoint_success(client, admin_token, app):
    """GET /api/sectors/<sector_id>/personnel con Admin debe retornar 200 y lista de personal."""
    with app.app_context():
        sector = db.session.query(Sector).filter(Sector.activo == True).first()
        assert sector is not None
        sector_id = sector.id

    res = client.get(f"/api/sectors/{sector_id}/personnel", headers=auth_headers(admin_token))
    assert res.status_code == 200
    assert isinstance(res.json, list)
    for p in res.json:
        assert p["sector_id"] == sector_id
        assert p["activo"] is True


def test_sectors_personnel_not_found(client, admin_token):
    """GET /api/sectors/<sector_id>/personnel para sector inexistente debe retornar 404."""
    res = client.get("/api/sectors/99999999/personnel", headers=auth_headers(admin_token))
    assert res.status_code == 404
    assert res.json["error"]["code"] == 404


def test_sectors_personnel_jefe_permissions_own_vs_other(client, jefe_token_and_sector, app):
    """
    Jefe de Servicio:
    - Puede consultar el personal de su propio sector (200).
    - Recibe 403 si intenta consultar el personal de otro sector.
    """
    jefe_token, own_sector_id = jefe_token_and_sector
    assert own_sector_id is not None

    with app.app_context():
        otro_sector = db.session.query(Sector).filter(Sector.id != own_sector_id, Sector.activo == True).first()
        assert otro_sector is not None
        other_sector_id = otro_sector.id

    # 1. Propio sector -> 200
    res_propio = client.get(f"/api/sectors/{own_sector_id}/personnel", headers=auth_headers(jefe_token))
    assert res_propio.status_code == 200
    assert isinstance(res_propio.json, list)

    # 2. Sector ajeno -> 403
    res_ajeno = client.get(f"/api/sectors/{other_sector_id}/personnel", headers=auth_headers(jefe_token))
    assert res_ajeno.status_code == 403
    assert res_ajeno.json["error"]["code"] == 403
