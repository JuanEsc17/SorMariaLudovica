"""Pruebas para los endpoints de autorización y corrección de pedidos.

PUT /api/authorizations/<id>
POST /api/authorizations/<id>/reject
"""
from datetime import date, datetime, timedelta, timezone
import pytest

from src.core.database import db
from src.core.models.DetalleEntrega import DetalleEntrega
from src.core.models.DetallePedido import CondicionEnum, DetallePedido, EstadoAutorizacionEnum, TipoComidaEnum
from src.core.models.Entrega import Entrega
from src.core.models.Pedido import EstadoPedidoEnum, Pedido, PeriodicidadEnum
from src.core.models.Personal import Personal
from src.core.models.RegistroOperacion import RegistroOperacion
from src.core.models.Sector import Sector
from src.core.models.TipoMenu import TipoMenu
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.Usuario import Usuario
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
def setup_pedido_autorizacion(app):
    """Crea un pedido con 2 comensales para el día de hoy."""
    with app.app_context():
        sector = db.session.query(Sector).filter(Sector.activo.is_(True)).first()
        creador = db.session.query(Usuario).filter(Usuario.email == "jefe.quirofano@hospital.com").first()
        tipo_fijo = db.session.query(TipoPersonal).filter(TipoPersonal.nombre == "Personal Fijo").first()
        menu = db.session.query(TipoMenu).first()

        # Crear 2 personas
        p1 = db.session.query(Personal).filter(Personal.dni == "88111001").first()
        if not p1:
            p1 = Personal(
                nombre="Comensal 1",
                apellido="Test",
                dni="88111001",
                tipo_personal_id=tipo_fijo.id,
                sector_id=sector.id,
                tipo_menu_id=menu.id,
                activo=True,
            )
            db.session.add(p1)

        p2 = db.session.query(Personal).filter(Personal.dni == "88111002").first()
        if not p2:
            p2 = Personal(
                nombre="Comensal 2",
                apellido="Test",
                dni="88111002",
                tipo_personal_id=tipo_fijo.id,
                sector_id=sector.id,
                tipo_menu_id=menu.id,
                activo=True,
            )
            db.session.add(p2)
        db.session.commit()

        hoy = date.today()
        # Limpiar posibles entregas y pedidos previos de prueba
        db.session.query(DetalleEntrega).delete()
        db.session.query(Entrega).delete()
        db.session.commit()

        pedidos_antiguos = db.session.query(Pedido).filter(
            Pedido.sector_id == sector.id,
            Pedido.fecha_desde == hoy,
        ).all()
        for p in pedidos_antiguos:
            db.session.delete(p)
        db.session.commit()

        # Crear pedido
        pedido = Pedido(
            sector_id=sector.id,
            usuario_creador_id=creador.id,
            periodicidad=PeriodicidadEnum.diaria,
            fecha_desde=hoy,
            fecha_hasta=hoy,
            estado=EstadoPedidoEnum.confirmado,
        )
        db.session.add(pedido)
        db.session.flush()

        d1 = DetallePedido(
            pedido_id=pedido.id,
            personal_id=p1.id,
            sector_id=sector.id,
            fecha=hoy,
            tipo_comida=TipoComidaEnum.almuerzo,
            tipo_menu_id=menu.id,
            condicion=CondicionEnum.regular,
            estado_autorizacion=EstadoAutorizacionEnum.pendiente,
        )
        d2 = DetallePedido(
            pedido_id=pedido.id,
            personal_id=p2.id,
            sector_id=sector.id,
            fecha=hoy,
            tipo_comida=TipoComidaEnum.almuerzo,
            tipo_menu_id=menu.id,
            condicion=CondicionEnum.regular,
            estado_autorizacion=EstadoAutorizacionEnum.pendiente,
        )
        db.session.add_all([d1, d2])
        db.session.commit()

        return {
            "pedido_id": pedido.id,
            "d1_id": d1.id,
            "d2_id": d2.id,
            "sector_id": sector.id,
            "hoy": hoy,
        }


