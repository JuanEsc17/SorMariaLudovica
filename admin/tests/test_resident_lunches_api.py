"""Pruebas para el endpoint POST /api/resident-lunches."""
from datetime import date, timedelta
import pytest

from src.core.database import db
from src.core.models.DetallePedido import DetallePedido, TipoComidaEnum, CondicionEnum, EstadoAutorizacionEnum
from src.core.models.Pedido import Pedido, PeriodicidadEnum, EstadoPedidoEnum
from src.core.models.Personal import Personal
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.TipoMenu import TipoMenu
from src.core.models.Sector import Sector
from src.core.models.Usuario import Usuario
from src.core.models.RegistroOperacion import RegistroOperacion
from src.web import create_app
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
def alim_token(app):
    with app.app_context():
        alim = db.session.query(Usuario).filter(Usuario.email == "alimentacion@hospital.com").first()
        assert alim is not None, "El usuario alimentacion@hospital.com debe existir"
        token = generar_token_acceso(alim.id)
        return token, alim.id


@pytest.fixture
def jefe_token(app):
    with app.app_context():
        jefe = db.session.query(Usuario).filter(Usuario.email == "jefe.quirofano@hospital.com").first()
        assert jefe is not None, "El usuario jefe.quirofano@hospital.com debe existir"
        token = generar_token_acceso(jefe.id)
        return token


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def setup_residentes_data(app):
    with app.app_context():
        # 1. Asegurar sector Residentes
        sec_residentes = db.session.query(Sector).filter(Sector.nombre.ilike("residentes")).first()
        if not sec_residentes:
            sec_residentes = Sector(nombre="Residentes", descripcion="Sector de Residentes", activo=True)
            db.session.add(sec_residentes)
        else:
            sec_residentes.activo = True

        # 2. Asegurar sector Quirófano
        sec_quirofano = db.session.query(Sector).filter(Sector.nombre.ilike("quirófano")).first()
        if not sec_quirofano:
            sec_quirofano = Sector(nombre="Quirófano", descripcion="Sector Quirófano", activo=True)
            db.session.add(sec_quirofano)

        # 3. Tipos de personal
        tipo_res = db.session.query(TipoPersonal).filter(TipoPersonal.nombre.ilike("residente")).first()
        assert tipo_res is not None, "TipoPersonal Residente debe existir"
        menu = db.session.query(TipoMenu).first()

        # 4. Crear 3 residentes activos
        residentes_activos = []
        for i in range(1, 4):
            dni = f"8800000{i}"
            res = db.session.query(Personal).filter(Personal.dni == dni).first()
            if not res:
                res = Personal(
                    dni=dni,
                    nombre=f"Resi{i}",
                    apellido="Test",
                    tipo_personal_id=tipo_res.id,
                    sector_id=None,
                    tipo_menu_id=menu.id,
                    activo=True,
                )
                db.session.add(res)
            else:
                res.activo = True
            residentes_activos.append(res)

        # 1 residente inactivo
        dni_inactivo = "88000099"
        res_inactivo = db.session.query(Personal).filter(Personal.dni == dni_inactivo).first()
        if not res_inactivo:
            res_inactivo = Personal(
                dni=dni_inactivo,
                nombre="ResiInactivo",
                apellido="Test",
                tipo_personal_id=tipo_res.id,
                sector_id=None,
                tipo_menu_id=menu.id,
                activo=False,
            )
            db.session.add(res_inactivo)
        else:
            res_inactivo.activo = False

        db.session.commit()

        # Limpiar pedidos previos en el rango de test (2027-06-01 a 2027-06-15)
        test_desde = date(2027, 6, 1)
        test_hasta = date(2027, 6, 15)
        db.session.query(DetallePedido).filter(DetallePedido.fecha.between(test_desde, test_hasta)).delete(synchronize_session=False)
        db.session.query(Pedido).filter(Pedido.fecha_desde.between(test_desde, test_hasta)).delete(synchronize_session=False)
        db.session.commit()

        return {
            "sec_residentes_id": sec_residentes.id,
            "sec_quirofano_id": sec_quirofano.id,
            "resi1_id": residentes_activos[0].id,
            "resi2_id": residentes_activos[1].id,
            "resi3_id": residentes_activos[2].id,
            "inactivo_id": res_inactivo.id,
        }


def test_resident_lunches_401_no_token(client):
    """POST /api/resident-lunches devuelve 401 si no está autenticado."""
    res = client.post("/api/resident-lunches", json={"fecha": "2027-06-01"})
    assert res.status_code == 401


