import pytest
from src.web import create_app
from src.core.database import db
from src.core.models.Usuario import Usuario
from src.core.models.Personal import Personal
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.TipoMenu import TipoMenu
from src.core.models.Sector import Sector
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
        assert user is not None
        return generar_token_acceso(user.id)


@pytest.fixture
def jefe_token_and_sector(app):
    with app.app_context():
        jefe = db.session.query(Usuario).filter(Usuario.email == "jefe.quirofano@hospital.com").first()
        assert jefe is not None
        token = generar_token_acceso(jefe.id)
        return token, jefe.sector_id


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_personnel_unauthenticated(client):
    """Acceso sin token debe retornar 401."""
    res = client.get("/api/personnel")
    assert res.status_code == 401
    assert res.json["error"]["code"] == 401


def test_personnel_types(client, admin_token):
    """GET /api/personnel-types debe retornar 200 y una lista con y sin barra."""
    res = client.get("/api/personnel-types", headers=auth_headers(admin_token))
    assert res.status_code == 200
    assert isinstance(res.json, list)

    res_slash = client.get("/api/personnel-types/", headers=auth_headers(admin_token))
    assert res_slash.status_code == 200
    assert isinstance(res_slash.json, list)


def test_get_all_personnel(client, admin_token):
    """GET /api/personnel con y sin barra debe retornar 200 y estructura paginada."""
    res = client.get("/api/personnel", headers=auth_headers(admin_token))
    assert res.status_code == 200
    data = res.json
    assert "items" in data
    assert "total" in data
    assert "page" in data
    assert "per_page" in data

    # Con barra final
    res_slash = client.get("/api/personnel/", headers=auth_headers(admin_token))
    assert res_slash.status_code == 200


def test_get_all_personnel_filters(client, admin_token):
    """Filtros de búsqueda (q, activo)."""
    res = client.get("/api/personnel?q=Test&activo=true", headers=auth_headers(admin_token))
    assert res.status_code == 200
    assert "items" in res.json


def test_get_all_personnel_invalid_pagination(client, admin_token):
    """Parámetros de paginación inválidos deben retornar 400."""
    res = client.get("/api/personnel?page=invalido", headers=auth_headers(admin_token))
    assert res.status_code == 400
    assert res.json["error"]["code"] == 400


def test_get_one_personnel_not_found(client, admin_token):
    """ID inexistente debe retornar 404."""
    res = client.get("/api/personnel/99999999", headers=auth_headers(admin_token))
    assert res.status_code == 404
    assert res.json["error"]["code"] == 404


def test_sectors_personnel_endpoint(client, admin_token, app):
    """GET /api/sectors/<id>/personnel debe retornar 200 con la lista de personal del sector."""
    with app.app_context():
        sector = db.session.query(Sector).first()
        assert sector is not None, "Debe existir al menos un sector"
        sector_id = sector.id

    res = client.get(f"/api/sectors/{sector_id}/personnel", headers=auth_headers(admin_token))
    assert res.status_code == 200
    assert isinstance(res.json, list)


def test_sectors_personnel_not_found(client, admin_token):
    """GET /api/sectors/<id>/personnel con sector inexistente debe retornar 404."""
    res = client.get("/api/sectors/99999999/personnel", headers=auth_headers(admin_token))
    assert res.status_code == 404
    assert res.json["error"]["code"] == 404


