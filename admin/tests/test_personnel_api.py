from datetime import date
import pytest
from src.web import create_app
from src.core.database import db
from src.core.models.Usuario import Usuario
from src.core.models.Personal import Personal
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.TipoMenu import TipoMenu
from src.core.models.Sector import Sector
from src.core.models.Pedido import Pedido, PeriodicidadEnum, EstadoPedidoEnum
from src.core.models.DetallePedido import (
    DetallePedido,
    TipoComidaEnum,
    EstadoAutorizacionEnum,
    CondicionEnum
)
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
# 1. AUTENTICACIÓN
# ============================================================================

def test_personnel_unauthenticated(client):
    """Acceso sin token a /api/personnel debe retornar 401."""
    res = client.get("/api/personnel")
    assert res.status_code == 401
    assert res.json["error"]["code"] == 401


def test_personnel_invalid_token(client):
    """Acceso con token inválido debe retornar 401."""
    res = client.get("/api/personnel", headers={"Authorization": "Bearer token_falso_invalido"})
    assert res.status_code == 401
    assert res.json["error"]["code"] == 401


# ============================================================================
# 2. CATÁLOGO DE TIPOS DE PERSONAL
# ============================================================================

def test_personnel_types(client, admin_token):
    """GET /api/personnel-types debe retornar 200 y una lista con y sin barra."""
    res = client.get("/api/personnel-types", headers=auth_headers(admin_token))
    assert res.status_code == 200
    assert isinstance(res.json, list)
    assert len(res.json) > 0

    res_slash = client.get("/api/personnel-types/", headers=auth_headers(admin_token))
    assert res_slash.status_code == 200
    assert isinstance(res_slash.json, list)


# ============================================================================
# 3. LISTADO, PAGINACIÓN, FILTROS Y ORDENAMIENTO (GET /api/personnel)
# ============================================================================

def test_get_all_personnel_structure_and_pagination(client, admin_token):
    """GET /api/personnel retorna estructura paginada y respeta per_page."""
    # 1. Paginación normal
    res = client.get("/api/personnel?page=1&per_page=2", headers=auth_headers(admin_token))
    assert res.status_code == 200
    data = res.json
    assert "items" in data
    assert "total" in data
    assert data["page"] == 1
    assert data["per_page"] == 2
    assert len(data["items"]) <= 2

    # 2. Con barra final
    res_slash = client.get("/api/personnel/", headers=auth_headers(admin_token))
    assert res_slash.status_code == 200

    # 3. Parámetro de página inválido -> 400
    res_bad_page = client.get("/api/personnel?page=invalido", headers=auth_headers(admin_token))
    assert res_bad_page.status_code == 400
    assert res_bad_page.json["error"]["code"] == 400

    # 4. Parámetro de per_page inválido -> 400
    res_bad_per_page = client.get("/api/personnel?per_page=invalido", headers=auth_headers(admin_token))
    assert res_bad_per_page.status_code == 400
    assert res_bad_per_page.json["error"]["code"] == 400


def test_get_all_personnel_filters(client, admin_token, app):
    """Filtros de búsqueda: sector_id, tipo_personal_id, activo y q."""
    with app.app_context():
        sector = db.session.query(Sector).filter(Sector.activo == True).first()
        tipo = db.session.query(TipoPersonal).first()
        assert sector is not None and tipo is not None
        sec_id = sector.id
        tip_id = tipo.id

    # Filtro sector_id
    res_sec = client.get(f"/api/personnel?sector_id={sec_id}", headers=auth_headers(admin_token))
    assert res_sec.status_code == 200
    for p in res_sec.json["items"]:
        assert p["sector_id"] == sec_id

    # Filtro tipo_personal_id
    res_tip = client.get(f"/api/personnel?tipo_personal_id={tip_id}", headers=auth_headers(admin_token))
    assert res_tip.status_code == 200
    for p in res_tip.json["items"]:
        assert p["tipo_personal_id"] == tip_id

    # Filtro activo
    res_act = client.get("/api/personnel?activo=true", headers=auth_headers(admin_token))
    assert res_act.status_code == 200
    for p in res_act.json["items"]:
        assert p["activo"] is True


