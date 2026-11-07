from src.core.database import db
from src.core.models.Permiso import Permiso
from src.core.models.Rol import Rol


def seed_permissions():
    """Crea los roles, permisos y asigna la matriz RBAC."""
    print(">>> [Seed] Procesando roles y permisos...")

    # 1. Catálogo de permisos (patrón modulo_accion)
    permisos_nombres = [
        # Sectores
        "sector_index",
        "sector_show",
        "sector_new",
        "sector_update",
        "sector_destroy",
        # Menú y configuración
        "menu_type_index",      
        "menu_type_show",       # CRUD admin
        "menu_type_new",
        "menu_type_update",
        "menu_type_destroy",
        "configuration_show",
        "configuration_show",
        "setting_index",
        "setting_update",
        # Tipos de personal y Personal
        "personnel_type_index",
        "personnel_index",
        "personnel_show",
        "personnel_new",
        "personnel_update",
        "personnel_destroy",
        "personnel_import",
        # Usuarios
        "user_index",
        "user_new",
        "user_update",
        "user_destroy",
        "user_show",
        "user_block",
        # Pedidos y autorizaciones
        "request_index",
        "request_new",
        "request_show",
        "request_update",
        "request_destroy",
        "authorization_index",
        "authorization_show",
        "authorization_update",
        "authorization_reject",
        "authorization_date_index",
        # Almuerzos de residentes
        "resident_lunch_new",
        # Comidas autorizadas, entregas y resúmenes
        "authorized_meal_index",
        "authorized_meal_show",
        "delivery_index",
        "delivery_show",
        "delivery_new",
        "delivery_summary",
        "summary_request",
        "summary_authorization",
        "summary_delivery",
        # Cupos
        "cupo_index",
        "cupo_show",
        "cupo_new",
        "cupo_update",
        "cupo_destroy",
    ]

    permisos_map = {}
    for nombre in permisos_nombres:
        permiso = db.session.query(Permiso).filter_by(nombre=nombre).first()
        if not permiso:
            permiso = Permiso(name=nombre)
            db.session.add(permiso)
            db.session.commit()
        permisos_map[nombre] = permiso

    # 2. Roles del sistema
    roles_nombres = [
        "Administrador",
        "Servicio de Alimentacion",
        "Sector Comedor",
        "Jefe de Servicio",
    ]

    roles_map = {}
    for r_nom in roles_nombres:
        rol = db.session.query(Rol).filter_by(nombre=r_nom).first()
        if not rol:
            rol = Rol(nombre=r_nom)
            db.session.add(rol)
            db.session.commit()
        roles_map[r_nom] = rol

    # 3. Asignación de la matriz RBAC según el PDF
    matriz_permisos = {
        "Administrador": list(permisos_map.values()),
        "Servicio de Alimentacion": [
            permisos_map["sector_index"],
            permisos_map["sector_show"],
            permisos_map["menu_type_index"],
            permisos_map["configuration_show"],
            permisos_map["personnel_type_index"],
            permisos_map["personnel_index"],
            permisos_map["personnel_show"],
            permisos_map["personnel_new"],
            permisos_map["personnel_update"],
            permisos_map["personnel_destroy"],
            permisos_map["personnel_import"],
            # Comidas autorizadas, entregas y resúmenes
            permisos_map["authorized_meal_index"],
            permisos_map["authorized_meal_show"],
            permisos_map["delivery_index"],
            permisos_map["delivery_show"],
            permisos_map["delivery_summary"],
            permisos_map["summary_request"],
            permisos_map["summary_authorization"],
            permisos_map["summary_delivery"],
            # Autorizaciones de pedidos
            permisos_map["authorization_index"],
            permisos_map["authorization_show"],
            permisos_map["authorization_update"],
            permisos_map["authorization_reject"],
            permisos_map["authorization_date_index"],
            # Almuerzos de residentes
            permisos_map["resident_lunch_new"],
            # Administración y consulta de cupos
            permisos_map["cupo_index"],
            permisos_map["cupo_show"],
            permisos_map["cupo_new"],
            permisos_map["cupo_update"],
            permisos_map["cupo_destroy"],
        ],
        "Sector Comedor": [
            permisos_map["sector_index"],
            permisos_map["sector_show"],
            permisos_map["menu_type_index"],
            permisos_map["configuration_show"],
            permisos_map["personnel_type_index"],
            permisos_map["personnel_index"],
            permisos_map["personnel_show"],
            # Comidas autorizadas, entregas y resúmenes
            permisos_map["authorized_meal_index"],
            permisos_map["authorized_meal_show"],
            permisos_map["delivery_index"],
            permisos_map["delivery_show"],
            permisos_map["delivery_new"],
            permisos_map["delivery_summary"],
            #cupos
            permisos_map["cupo_index"],
            permisos_map["cupo_show"],
        ],
        # Jefe de Servicio NO tiene acceso a los sectores generales (/api/sectors -> 403)
        "Jefe de Servicio": [
            permisos_map["menu_type_index"],
            permisos_map["configuration_show"],
            permisos_map["personnel_type_index"],
            permisos_map["personnel_index"],
            permisos_map["personnel_show"],
            permisos_map["personnel_new"],
            permisos_map["personnel_update"],
            permisos_map["personnel_destroy"],
            # resúmenes
            permisos_map["summary_request"],
            # Pedidos
            permisos_map["request_index"],
            permisos_map["request_new"],
            permisos_map["request_show"],
            permisos_map["request_update"],
            permisos_map["request_destroy"],
            # Solo consulta de cupos
            permisos_map["cupo_index"],
            permisos_map["cupo_show"],
        ],
    }

    for nombre_rol, lista_permisos in matriz_permisos.items():
        rol = roles_map[nombre_rol]
        rol.permisos = lista_permisos

    db.session.commit()
    print("  [OK] Roles y permisos vinculados correctamente.")
