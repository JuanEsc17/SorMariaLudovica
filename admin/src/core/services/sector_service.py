import math
from src.core.database import db
from src.core.models.Sector import Sector
from src.core.models.Usuario import Usuario
from src.core.models.ConfiguracionSistema import ConfiguracionSistema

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
