"""Pruebas para los endpoints de pedidos de comida (POST, PUT, GET /api/requests)."""
from datetime import date, timedelta
import pytest
from src.core.database import db
from src.core.models.DetallePedido import DetallePedido, TipoComidaEnum, CondicionEnum
from src.core.models.Pedido import Pedido, PeriodicidadEnum, EstadoPedidoEnum
from src.core.models.Personal import Personal
from src.core.models.TipoPersonal import TipoPersonal
from src.core.models.TipoMenu import TipoMenu
from src.core.models.Sector import Sector
from src.core.models.Usuario import Usuario
from src.core.models.Cupo import Cupo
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
def jefe_token_and_sector(app):
    with app.app_context():
        jefe = db.session.query(Usuario).filter(Usuario.email == "jefe.quirofano@hospital.com").first()
        assert jefe is not None, "El usuario jefe.quirofano@hospital.com debe existir"
        token = generar_token_acceso(jefe.id)
        return token, jefe.sector_id


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def setup_comensales(app, jefe_token_and_sector):
    _, sector_id = jefe_token_and_sector
    with app.app_context():
        sector = db.session.get(Sector, sector_id)
        if sector:
            sector.activo = True
            db.session.commit()

        tipo_fijo = db.session.query(TipoPersonal).filter(TipoPersonal.nombre == "Personal Fijo").first()
        tipo_residente = db.session.query(TipoPersonal).filter(TipoPersonal.nombre == "Residente").first()
        menu = db.session.query(TipoMenu).first()

        # Asegurar cupo para el sector en almuerzo (cupo = 2)
        cupo = db.session.query(Cupo).filter(
            Cupo.sector_id == sector_id, Cupo.tipo_comida == TipoComidaEnum.almuerzo
        ).first()
        if not cupo:
            cupo = Cupo(sector_id=sector_id, tipo_comida=TipoComidaEnum.almuerzo, cantidad=2)
            db.session.add(cupo)
        else:
            cupo.cantidad = 2

        # 3 personas del sector (Personal Fijo)
        personas_fijas = []
        for i in range(1, 4):
            dni = f"9900000{i}"
            p = db.session.query(Personal).filter(Personal.dni == dni).first()
            if not p:
                p = Personal(
                    dni=dni,
                    nombre=f"Fijo{i}",
                    apellido="Test",
                    tipo_personal_id=tipo_fijo.id,
                    sector_id=sector_id,
                    tipo_menu_id=menu.id,
                    activo=True,
                )
                db.session.add(p)
            else:
                p.activo = True
                p.sector_id = sector_id
            personas_fijas.append(p)

        # 1 Residente
        dni_res = "99000099"
        residente = db.session.query(Personal).filter(Personal.dni == dni_res).first()
        if not residente:
            residente = Personal(
                dni=dni_res,
                nombre="Residente1",
                apellido="Test",
                tipo_personal_id=tipo_residente.id,
                sector_id=None,
                tipo_menu_id=menu.id,
                activo=True,
            )
            db.session.add(residente)
        else:
            residente.activo = True

        # 1 persona inactiva
        dni_inactivo = "99000088"
        inactivo = db.session.query(Personal).filter(Personal.dni == dni_inactivo).first()
        if not inactivo:
            inactivo = Personal(
                dni=dni_inactivo,
                nombre="Inactivo",
                apellido="Test",
                tipo_personal_id=tipo_fijo.id,
                sector_id=sector_id,
                tipo_menu_id=menu.id,
                activo=False,
            )
            db.session.add(inactivo)
        else:
            inactivo.activo = False

        # 1 persona de otro sector
        otro_sector = db.session.query(Sector).filter(Sector.id != sector_id).first()
        dni_ajeno = "99000077"
        ajeno = db.session.query(Personal).filter(Personal.dni == dni_ajeno).first()
        if not ajeno:
            ajeno = Personal(
                dni=dni_ajeno,
                nombre="Ajeno",
                apellido="Test",
                tipo_personal_id=tipo_fijo.id,
                sector_id=otro_sector.id,
                tipo_menu_id=menu.id,
                activo=True,
            )
            db.session.add(ajeno)
        else:
            ajeno.sector_id = otro_sector.id
            ajeno.activo = True

        db.session.commit()

        # Limpiar pedidos previos para fechas futuras de test
        test_base = date(2027, 5, 1)
        test_fin = date(2027, 5, 30)
        db.session.query(DetallePedido).filter(DetallePedido.fecha.between(test_base, test_fin)).delete(synchronize_session=False)
        db.session.query(Pedido).filter(Pedido.fecha_desde.between(test_base, test_fin)).delete(synchronize_session=False)
        db.session.commit()

        return {
            "fijo1": personas_fijas[0].id,
            "fijo2": personas_fijas[1].id,
            "fijo3": personas_fijas[2].id,
            "residente": residente.id,
            "inactivo": inactivo.id,
            "ajeno": ajeno.id,
        }