def test_get_all_personnel_sorting(client, admin_token):
    """Ordenamiento por apellido, nombre y dni en orden asc y desc."""
    for campo in ["apellido", "nombre", "dni"]:
        res_asc = client.get(f"/api/personnel?order_by={campo}&order_dir=asc", headers=auth_headers(admin_token))
        assert res_asc.status_code == 200
        items_asc = res_asc.json["items"]

        res_desc = client.get(f"/api/personnel?order_by={campo}&order_dir=desc", headers=auth_headers(admin_token))
        assert res_desc.status_code == 200
        items_desc = res_desc.json["items"]

        if len(items_asc) > 1 and len(items_desc) > 1:
            valores_asc = [str(i[campo]).lower() for i in items_asc]
            assert valores_asc == sorted(valores_asc)


# ============================================================================
# 4. CONSULTA DE DETALLE (GET /api/personnel/<id>)
# ============================================================================

def test_get_one_personnel_not_found(client, admin_token):
    """GET /api/personnel/<id> con ID inexistente debe retornar 404."""
    res = client.get("/api/personnel/99999999", headers=auth_headers(admin_token))
    assert res.status_code == 404
    assert res.json["error"]["code"] == 404


def test_get_one_personnel_success(client, admin_token, app):
    """GET /api/personnel/<id> con ID existente retorna 200 y el schema completo."""
    with app.app_context():
        p = db.session.query(Personal).first()
        assert p is not None
        p_id = p.id
        p_dni = p.dni

    res = client.get(f"/api/personnel/{p_id}", headers=auth_headers(admin_token))
    assert res.status_code == 200
    data = res.json
    assert data["id"] == p_id
    assert data["dni"] == p_dni
    assert "nombre" in data
    assert "apellido" in data
    assert "activo" in data


# ============================================================================
# 5. VALIDACIONES EN ALTA (POST /api/personnel)
# ============================================================================

def test_post_personnel_validations(client, admin_token, app):
    """Validaciones de entrada para el alta de personal."""
    with app.app_context():
        tipo_fijo = db.session.query(TipoPersonal).filter(TipoPersonal.nombre.ilike("%fijo%")).first()
        menu = db.session.query(TipoMenu).first()
        assert tipo_fijo is not None and menu is not None
        tipo_fijo_id = tipo_fijo.id
        menu_id = menu.id

    # 1. No JSON
    res_no_json = client.post("/api/personnel", data="bad", content_type="text/plain", headers=auth_headers(admin_token))
    assert res_no_json.status_code == 400

    # 2. DNI no numérico
    res_bad_dni = client.post("/api/personnel", json={
        "nombre": "Test", "apellido": "BadDNI", "dni": "ABC1234",
        "tipo_personal_id": tipo_fijo_id, "tipo_menu_id": menu_id
    }, headers=auth_headers(admin_token))
    assert res_bad_dni.status_code == 400
    details_bad_dni = res_bad_dni.json.get("error", {}).get("details", [])
    assert any("El DNI debe contener únicamente números" in str(d) for d in details_bad_dni)

    # 3. Campos requeridos faltantes (sin nombre ni apellido)
    res_missing = client.post("/api/personnel", json={"dni": "12345678"}, headers=auth_headers(admin_token))
    assert res_missing.status_code == 400

    # 4. Personal Fijo sin sector asignado -> 400
    res_fijo_no_sector = client.post("/api/personnel", json={
        "nombre": "Test", "apellido": "SinSector", "dni": "77112233",
        "tipo_personal_id": tipo_fijo_id, "tipo_menu_id": menu_id,
        "sector_id": None
    }, headers=auth_headers(admin_token))
    assert res_fijo_no_sector.status_code == 400
    details_fijo = res_fijo_no_sector.json.get("error", {}).get("details", [])
    assert any("Fijo" in str(d) for d in details_fijo)