def test_autorizar_pedido_inicial_y_recalcular_totales(client, alim_token, setup_pedido_autorizacion):
    """PUT /api/authorizations/<id> autoriza por primera vez y calcula cantidades autorizadas."""
    token, _ = alim_token
    data_pedido = setup_pedido_autorizacion
    pid = data_pedido["pedido_id"]
    d1_id = data_pedido["d1_id"]
    d2_id = data_pedido["d2_id"]

    payload = {
        "detalles": [
            {"detalle_id": d1_id, "autorizado": True},
            {"detalle_id": d2_id, "autorizado": False},
        ]
    }
    resp = client.put(f"/api/authorizations/{pid}", json=payload, headers=auth_headers(token))
    assert resp.status_code == 200, resp.get_json()

    data = resp.get_json()
    assert data["estado"] == "autorizado"
    # Debe tener totales_pedidos (2) y totales_autorizados (1)
    totales_ped = sum(item["cantidad"] for item in data["totales_pedidos"])
    totales_aut = sum(item["cantidad"] for item in data["totales_autorizados"])
    assert totales_ped == 2
    assert totales_aut == 1

    detalles = {d["id"]: d["estado_autorizacion"] for d in data["detalles"]}
    assert detalles[d1_id] == "autorizada"
    assert detalles[d2_id] == "no_autorizada"


def test_corregir_pedido_ya_autorizado_y_auditoria(app, client, alim_token, setup_pedido_autorizacion):
    """PUT /api/authorizations/<id> permite corregir un pedido ya autorizado y registra auditoría."""
    token, alim_id = alim_token
    data_pedido = setup_pedido_autorizacion
    pid = data_pedido["pedido_id"]
    d1_id = data_pedido["d1_id"]
    d2_id = data_pedido["d2_id"]

    # 1. Autorización inicial
    payload_1 = {
        "detalles": [
            {"detalle_id": d1_id, "autorizado": True},
            {"detalle_id": d2_id, "autorizado": False},
        ]
    }
    resp1 = client.put(f"/api/authorizations/{pid}", json=payload_1, headers=auth_headers(token))
    assert resp1.status_code == 200

    # 2. Corrección: cambiamos d2 a True (autorizada) y d1 a False (no autorizada)
    payload_2 = {
        "detalles": [
            {"detalle_id": d1_id, "autorizado": False},
            {"detalle_id": d2_id, "autorizado": True},
        ]
    }
    resp2 = client.put(f"/api/authorizations/{pid}", json=payload_2, headers=auth_headers(token))
    assert resp2.status_code == 200

    data = resp2.get_json()
    detalles = {d["id"]: d["estado_autorizacion"] for d in data["detalles"]}
    assert detalles[d1_id] == "no_autorizada"
    assert detalles[d2_id] == "autorizada"

    # 3. Verificar auditoría en RegistroOperacion
    with app.app_context():
        registros = db.session.query(RegistroOperacion).filter(
            RegistroOperacion.id_registro.in_([d1_id, d2_id]),
            RegistroOperacion.tipo_operacion == "CORRECCION_AUTORIZACION",
        ).all()
        assert len(registros) >= 2
        descs = " ".join(r.descripcion for r in registros)
        assert "no_autorizada" in descs
        assert "autorizada" in descs


def test_no_se_puede_autorizar_ni_corregir_pedido_dia_anterior(app, client, alim_token, setup_pedido_autorizacion):
    """PUT /api/authorizations/<id> retorna 409 si el pedido es de un día anterior."""
    token, _ = alim_token
    data_pedido = setup_pedido_autorizacion
    pid = data_pedido["pedido_id"]
    ayer = date.today() - timedelta(days=1)

    with app.app_context():
        pedido = db.session.get(Pedido, pid)
        pedido.fecha_desde = ayer
        pedido.fecha_hasta = ayer
        for d in pedido.detalles:
            d.fecha = ayer
        db.session.commit()

    payload = {
        "detalles": [
            {"detalle_id": data_pedido["d1_id"], "autorizado": True},
        ]
    }
    resp = client.put(f"/api/authorizations/{pid}", json=payload, headers=auth_headers(token))
    assert resp.status_code == 409
    assert "días anteriores" in resp.get_json()["error"]["description"].lower()