def test_crear_pedido_un_solo_dia(client, jefe_token_and_sector, setup_comensales):
    """POST /api/requests para un único día crea 1 pedido con fecha_desde == fecha_hasta."""
    token, _ = jefe_token_and_sector
    p = setup_comensales
    payload = {
        "periodicidad": "diaria",
        "fecha": "2027-05-10",
        "comidas": {
            "almuerzo": [p["fijo1"], p["residente"]],
            "cena": [p["fijo2"]],
        },
    }
    res = client.post("/api/requests", json=payload, headers=auth_headers(token))
    assert res.status_code == 201
    data = res.get_json()
    assert isinstance(data, dict)
    assert data["fecha_desde"] == "2027-05-10"
    assert data["fecha_hasta"] == "2027-05-10"
    assert len(data["detalles"]) == 3


def test_crear_pedido_carga_semanal_crea_un_pedido_por_dia(client, jefe_token_and_sector, setup_comensales):
    """POST /api/requests semanal crea un Pedido por cada día del período."""
    token, _ = jefe_token_and_sector
    p = setup_comensales
    payload = {
        "periodicidad": "semanal",
        "fecha_desde": "2027-05-15",
        "fecha_hasta": "2027-05-17",  # 3 días
        "comidas": {
            "almuerzo": [p["fijo1"]],
        },
    }
    res = client.post("/api/requests", json=payload, headers=auth_headers(token))
    assert res.status_code == 201
    data = res.get_json()
    assert isinstance(data, list)
    assert len(data) == 3
    fechas_creadas = [item["fecha_desde"] for item in data]
    assert fechas_creadas == ["2027-05-15", "2027-05-16", "2027-05-17"]
    for item in data:
        assert item["fecha_desde"] == item["fecha_hasta"]


def test_conflicto_409_con_request_id_y_no_registra_ningun_dia(client, jefe_token_and_sector, setup_comensales):
    """Regla atómica: si algún día ya tiene pedido, devuelve 409 con request_id y no registra ningún día."""
    token, _ = jefe_token_and_sector
    p = setup_comensales

    # 1. Crear pedido previo el 2027-05-21
    res1 = client.post("/api/requests", json={
        "periodicidad": "diaria",
        "fecha": "2027-05-21",
        "comidas": {"almuerzo": [p["fijo1"]]},
    }, headers=auth_headers(token))
    assert res1.status_code == 201
    pedido_existente_id = res1.get_json()["id"]

    # 2. Intentar carga semanal del 2027-05-20 al 2027-05-22 (el día 21 ya tiene pedido)
    res2 = client.post("/api/requests", json={
        "periodicidad": "semanal",
        "fecha_desde": "2027-05-20",
        "fecha_hasta": "2027-05-22",
        "comidas": {"almuerzo": [p["fijo2"]]},
    }, headers=auth_headers(token))
    assert res2.status_code == 409
    error_data = res2.get_json()["error"]
    assert "details" in error_data
    details = error_data["details"]
    assert any(c["fecha"] == "2027-05-21" and c["request_id"] == pedido_existente_id for c in details)

    # 3. Verificar que no se registró ningún día (ni el 20 ni el 22)
    with client.application.app_context():
        dias_creados = db.session.query(Pedido).filter(
            Pedido.fecha_desde.in_([date(2027, 5, 20), date(2027, 5, 22)])
        ).count()
        assert dias_creados == 0, "No debe registrarse ningún día de la carga conflictiva"


def test_error_400_persona_inactiva(client, jefe_token_and_sector, setup_comensales):
    """Error 400 si alguna persona está inactiva."""
    token, _ = jefe_token_and_sector
    p = setup_comensales
    res = client.post("/api/requests", json={
        "periodicidad": "diaria",
        "fecha": "2027-05-25",
        "comidas": {"almuerzo": [p["inactivo"]]},
    }, headers=auth_headers(token))
    assert res.status_code == 400
    assert "inactiva" in res.get_json()["error"]["description"].lower()


def test_error_400_persona_fija_otro_sector(client, jefe_token_and_sector, setup_comensales):
    """Error 400 si una persona es Personal Fijo de otro sector."""
    token, _ = jefe_token_and_sector
    p = setup_comensales
    res = client.post("/api/requests", json={
        "periodicidad": "diaria",
        "fecha": "2027-05-25",
        "comidas": {"almuerzo": [p["ajeno"]]},
    }, headers=auth_headers(token))
    assert res.status_code == 400
    assert "sector" in res.get_json()["error"]["description"].lower()