def test_resident_lunches_403_rol_no_permitido(client, jefe_token, setup_residentes_data):
    """POST /api/resident-lunches devuelve 403 si el rol no es Servicio de Alimentación."""
    res = client.post(
        "/api/resident-lunches",
        json={"fecha": "2027-06-01"},
        headers=auth_headers(jefe_token),
    )
    assert res.status_code == 403


def test_resident_lunches_400_fechas_invalidas(client, alim_token, setup_residentes_data):
    """POST /api/resident-lunches devuelve 400 si falta la fecha o el rango es inconsistente."""
    token, _ = alim_token

    # 1. Sin fecha
    res1 = client.post("/api/resident-lunches", json={}, headers=auth_headers(token))
    assert res1.status_code == 400

    # 2. Formato inválido
    res2 = client.post("/api/resident-lunches", json={"fecha": "01-06-2027"}, headers=auth_headers(token))
    assert res2.status_code == 400

    # 3. fecha_desde > fecha_hasta
    res3 = client.post(
        "/api/resident-lunches",
        json={"fecha_desde": "2027-06-10", "fecha_hasta": "2027-06-05"},
        headers=auth_headers(token),
    )
    assert res3.status_code == 400


def test_resident_lunches_400_fecha_pasada(client, alim_token, setup_residentes_data):
    """POST /api/resident-lunches devuelve 400 si incluye fechas pasadas o con horario de corte superado."""
    token, _ = alim_token
    ayer = (date.today() - timedelta(days=1)).isoformat()

    res = client.post("/api/resident-lunches", json={"fecha": ayer}, headers=auth_headers(token))
    assert res.status_code == 400
    err = res.get_json()["error"]
    assert "corte" in err["description"].lower() or "pasadas" in err["description"].lower()
    assert ayer in err["details"]


def test_resident_lunches_400_sector_residentes_inexistente(client, alim_token, setup_residentes_data, app):
    """POST /api/resident-lunches devuelve 400 si no existe el sector Residentes."""
    token, _ = alim_token

    with app.app_context():
        sec = db.session.get(Sector, setup_residentes_data["sec_residentes_id"])
        sec.activo = False
        db.session.commit()

    try:
        res = client.post(
            "/api/resident-lunches",
            json={"fecha": "2027-06-01"},
            headers=auth_headers(token),
        )
        assert res.status_code == 400
        assert "no existe el sector residentes" in res.get_json()["error"]["description"].lower()
    finally:
        with app.app_context():
            sec = db.session.get(Sector, setup_residentes_data["sec_residentes_id"])
            sec.activo = True
            db.session.commit()


def test_resident_lunches_generacion_exitosa_un_dia(client, alim_token, setup_residentes_data, app):
    """POST /api/resident-lunches genera almuerzos ya autorizados para residentes activos y audita la acción."""
    token, user_id = alim_token
    data = setup_residentes_data

    res = client.post(
        "/api/resident-lunches",
        json={"fecha": "2027-06-01"},
        headers=auth_headers(token),
    )
    assert res.status_code == 201
    body = res.get_json()
    assert "generados" in body
    assert "omitidos" in body
    # Al menos los 3 residentes activos creados en la fixture
    assert body["generados"] >= 3
    assert len(body["omitidos"]) == 0

    with app.app_context():
        # Verificar pedido creado
        pedido = db.session.query(Pedido).filter(
            Pedido.sector_id == data["sec_residentes_id"],
            Pedido.fecha_desde == date(2027, 6, 1),
        ).first()
        assert pedido is not None
        assert pedido.estado == EstadoPedidoEnum.autorizado

        # Verificar detalles de los residentes
        detalles = db.session.query(DetallePedido).filter(DetallePedido.pedido_id == pedido.id).all()
        assert len(detalles) >= 3
        for d in detalles:
            assert d.tipo_comida == TipoComidaEnum.almuerzo
            assert d.condicion == CondicionEnum.regular
            assert d.estado_autorizacion == EstadoAutorizacionEnum.autorizada

        # El residente inactivo NO debe tener almuerzo generado
        inactivo_det = next((d for d in detalles if d.personal_id == data["inactivo_id"]), None)
        assert inactivo_det is None

        # Verificar auditoría en registro_operaciones
        reg = db.session.query(RegistroOperacion).filter(
            RegistroOperacion.usuario_id == user_id,
            RegistroOperacion.tipo_operacion == "GENERACION_ALMUERZOS_RESIDENTES",
        ).order_by(RegistroOperacion.id.desc()).first()
        assert reg is not None
        assert "2027-06-01" in reg.descripcion


