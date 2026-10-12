import math
from src.core.database import db
from src.core.models.Sector import Sector
from src.core.models.Usuario import Usuario
from src.core.models.ConfiguracionSistema import ConfiguracionSistema
from src.core.models.Rol import Rol

def listar_sectores(pagina=1, nombre="", estado="todos", jefe_id=None, ordenar="nombre", direccion="asc"):
    """
    Retorna sectores paginados, filtrados y ordenados según los requerimientos.
    """
    # 1. Base query
    query = db.session.query(Sector)

    # 2. Filtro por Nombre (búsqueda parcial insensible a mayúsculas)
    if nombre:
        query = query.filter(Sector.nombre.ilike(f"%{nombre}%"))

    # 3. Filtro por Estado (activo, inactivo o todos)
    if estado == "activo":
        query = query.filter(Sector.activo.is_(True))
    elif estado == "inactivo":
        query = query.filter(Sector.activo.is_(False))

    # 4. Filtro por Jefe de Servicio asignado
    # Como Sector.usuarios es una relación, .any() busca si alguno tiene ese id
    if jefe_id:
        query = query.filter(Sector.usuarios.any(Usuario.id == jefe_id))

    # 5. Ordenamiento (por nombre o fecha_creacion, asc o desc)
    campo_orden = Sector.fecha_creacion if ordenar == "fecha_creacion" else Sector.nombre
    if direccion == "desc":
        query = query.order_by(campo_orden.desc())
    else:
        query = query.order_by(campo_orden.asc())

    # 6. Paginación del lado del servidor
    # Traemos el límite configurado en el sistema (máximo 25 según el PDF)
    config = db.session.query(ConfiguracionSistema).first()
    por_pagina = config.elementos_por_pagina if config else 25
    por_pagina = min(por_pagina, 25)  # Respetamos el tope de 25

    total_items = query.count()
    total_paginas = math.ceil(total_items / por_pagina) or 1
    pagina = max(1, min(pagina, total_paginas))  # aseguramos que la página sea válida

    offset = (pagina - 1) * por_pagina
    items = query.offset(offset).limit(por_pagina).all()

    # 7. Devolver el diccionario que espera el controlador
    return {
        "items": items,
        "pagina": pagina,
        "por_pagina": por_pagina,
        "total_items": total_items,
        "total_paginas": total_paginas,
        "tiene_ant": pagina > 1,
        "tiene_sig": pagina < total_paginas,
    }

def eliminar_o_desactivar_sector(sector_id):
    sector = db.session.get(Sector, sector_id)
    if not sector:
        return False, "El sector no existe"
    
    #verifico si tiene registros o historial asociado
    tiene_asociaciones = bool(sector.personal or sector.pedidos or sector.usuarios or sector.cupos)

    if tiene_asociaciones:
        #No se puede borrar fisicamente. Hay que desactivarlo
        #Reglas: No se puede desactivar un sector con usuarios activos asignados
        tiene_usuarios_activos = any(u.activo for u in sector.usuarios)

        if tiene_usuarios_activos:
            return False, "No se puede desactivar el sector porque tiene usuarios activos asignados."
        
        #Si ya esta inactivo, no se puede hacer nada
        if not sector.activo:
            return False, "El sector ya está inactivo y no se puede modificar."
        
        #Desactivo el sector
        sector.activo = False
        db.session.commit()
        return True, "Sector desactivado exitosamente"
    
    #si no tiene ninguna asociacion, elimino fisicamente
    nombre_sector = sector.nombre
    db.session.delete(sector)
    db.session.commit()
    return True, f"Sector '{nombre_sector}' eliminado exitosamente"
    
def actualizar_sector(sector, nombre, descripcion, activo, nuevos_jefes_ids):
    sector.nombre = nombre
    sector.descripcion = descripcion
    sector.activo = activo

    #Reasignacion de Jefes de Servicio:
    #1. A los jefes que ya estaban en este sector pero fueron desmarcados, les quito el sector:
    for u in list(sector.usuarios):
        if u.id not in nuevos_jefes_ids:
            u.sector_id = None
    
    # 2. A los nuevos jefes seleccionados, les asignos este sector
    if nuevos_jefes_ids:
        jefes_a_asignar = db.session.query(Usuario).filter(
            Usuario.id.in_(nuevos_jefes_ids),
            Usuario.rol.has(Rol.nombre == "Jefe de Servicio")).all()
        for j in jefes_a_asignar:
            j.sector_id = sector.id
    
    db.session.commit()
    return sector

def obtener_sector_por_id(sector_id):
    return db.session.get(Sector, sector_id)

def crear_sector(nombre, descripcion, activo=True, jefes_ids=None):
    """
    Crea y persiste un nuevo sector con sus jefes asignados
    """
    #crear el sector
    sector = Sector(
        nombre=nombre,
        descripcion=descripcion,
        activo=activo
    )

    db.session.add(sector)
    db.session.flush() # -> esto obtiene sector.id antes del commit a la bd

    if jefes_ids:
        jefes = db.session.query(Usuario).filter(Usuario.id.in_(jefes_ids), Usuario.rol.has(Rol.nombre == "Jefe de Servicio")).all()
        for jefe in jefes:
            jefe.sector_id = sector.id
    
    db.session.commit()
    return sector
    