def test_put_modificar_pedido_conserva_orden_excepciones(client, jefe_token_and_sector, setup_comensales):
    """PUT /api/requests/{id} conserva el orden de incorporación previo y promueve la primera excepción."""
    token, _ = jefe_token_and_sector
    p = setup_comensales

    # Cupo almuerzo = 2. Creamos con fijo1 (regular), fijo2 (regular), fijo3 (excepcion)
    res_crear = client.post("/api/requests", json={
        "periodicidad": "diaria",
        "fecha": "2027-05-28",
        "comidas": {"almuerzo": [p["fijo1"], p["fijo2"], p["fijo3"]]},
    }, headers=auth_headers(token))
    assert res_crear.status_code == 201
    pedido_id = res_crear.get_json()["id"]

    # Modificamos quitando fijo1 (era regular), conservando fijo3 (era excepcion) y agregando residente (nuevo)
    # Lista enviada: [fijo3, residente]
    res_put = client.put(f"/api/requests/{pedido_id}", json={
        "comidas": {"almuerzo": [p["fijo3"], p["residente"]]},
    }, headers=auth_headers(token))
    assert res_put.status_code == 200
    detalles = res_put.get_json()["detalles"]

    # Fijo3 debe ser regular ahora (promovido al quitar fijo1), y residente (nuevo) también entra en cupo = 2
    d_fijo3 = next(d for d in detalles if d["personal_id"] == p["fijo3"])
    d_residente = next(d for d in detalles if d["personal_id"] == p["residente"])
    assert d_fijo3["condicion"] == "regular"
    assert d_residente["condicion"] == "regular"


def test_validacion_residente_ya_solicitado_en_otro_sector_devuelve_409(client, jefe_token_and_sector, setup_comensales, app):
    """409 si un residente ya tiene esa comida en esa fecha en otro sector (o sector Residentes)."""
    token, sector_id = jefe_token_and_sector
    p = setup_comensales

    # Creamos un pedido en OTRO sector que incluye al residente en el almuerzo del 2027-05-29
    with app.app_context():
        otro_sector = db.session.query(Sector).filter(Sector.id != sector_id, Sector.activo == True).first()
        usuario = db.session.query(Usuario).first()
        pedido_otro = Pedido(
            sector_id=otro_sector.id,
            usuario_creador_id=usuario.id,
            periodicidad=PeriodicidadEnum.diaria,
            fecha_desde=date(2027, 5, 29),
            fecha_hasta=date(2027, 5, 29),
            estado=EstadoPedidoEnum.confirmado,
        )
        db.session.add(pedido_otro)
        db.session.flush()

        detalle = DetallePedido(
            pedido_id=pedido_otro.id,
            personal_id=p["residente"],
            sector_id=otro_sector.id,
            fecha=date(2027, 5, 29),
            tipo_comida=TipoComidaEnum.almuerzo,
            tipo_menu_id=1,
            condicion=CondicionEnum.regular,
        )
        db.session.add(detalle)
        db.session.commit()
        otro_sector_nombre = otro_sector.nombre

    # El Jefe intenta pedir el mismo residente en almuerzo para el 2027-05-29
    res = client.post("/api/requests", json={
        "periodicidad": "diaria",
        "fecha": "2027-05-29",
        "comidas": {"almuerzo": [p["residente"]]},
    }, headers=auth_headers(token))

    assert res.status_code == 409
    descripcion = res.get_json()["error"]["description"]
    # Verifica que indique persona, fecha, comida y sector
    assert "Residente1" in descripcion or "Test" in descripcion
    assert "29/05/2027" in descripcion
    assert "almuerzo" in descripcion
    assert otro_sector_nombre in descripcion

def test_crear_pedido_fecha_pasada_devuelve_400(client, jefe_token_and_sector, setup_comensales):
    """POST /api/requests con fecha pasada devuelve 400 indicando las fechas."""
    token, _ = jefe_token_and_sector
    p = setup_comensales
    ayer = (date.today() - timedelta(days=1)).isoformat()
    res = client.post("/api/requests", json={
        "periodicidad": "diaria",
        "fecha": ayer,
        "comidas": {"almuerzo": [p["fijo1"]]},
    }, headers=auth_headers(token))
    assert res.status_code == 400
    err = res.get_json()["error"]
    assert "horario de corte" in err["description"].lower() or "pasadas" in err["description"].lower()
    assert ayer in err["details"]