def test_post_personnel_residente_without_sector_success(client, admin_token, app):
    """Personal de tipo Residente no requiere sector y se crea con sector_id null."""
    with app.app_context():
        tipo_res = db.session.query(TipoPersonal).filter(TipoPersonal.nombre == "Residente").first()
        menu = db.session.query(TipoMenu).first()
        assert tipo_res is not None and menu is not None
        tipo_res_id = tipo_res.id
        menu_id = menu.id

    payload = {
        "nombre": "ResidenteTest",
        "apellido": "SinSector",
        "dni": "55667788",
        "tipo_personal_id": tipo_res_id,
        "tipo_menu_id": menu_id,
        "sector_id": None
    }

    res = client.post("/api/personnel", json=payload, headers=auth_headers(admin_token))
    assert res.status_code == 201
    created_id = res.json["personnel"]["id"]
    assert res.json["personnel"]["sector_id"] is None

    # Limpieza
    client.delete(f"/api/personnel/{created_id}", headers=auth_headers(admin_token))


# ============================================================================
# 6. CICLO CRUD Y MODIFICACIÓN (PUT /api/personnel/<id>)
# ============================================================================

def test_crud_personnel_lifecycle(client, admin_token, app):
    """Ciclo completo: Crear personal, consultar, actualizar y validar unicidad de DNI."""
    with app.app_context():
        tipo = db.session.query(TipoPersonal).filter(TipoPersonal.nombre.ilike("%fijo%")).first()
        sector = db.session.query(Sector).filter(Sector.activo == True).first()
        menu = db.session.query(TipoMenu).first()
        assert tipo and sector and menu
        tipo_id = tipo.id
        sector_id = sector.id
        menu_id = menu.id

    payload = {
        "nombre": "Pedro",
        "apellido": "Gomez",
        "dni": "44332211",
        "tipo_personal_id": tipo_id,
        "sector_id": sector_id,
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
        assert res_get.json["dni"] == "44332211"

        # 3. Actualizar datos
        res_update = client.put(f"/api/personnel/{created_id}", json={"nombre": "PedroModificado"}, headers=auth_headers(admin_token))
        assert res_update.status_code == 200
        assert res_update.json["personnel"]["nombre"] == "PedroModificado"

        # 4. Conflicto por DNI duplicado al intentar crear otro con el mismo DNI
        res_dup = client.post("/api/personnel", json=payload, headers=auth_headers(admin_token))
        assert res_dup.status_code == 409

        # 5. PUT con body no JSON -> 400
        res_bad_put = client.put(f"/api/personnel/{created_id}", data="bad", content_type="text/plain", headers=auth_headers(admin_token))
        assert res_bad_put.status_code == 400

        # 6. PUT en id inexistente -> 404
        res_not_found_put = client.put("/api/personnel/99999999", json={"nombre": "X"}, headers=auth_headers(admin_token))
        assert res_not_found_put.status_code == 404

    finally:
        # Limpieza
        client.delete(f"/api/personnel/{created_id}", headers=auth_headers(admin_token))


def test_put_personnel_transition_to_residente_clears_sector(client, admin_token, app):
    """Al cambiar el tipo de personal a 'Residente', se desvincula automáticamente el sector (sector_id = None)."""
    with app.app_context():
        tipo_fijo = db.session.query(TipoPersonal).filter(TipoPersonal.nombre.ilike("%fijo%")).first()
        tipo_res = db.session.query(TipoPersonal).filter(TipoPersonal.nombre == "Residente").first()
        sector = db.session.query(Sector).filter(Sector.activo == True).first()
        menu = db.session.query(TipoMenu).first()
        assert tipo_fijo and tipo_res and sector and menu
        tipo_fijo_id = tipo_fijo.id
        tipo_res_id = tipo_res.id
        sector_id = sector.id
        menu_id = menu.id

    # Crear Fijo con sector
    payload = {
        "nombre": "Carlos",
        "apellido": "Transicion",
        "dni": "33221100",
        "tipo_personal_id": tipo_fijo_id,
        "sector_id": sector_id,
        "tipo_menu_id": menu_id
    }
    res_crear = client.post("/api/personnel", json=payload, headers=auth_headers(admin_token))
    assert res_crear.status_code == 201
    p_id = res_crear.json["personnel"]["id"]
    assert res_crear.json["personnel"]["sector_id"] == sector_id

    try:
        # Transición a Residente
        res_put = client.put(f"/api/personnel/{p_id}", json={"tipo_personal_id": tipo_res_id}, headers=auth_headers(admin_token))
        assert res_put.status_code == 200
        assert res_put.json["personnel"]["sector_id"] is None
        assert res_put.json["personnel"]["tipo_personal_id"] == tipo_res_id
    finally:
        client.delete(f"/api/personnel/{p_id}", headers=auth_headers(admin_token))


# ============================================================================
# 7. BAJA FÍSICA VS BAJA LÓGICA (DELETE /api/personnel/<id>)
# ============================================================================

def test_delete_personnel_physical_when_no_history(client, admin_token, app):
    """Personal sin historial de pedidos ni entregas se elimina físicamente de la base de datos."""
    with app.app_context():
        tipo = db.session.query(TipoPersonal).first()
        menu = db.session.query(TipoMenu).first()
        p = Personal(
            nombre="BajaFisica",
            apellido="Prueba",
            dni="12998877",
            tipo_personal_id=tipo.id,
            tipo_menu_id=menu.id,
            activo=True
        )
        db.session.add(p)
        db.session.commit()
        p_id = p.id

    res_del = client.delete(f"/api/personnel/{p_id}", headers=auth_headers(admin_token))
    assert res_del.status_code == 200
    assert "físicamente" in res_del.json["message"]

    # Verificamos que ya NO existe en la base de datos
    with app.app_context():
        assert db.session.get(Personal, p_id) is None


def test_delete_personnel_logical_when_has_history(client, admin_token, app):
    """Personal con historial (ej. detalle de pedido) pasa a baja lógica (activo=False) en vez de ser borrado."""
    with app.app_context():
        tipo = db.session.query(TipoPersonal).first()
        menu = db.session.query(TipoMenu).first()
        sector = db.session.query(Sector).filter(Sector.activo == True).first()
        admin_user = db.session.query(Usuario).filter(Usuario.email == "admin@hospital.com").first()

        # 1. Crear persona
        p = Personal(
            nombre="BajaLogica",
            apellido="PruebaHistorial",
            dni="12998866",
            tipo_personal_id=tipo.id,
            sector_id=sector.id,
            tipo_menu_id=menu.id,
            activo=True
        )
        db.session.add(p)
        db.session.flush()
        p_id = p.id

        # 2. Crear cabecera de pedido
        pedido = Pedido(
            sector_id=sector.id,
            usuario_creador_id=admin_user.id,
            periodicidad=PeriodicidadEnum.diaria,
            fecha_desde=date(2026, 5, 1),
            fecha_hasta=date(2026, 5, 1),
            estado=EstadoPedidoEnum.confirmado
        )
        db.session.add(pedido)
        db.session.flush()
        pedido_id = pedido.id

        # 3. Crear detalle asociado a la persona
        detalle = DetallePedido(
            pedido_id=pedido.id,
            personal_id=p.id,
            sector_id=sector.id,
            fecha=date(2026, 5, 1),
            tipo_comida=TipoComidaEnum.almuerzo,
            tipo_menu_id=menu.id,
            condicion=CondicionEnum.regular,
            estado_autorizacion=EstadoAutorizacionEnum.pendiente
        )
        db.session.add(detalle)
        db.session.commit()
        detalle_id = detalle.id

    try:
        # 4. Ejecutar DELETE via API
        res_del = client.delete(f"/api/personnel/{p_id}", headers=auth_headers(admin_token))
        assert res_del.status_code == 200
        assert "inactiva" in res_del.json["message"]

        # 5. Comprobar que permanece en la base de datos pero con activo = False
        with app.app_context():
            p_en_db = db.session.get(Personal, p_id)
            assert p_en_db is not None, "El registro no debe haber sido borrado físicamente"
            assert p_en_db.activo is False, "El estado debe haber cambiado a inactivo (activo=False)"

    finally:
        # Limpieza de los registros de prueba
        with app.app_context():
            det = db.session.get(DetallePedido, detalle_id)
            if det:
                db.session.delete(det)
            ped = db.session.get(Pedido, pedido_id)
            if ped:
                db.session.delete(ped)
            per = db.session.get(Personal, p_id)
            if per:
                db.session.delete(per)
            db.session.commit()


# ============================================================================
# 8. PERMISOS POR ROL: SECTOR COMEDOR Y JEFE DE SERVICIO
# ============================================================================

def test_sector_comedor_permissions(client, comedor_token):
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


def test_jefe_servicio_scope_and_restrictions(client, jefe_token_and_sector, admin_token, app):
    """
    Jefe de Servicio:
    - En GET /api/personnel: solo ve personal de su sector o residentes (nunca de sectores ajenos).
    - En GET /api/personnel/<id>: si pertenece a otro sector (y no es residente) -> 403.
    - No puede modificar ni eliminar Residentes (403).
    """
    jefe_token, user_sector_id = jefe_token_and_sector
    assert user_sector_id is not None

    with app.app_context():
        otro_sector = db.session.query(Sector).filter(Sector.id != user_sector_id, Sector.activo == True).first()
        tipo_fijo = db.session.query(TipoPersonal).filter(TipoPersonal.nombre.ilike("%fijo%")).first()
        tipo_residente = db.session.query(TipoPersonal).filter(TipoPersonal.nombre == "Residente").first()
        menu = db.session.query(TipoMenu).first()
        assert otro_sector and tipo_fijo and tipo_residente and menu

        # Crear personal en otro sector
        persona_otro_sector = Personal(
            dni="77889900",
            nombre="Ajeno",
            apellido="Sector",
            tipo_personal_id=tipo_fijo.id,
            sector_id=otro_sector.id,
            tipo_menu_id=menu.id,
            activo=True
        )
        # Crear residente
        residente = Personal(
            dni="88776655",
            nombre="Residente",
            apellido="Prueba",
            tipo_personal_id=tipo_residente.id,
            tipo_menu_id=menu.id,
            sector_id=None,
            activo=True
        )
        db.session.add_all([persona_otro_sector, residente])
        db.session.commit()
        otro_id = persona_otro_sector.id
        residente_id = residente.id

    try:
        # 1. En listado general, el Jefe NO debe ver a la persona de otro sector
        res_list = client.get("/api/personnel", headers=auth_headers(jefe_token))
        assert res_list.status_code == 200
        ids_visibles = [item["id"] for item in res_list.json["items"]]
        assert otro_id not in ids_visibles, "Jefe de Servicio no debería ver personal de otro sector en el listado"
        assert residente_id in ids_visibles, "Jefe de Servicio debe poder ver a los residentes"

        # 2. Intento de GET detalle de persona ajena -> 403
        res_get_ajeno = client.get(f"/api/personnel/{otro_id}", headers=auth_headers(jefe_token))
        assert res_get_ajeno.status_code == 403

        # 3. GET detalle de residente -> 200
        res_get_res = client.get(f"/api/personnel/{residente_id}", headers=auth_headers(jefe_token))
        assert res_get_res.status_code == 200

        # 4. Jefe intenta modificar al residente -> 403
        res_update = client.put(f"/api/personnel/{residente_id}", json={"nombre": "Modificado"}, headers=auth_headers(jefe_token))
        assert res_update.status_code == 403

        # 5. Jefe intenta eliminar al residente -> 403
        res_del = client.delete(f"/api/personnel/{residente_id}", headers=auth_headers(jefe_token))
        assert res_del.status_code == 403

    finally:
        # Limpieza
        client.delete(f"/api/personnel/{otro_id}", headers=auth_headers(admin_token))
        client.delete(f"/api/personnel/{residente_id}", headers=auth_headers(admin_token))
