from dataclasses import dataclass
from flask import render_template, request, jsonify,current_app

@dataclass
class HTTPError:
    code: int
    message: str
    description: str

def _build_error_response(code, message, description, details=None):
    """
    Funcion auxiliar: si la ruta empieza con '/api/', retorna JSON.
    Si no, renderiza la vista de error HTML.
    """
    if code >= 500:
        current_app.logger.error("Error %s en %s: %s", code, request.path, description)
    elif code in (401, 403):
        current_app.logger.warning("Acceso denegado (%s) en %s", code, request.path) 
           
    if request.path.startswith('/api/'):
        body = {"code": code, "message": message, "description": description}
        if details:
            body["details"] = details
        return jsonify({"error": body}), code

    error_info = HTTPError(code=code, message=message, description=description)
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

def bad_request(error=None, description='Los datos enviados no son validos.', details=None):
    return _build_error_response(400, 'Solicitud invalida', description, details)

def method_not_allowed(error=None):
    return _build_error_response(405, 'Metodo no permitido', 'El metodo HTTP no esta permitido en esta ruta.')

def conflict(error=None, description='El recurso entra en conflicto con el estado actual.'):
    return _build_error_response(409, 'Conflicto', description)