def test_crear_pedido_carga_semanal_con_un_dia_pasado_no_registra_ninguno(client, jefe_token_and_sector, setup_comensales, app):
    """POST /api/requests en carga semanal/mensual falla si un día superó el corte y no registra ninguno."""
    token, sector_id = jefe_token_and_sector
    p = setup_comensales
    ayer = date.today() - timedelta(days=1)
    en_tres_dias = date.today() + timedelta(days=3)

    res = client.post("/api/requests", json={
        "periodicidad": "semanal",
        "fecha_desde": ayer.isoformat(),
        "fecha_hasta": en_tres_dias.isoformat(),
        "comidas": {"almuerzo": [p["fijo1"]]},
    }, headers=auth_headers(token))
    assert res.status_code == 400
    err = res.get_json()["error"]
    assert ayer.isoformat() in err["details"]

    # Verificar que no se creó ningún pedido en la base de datos
    with app.app_context():
        pedidos_creados = db.session.query(Pedido).filter(
            Pedido.sector_id == sector_id,
            Pedido.fecha_desde >= ayer,
            Pedido.fecha_hasta <= en_tres_dias,
        ).count()
        assert pedidos_creados == 0


def test_modificar_pedido_corte_superado_devuelve_400(client, jefe_token_and_sector, setup_comensales, app):
    """PUT /api/requests/{id} no permite modificar un pedido cuyo horario de corte ya pasó."""
    token, sector_id = jefe_token_and_sector
    p = setup_comensales
    fecha_pasada = date.today() - timedelta(days=2)

    # Insertamos un pedido directo en la BD para la fecha pasada
    with app.app_context():
        usuario = db.session.query(Usuario).first()
        pedido_pasado = Pedido(
            sector_id=sector_id,
            usuario_creador_id=usuario.id,
            periodicidad=PeriodicidadEnum.diaria,
            fecha_desde=fecha_pasada,
            fecha_hasta=fecha_pasada,
            estado=EstadoPedidoEnum.confirmado,
        )
        db.session.add(pedido_pasado)
        db.session.flush()
        pedido_pasado_id = pedido_pasado.id

        detalle = DetallePedido(
            pedido_id=pedido_pasado.id,
            personal_id=p["fijo1"],
            sector_id=sector_id,
            fecha=fecha_pasada,
            tipo_comida=TipoComidaEnum.almuerzo,
            tipo_menu_id=1,
            condicion=CondicionEnum.regular,
        )
        db.session.add(detalle)
        db.session.commit()

    # Intentar modificar el pedido pasado
    res = client.put(f"/api/requests/{pedido_pasado_id}", json={
        "comidas": {"almuerzo": [p["fijo2"]]},
    }, headers=auth_headers(token))
    assert res.status_code == 400
    err = res.get_json()["error"]
    assert "horario de corte" in err["description"].lower()
    assert fecha_pasada.isoformat() in err["details"]


def test_eliminar_pedido_corte_superado_devuelve_400(client, jefe_token_and_sector, setup_comensales, app):
    """DELETE /api/requests/{id} no permite eliminar un pedido cuyo horario de corte ya pasó."""
    token, sector_id = jefe_token_and_sector
    p = setup_comensales
    fecha_pasada = date.today() - timedelta(days=3)

    # Insertamos un pedido directo en la BD para la fecha pasada
    with app.app_context():
        usuario = db.session.query(Usuario).first()
        pedido_pasado = Pedido(
            sector_id=sector_id,
            usuario_creador_id=usuario.id,
            periodicidad=PeriodicidadEnum.diaria,
            fecha_desde=fecha_pasada,
            fecha_hasta=fecha_pasada,
            estado=EstadoPedidoEnum.confirmado,
        )
        db.session.add(pedido_pasado)
        db.session.flush()
        pedido_pasado_id = pedido_pasado.id
        db.session.commit()

    res = client.delete(f"/api/requests/{pedido_pasado_id}", headers=auth_headers(token))
    assert res.status_code == 400
    err = res.get_json()["error"]
    assert "horario de corte" in err["description"].lower()
    assert fecha_pasada.isoformat() in err["details"]


def test_eliminar_pedido_valido_antes_de_corte(client, jefe_token_and_sector, setup_comensales):
    """DELETE /api/requests/{id} elimina exitosamente un pedido futuro en estado confirmado."""
    token, _ = jefe_token_and_sector
    p = setup_comensales

    # Creamos un pedido para el 2027-05-27
    res_crear = client.post("/api/requests", json={
        "periodicidad": "diaria",
        "fecha": "2027-05-27",
        "comidas": {"almuerzo": [p["fijo1"]]},
    }, headers=auth_headers(token))
    assert res_crear.status_code == 201
    pedido_id = res_crear.get_json()["id"]

    res_del = client.delete(f"/api/requests/{pedido_id}", headers=auth_headers(token))
    assert res_del.status_code == 204