def test_resident_lunches_excluidos_en_solicitud(client, alim_token, setup_residentes_data):
    """POST /api/resident-lunches omite a las personas indicadas en 'excluidos'."""
    token, _ = alim_token
    data = setup_residentes_data

    res = client.post(
        "/api/resident-lunches",
        json={
            "fecha": "2027-06-02",
            "excluidos": [data["resi1_id"]],
        },
        headers=auth_headers(token),
    )
    assert res.status_code == 201
    body = res.get_json()
    assert any(o["personal_id"] == data["resi1_id"] and "Excluido" in o["motivo"] for o in body["omitidos"])


def test_resident_lunches_omite_residente_ya_asignado_en_otro_sector(client, alim_token, setup_residentes_data, app):
    """POST /api/resident-lunches omite a un residente que ya tiene almuerzo en otro sector para la misma fecha."""
    token, _ = alim_token
    data = setup_residentes_data

    # Simulamos que el sector Quirófano ya pidió almuerzo para resi2 en 2027-06-03
    with app.app_context():
        usuario = db.session.query(Usuario).first()
        pedido_q = Pedido(
            sector_id=data["sec_quirofano_id"],
            usuario_creador_id=usuario.id,
            periodicidad=PeriodicidadEnum.diaria,
            fecha_desde=date(2027, 6, 3),
            fecha_hasta=date(2027, 6, 3),
            estado=EstadoPedidoEnum.confirmado,
        )
        db.session.add(pedido_q)
        db.session.flush()

        det_q = DetallePedido(
            pedido_id=pedido_q.id,
            personal_id=data["resi2_id"],
            sector_id=data["sec_quirofano_id"],
            fecha=date(2027, 6, 3),
            tipo_comida=TipoComidaEnum.almuerzo,
            tipo_menu_id=1,
            condicion=CondicionEnum.regular,
            estado_autorizacion=EstadoAutorizacionEnum.autorizada,
        )
        db.session.add(det_q)
        db.session.commit()

    res = client.post(
        "/api/resident-lunches",
        json={"fecha": "2027-06-03"},
        headers=auth_headers(token),
    )
    assert res.status_code == 201
    body = res.get_json()
    omitido_resi2 = next((o for o in body["omitidos"] if o["personal_id"] == data["resi2_id"]), None)
    assert omitido_resi2 is not None
    assert "Quirófano" in omitido_resi2["motivo"]


def test_resident_lunches_reutiliza_pedido_y_agrega_faltantes(client, alim_token, setup_residentes_data):
    """POST /api/resident-lunches sobre una fecha con pedido previo reutiliza el pedido y agrega los faltantes."""
    token, _ = alim_token
    data = setup_residentes_data

    # Paso 1: Generar excluyendo a resi3
    res1 = client.post(
        "/api/resident-lunches",
        json={"fecha": "2027-06-04", "excluidos": [data["resi3_id"]]},
        headers=auth_headers(token),
    )
    assert res1.status_code == 201
    assert any(o["personal_id"] == data["resi3_id"] for o in res1.get_json()["omitidos"])

    # Paso 2: Volver a ejecutar sin exclusiones para la misma fecha
    res2 = client.post(
        "/api/resident-lunches",
        json={"fecha": "2027-06-04"},
        headers=auth_headers(token),
    )
    assert res2.status_code == 201
    body2 = res2.get_json()
    # Resi1 y Resi2 deben estar en omitidos porque ya fueron registrados
    assert any(o["personal_id"] == data["resi1_id"] for o in body2["omitidos"])
    assert any(o["personal_id"] == data["resi2_id"] for o in body2["omitidos"])
    # Resi3 debe haberse generado
    assert body2["generados"] >= 1


def test_resident_lunches_aparecen_en_authorized_meals(client, alim_token, setup_residentes_data):
    """Los almuerzos generados para Residentes aparecen correctamente en GET /api/authorized-meals."""
    token, _ = alim_token
    data = setup_residentes_data
    fecha_test = "2027-06-10"

    # Generar almuerzos
    res_gen = client.post(
        "/api/resident-lunches",
        json={"fecha": fecha_test},
        headers=auth_headers(token),
    )
    assert res_gen.status_code == 201

    # Consultar GET /api/authorized-meals por sector y fecha
    res_meals = client.get(
        f"/api/authorized-meals?sector_id={data['sec_residentes_id']}&fecha={fecha_test}",
        headers=auth_headers(token),
    )
    assert res_meals.status_code == 200
    meals_body = res_meals.get_json()
    assert len(meals_body["resultados"]) >= 3
    for meal in meals_body["resultados"]:
        assert meal["sector"]["id"] == data["sec_residentes_id"]
        assert meal["tipo_comida"] == "almuerzo"
        assert meal["fecha"] == fecha_test