def test_no_se_puede_autorizar_pedido_rechazado(app, client, alim_token, setup_pedido_autorizacion):
    """PUT /api/authorizations/<id> retorna 409 si el pedido fue rechazado."""
    token, _ = alim_token
    data_pedido = setup_pedido_autorizacion
    pid = data_pedido["pedido_id"]

    with app.app_context():
        pedido = db.session.get(Pedido, pid)
        pedido.estado = EstadoPedidoEnum.rechazado
        pedido.motivo_rechazo = "Cancelado por mantenimiento"
        db.session.commit()

    payload = {
        "detalles": [
            {"detalle_id": data_pedido["d1_id"], "autorizado": True},
        ]
    }
    resp = client.put(f"/api/authorizations/{pid}", json=payload, headers=auth_headers(token))
    assert resp.status_code == 409
    assert "rechazado" in resp.get_json()["error"]["description"].lower()


def test_cambios_simultaneos_concurrencia(client, alim_token, setup_pedido_autorizacion):
    """PUT /api/authorizations/<id> valida concurrencia con fecha_modificacion."""
    token, _ = alim_token
    data_pedido = setup_pedido_autorizacion
    pid = data_pedido["pedido_id"]

    # 1. Obtener detalle actual
    resp_get = client.get(f"/api/authorizations/{pid}", headers=auth_headers(token))
    assert resp_get.status_code == 200
    fecha_mod_actual = resp_get.get_json()["fecha_modificacion"]
    assert fecha_mod_actual is not None

    # 2. Enviar fecha_modificacion desactualizada -> 409
    fecha_vieja = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    payload_invalido = {
        "fecha_modificacion": fecha_vieja,
        "detalles": [
            {"detalle_id": data_pedido["d1_id"], "autorizado": True},
        ],
    }
    resp_err = client.put(f"/api/authorizations/{pid}", json=payload_invalido, headers=auth_headers(token))
    assert resp_err.status_code == 409

    # 3. Enviar fecha_modificacion correcta -> 200
    payload_valido = {
        "fecha_modificacion": fecha_mod_actual,
        "detalles": [
            {"detalle_id": data_pedido["d1_id"], "autorizado": True},
        ],
    }
    resp_ok = client.put(f"/api/authorizations/{pid}", json=payload_valido, headers=auth_headers(token))
    assert resp_ok.status_code == 200


def test_no_se_puede_corregir_pedido_con_comidas_entregadas(app, client, alim_token, setup_pedido_autorizacion):
    """PUT /api/authorizations/<id> retorna 409 si alguna de sus comidas ya fue entregada."""
    token, _ = alim_token
    data_pedido = setup_pedido_autorizacion
    pid = data_pedido["pedido_id"]
    d1_id = data_pedido["d1_id"]

    with app.app_context():
        pedido = db.session.get(Pedido, pid)
        pedido.estado = EstadoPedidoEnum.autorizado
        d1 = db.session.get(DetallePedido, d1_id)
        d1.estado_autorizacion = EstadoAutorizacionEnum.autorizada

        # Crear entrega registrada
        entrega = Entrega(
            usuario_entrega_id=pedido.usuario_creador_id,
            personal_retiro_id=d1.personal_id,
        )
        db.session.add(entrega)
        db.session.flush()

        detalle_entrega = DetalleEntrega(
            entrega_id=entrega.id,
            detalle_pedido_id=d1.id,
        )
        db.session.add(detalle_entrega)
        db.session.commit()

    payload = {
        "detalles": [
            {"detalle_id": d1_id, "autorizado": False},
        ]
    }
    resp = client.put(f"/api/authorizations/{pid}", json=payload, headers=auth_headers(token))
    assert resp.status_code == 409
    assert "entregaron comidas" in resp.get_json()["error"]["description"].lower()


