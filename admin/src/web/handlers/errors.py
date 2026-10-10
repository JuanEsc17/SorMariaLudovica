from dataclasses import dataclass
from flask import render_template, request, jsonify

@dataclass
class HTTPError:
    code: int
    message: str
    description: str

def _build_error_response(code, message, description, detalles=None):
    """
    Funcion auxiliar: si la ruta empieza con '/api/', retorna JSON.
    Si no, renderiza la vista de error HTML.
    """
    if request.path.startswith('/api/'):
        cuerpo = {
            "code": code,
            "message": message,
            "description": description
        }
        if detalles:
            cuerpo["detalles"] = detalles
        return jsonify({"error": cuerpo}), code
    
    error_info = HTTPError(
        code=code,
        message=message,
        description=description
    )
    return render_template('error.html', error=error_info), code

def not_found(error=None):
    """Respuesta 404 cuando la ruta no existe."""
    return _build_error_response(404, 'Pagina no encontrada', 'La pagina solicitada no existe.')

def unauthorized(error=None):
    """Respuesta 401 cuando el usuario no esta autenticado o no tiene permisos para acceder a un recurso."""
    return _build_error_response(401, 'No autorizado', 'No tenes permiso para acceder a esta pagina.')

def internal_server_error(error=None):
    """Respuesta 500 cuando ocurre un error inesperado en el servidor."""
    return _build_error_response(500, 'Error interno del servidor', 'Ocurrio un error inesperado en el servidor.')

def forbidden(error=None):
    """Respuesta 403 cuando el usuario no tiene permisos para acceder a un recurso."""
    return _build_error_response(403, 'Prohibido', 'No tenes permiso para acceder a esta pagina.')

def bad_request(description='Los datos enviados no son validos.', detalles=None):
    """Respuesta 400 para datos de entrada invalidos, con el detalle de cada error."""
    return _build_error_response(400, 'Solicitud invalida', description, detalles)

def conflict(description='El recurso entra en conflicto con el estado actual.'):
    """Respuesta 409 cuando la operación choca con algo que ya existe (ej. comida ya entregada)."""
    return _build_error_response(409, 'Conflicto', description)