def test_crud_personnel_lifecycle(client, admin_token, app):
    """Ciclo completo: Crear personal, obtenerlo, actualizarlo y eliminarlo."""
    with app.app_context():
        tipo = db.session.query(TipoPersonal).filter(TipoPersonal.nombre == "Residente").first()
        if not tipo:
            tipo = db.session.query(TipoPersonal).first()
        assert tipo is not None
        tipo_id = tipo.id

        menu = db.session.query(TipoMenu).first()
        assert menu is not None, "Debe existir al menos un tipo de menú"
        menu_id = menu.id

    payload = {
        "nombre": "TestNombre",
        "apellido": "TestApellido",
        "dni": "99887766",
        "tipo_personal_id": tipo_id,
        "tipo_menu_id": menu_id,
        "activo": True
    }

    # 1. Crear
    res_create = client.post("/api/personnel", json=payload, headers=auth_headers(admin_token))
    assert res_create.status_code == 201
    created_id = res_create.json["personnel"]["id"]

    try:
        # 2. Consultar detalle
        res_get = client.get(f"/api/personnel/{created_id}", headers=auth_headers(admin_token))
        assert res_get.status_code == 200
        assert res_get.json["dni"] == "99887766"

        # 3. Actualizar
        update_payload = {"nombre": "TestNombreModificado"}
        res_update = client.put(f"/api/personnel/{created_id}", json=update_payload, headers=auth_headers(admin_token))
        assert res_update.status_code == 200
        assert res_update.json["personnel"]["nombre"] == "TestNombreModificado"

        # 4. Validar bad request en create con cuerpo no JSON
        res_bad = client.post(
            "/api/personnel",
            data="not a json",
            content_type="text/plain",
            headers=auth_headers(admin_token)
        )
        assert res_bad.status_code == 400

        # 5. Conflicto por DNI duplicado
        res_dup = client.post("/api/personnel", json=payload, headers=auth_headers(admin_token))
        assert res_dup.status_code == 409

    finally:
        # 6. Eliminar (limpieza)
        res_del = client.delete(f"/api/personnel/{created_id}", headers=auth_headers(admin_token))
        assert res_del.status_code == 200


def test_sector_comedor_permissions(client, comedor_token, admin_token, app):
    """Sector Comedor solo puede consultar (GET), pero NO crear, editar o eliminar (403)."""
    # 1. Listar permitido
    res_list = client.get("/api/personnel", headers=auth_headers(comedor_token))
    assert res_list.status_code == 200

    # 2. Crear prohibido (403)
    res_create = client.post("/api/personnel", json={"dni": "11111111"}, headers=auth_headers(comedor_token))
    assert res_create.status_code == 403

    # 3. Editar prohibido (403)
    res_update = client.put("/api/personnel/1", json={"nombre": "Nuevo"}, headers=auth_headers(comedor_token))
    assert res_update.status_code == 403

    # 4. Eliminar prohibido (403)
    res_delete = client.delete("/api/personnel/1", headers=auth_headers(comedor_token))
    assert res_delete.status_code == 403


def test_jefe_servicio_sector_rules(client, jefe_token_and_sector, admin_token, app):
    """Jefe de Servicio puede consultar personal de su sector, pero da 403 en sectores ajenos."""
    jefe_token, user_sector_id = jefe_token_and_sector
    assert user_sector_id is not None, "El jefe debe tener un sector asignado"

    with app.app_context():
        otro_sector = db.session.query(Sector).filter(Sector.id != user_sector_id).first()
        assert otro_sector is not None, "Debe existir otro sector"
        otro_sector_id = otro_sector.id

    # 1. Puede consultar su propio sector
    res_propio = client.get(f"/api/sectors/{user_sector_id}/personnel", headers=auth_headers(jefe_token))
    assert res_propio.status_code == 200

    # 2. Da 403 en sector ajeno
    res_ajeno = client.get(f"/api/sectors/{otro_sector_id}/personnel", headers=auth_headers(jefe_token))
    assert res_ajeno.status_code == 403


def test_jefe_cannot_modify_or_delete_residentes(client, jefe_token_and_sector, admin_token, app):
    """Un Jefe de Servicio no puede modificar ni dar de baja a un Residente (403)."""
    jefe_token, _ = jefe_token_and_sector

    with app.app_context():
        tipo_residente = db.session.query(TipoPersonal).filter(TipoPersonal.nombre == "Residente").first()
        menu = db.session.query(TipoMenu).first()

        residente = Personal(
            dni="88776655",
            nombre="Residente",
            apellido="Prueba",
            tipo_personal_id=tipo_residente.id,
            tipo_menu_id=menu.id,
            sector_id=None,
            activo=True
        )
        db.session.add(residente)
        db.session.commit()
        residente_id = residente.id

    try:
        # Jefe intenta modificar al residente -> 403
        res_update = client.put(f"/api/personnel/{residente_id}", json={"nombre": "IntentoModificar"}, headers=auth_headers(jefe_token))
        assert res_update.status_code == 403

        # Jefe intenta eliminar al residente -> 403
        res_del = client.delete(f"/api/personnel/{residente_id}", headers=auth_headers(jefe_token))
        assert res_del.status_code == 403

    finally:
        # Limpieza con admin
        client.delete(f"/api/personnel/{residente_id}", headers=auth_headers(admin_token))
