from src.core.models.Pedido import Pedido

def list_requests(sector_id, filters):
    query = Pedido.query.filter(Pedido.sector_id == sector_id)

    if filters.get("estado"):
        query = query.filter(Pedido.estado == filters["estado"])
    if filters.get("fecha_desde"):
        query = query.filter(Pedido.fecha_hasta >= filters["fecha_desde"])
    if filters.get("fecha_hasta"):
        query = query.filter(Pedido.fecha_desde <= filters["fecha_hasta"])
    #falta agregar a requestdetail comida y menú filtran sobre RequestDetail (join o exists)

    query = query.order_by(Pedido.created_at.desc())
    page = query.paginate(page=filters["page"], per_page=filters["per_page"])

    return {
        "items": [serialize_request(r) for r in page.items], #esta en pedido detalle
        "total": page.total,
        "page": page.page,
        "pages": page.pages,
    }