def test_rechazar_pedido_exitoso_con_motivo(app, client, alim_token, setup_pedido_autorizacion):
    """POST /api/authorizations/<id>/reject rechaza el pedido y marca detalles como no_autorizada."""
    token, _ = alim_token
    data_pedido = setup_pedido_autorizacion
    pid = data_pedido["pedido_id"]

    resp = client.post(
        f"/api/authorizations/{pid}/reject",
        json={"motivo": "Falta de stock en cocina"},
        headers=auth_headers(token),
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["estado"] == "rechazado"
    assert data["motivo_rechazo"] == "Falta de stock en cocina"

    with app.app_context():
        pedido = db.session.get(Pedido, pid)
        assert pedido.estado == EstadoPedidoEnum.rechazado
        for d in pedido.detalles:
            assert d.estado_autorizacion == EstadoAutorizacionEnum.no_autorizada


def test_rechazar_pedido_motivo_obligatorio(client, alim_token, setup_pedido_autorizacion):
    """POST /api/authorizations/<id>/reject retorna 400 si falta el motivo."""
    token, _ = alim_token
    pid = setup_pedido_autorizacion["pedido_id"]

    # Sin motivo
    resp1 = client.post(f"/api/authorizations/{pid}/reject", json={}, headers=auth_headers(token))
    assert resp1.status_code == 400

    # Motivo en blanco
    resp2 = client.post(
        f"/api/authorizations/{pid}/reject",
        json={"motivo": "   "},
        headers=auth_headers(token),
    )
    assert resp2.status_code == 400


def test_rechazar_pedido_dias_anteriores_o_ya_rechazado_o_autorizado(app, client, alim_token, setup_pedido_autorizacion):
    """POST /api/authorizations/<id>/reject retorna 409 en días anteriores, ya rechazado o ya autorizado."""
    token, _ = alim_token
    data_pedido = setup_pedido_autorizacion
    pid = data_pedido["pedido_id"]
    ayer = date.today() - timedelta(days=1)

    # 1. Día anterior -> 409
    with app.app_context():
        pedido = db.session.get(Pedido, pid)
        pedido.fecha_hasta = ayer
        db.session.commit()

    resp_ayer = client.post(
        f"/api/authorizations/{pid}/reject",
        json={"motivo": "Motivo prueba"},
        headers=auth_headers(token),
    )
    assert resp_ayer.status_code == 409

    # 2. Restaurar fecha a hoy y autorizarlo -> rechazar debe dar 409 (debe corregirse en vez de rechazarse)
    hoy = date.today()
    with app.app_context():
        pedido = db.session.get(Pedido, pid)
        pedido.fecha_hasta = hoy
        pedido.estado = EstadoPedidoEnum.autorizado
        db.session.commit()

    resp_aut = client.post(
        f"/api/authorizations/{pid}/reject",
        json={"motivo": "Motivo prueba"},
        headers=auth_headers(token),
    )
    assert resp_aut.status_code == 409

    # 3. Pedido ya rechazado -> 409
    with app.app_context():
        pedido = db.session.get(Pedido, pid)
        pedido.estado = EstadoPedidoEnum.rechazado
        db.session.commit()

    resp_rech = client.post(
        f"/api/authorizations/{pid}/reject",
        json={"motivo": "Motivo prueba"},
        headers=auth_headers(token),
    )
    assert resp_rech.status_code == 409


# ==========================================
# Pruebas para GET /api/authorization-dates
# ==========================================


def test_fechas_con_pedidos_exitoso(client, alim_token, setup_pedido_autorizacion):
    """GET /api/authorization-dates lista fechas con datos y totales de pendientes, autorizados y rechazados."""
    token, _ = alim_token
    data_pedido = setup_pedido_autorizacion
    hoy = data_pedido["hoy"]

    resp = client.get(
        f"/api/authorization-dates?fecha_desde={hoy}&fecha_hasta={hoy}",
        headers=auth_headers(token),
    )
    assert resp.status_code == 200
    fechas = resp.get_json()
    assert isinstance(fechas, list)
    item_hoy = next((f for f in fechas if f["fecha"] == hoy.isoformat()), None)
    assert item_hoy is not None
    assert item_hoy["pendientes"] >= 1
    assert item_hoy["autorizados"] == 0
    assert item_hoy["rechazados"] == 0
    assert item_hoy["total"] == item_hoy["pendientes"] + item_hoy["autorizados"] + item_hoy["rechazados"]


def test_fechas_con_pedidos_filtro_sector_y_estado(client, alim_token, setup_pedido_autorizacion):
    """GET /api/authorization-dates aplica filtros opcionales de sector y estado."""
    token, _ = alim_token
    data_pedido = setup_pedido_autorizacion
    sector_id = data_pedido["sector_id"]
    hoy = data_pedido["hoy"]

    # 1. Filtro por el sector del pedido creado
    resp_sector = client.get(
        f"/api/authorization-dates?fecha_desde={hoy}&fecha_hasta={hoy}&sector_id={sector_id}",
        headers=auth_headers(token),
    )
    assert resp_sector.status_code == 200
    fechas = resp_sector.get_json()
    assert any(f["fecha"] == hoy.isoformat() for f in fechas)

    # 2. Filtro por estado=autorizado (no debe encontrar el pedido en confirmado)
    resp_aut = client.get(
        f"/api/authorization-dates?fecha_desde={hoy}&fecha_hasta={hoy}&sector_id={sector_id}&estado=autorizado",
        headers=auth_headers(token),
    )
    assert resp_aut.status_code == 200
    fechas_aut = resp_aut.get_json()
    # Si no hay pedidos autorizados para ese sector y fecha, la fecha no aparece en la salida
    assert not any(f["fecha"] == hoy.isoformat() for f in fechas_aut)


def test_fechas_con_pedidos_error_400_sin_rango_o_invalido(client, alim_token):
    """GET /api/authorization-dates retorna 400 si falta el rango de fechas o es inválido."""
    token, _ = alim_token

    # 1. Sin parámetros
    resp1 = client.get("/api/authorization-dates", headers=auth_headers(token))
    assert resp1.status_code == 400

    # 2. Falta fecha_hasta
    resp2 = client.get("/api/authorization-dates?fecha_desde=2026-11-01", headers=auth_headers(token))
    assert resp2.status_code == 400

    # 3. Formato inválido
    resp3 = client.get(
        "/api/authorization-dates?fecha_desde=invalido&fecha_hasta=2026-11-05",
        headers=auth_headers(token),
    )
    assert resp3.status_code == 400

    # 4. fecha_desde posterior a fecha_hasta
    resp4 = client.get(
        "/api/authorization-dates?fecha_desde=2026-11-10&fecha_hasta=2026-11-01",
        headers=auth_headers(token),
    )
    assert resp4.status_code == 400


def test_fechas_con_pedidos_error_403_sin_rol_servicio_alimentacion(client, jefe_token):
    """GET /api/authorization-dates retorna 403 si el usuario no tiene rol Servicio de Alimentación."""
    resp = client.get(
        "/api/authorization-dates?fecha_desde=2026-11-01&fecha_hasta=2026-11-05",
        headers=auth_headers(jefe_token),
    )
    assert resp.status_code == 403


def test_fechas_con_pedidos_error_401_no_autenticado(client):
    """GET /api/authorization-dates retorna 401 si no se envía token de autenticación."""
    resp = client.get("/api/authorization-dates?fecha_desde=2026-11-01&fecha_hasta=2026-11-05")
    assert resp.status_code == 401
