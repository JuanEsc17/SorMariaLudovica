from dataclasses import dataclass
from flask import render_template, request, jsonify

@dataclass
class HTTPError:
    code: int
    message: str
    description: str

def _build_error_response(code, message, description):
    """
    Funcion auxiliar: si la ruta empieza con '/api/', retorna JSON.
    Si no, renderiza la vista de error HTML.
    """
    if request.path.startswith('/api/'):
        return jsonify({
            "error": {
                "code": code,
                "message": message,
                "description": description
            }
        }), code
    
    error_info = HTTPError(
        code=code,
        message=message,
        description=description
    )
    return render_template('error.html', error=error_info), code

def not_found(error=None):
    return _build_error_response(404, 'Pagina no encontrada', 'La pagina solicitada no existe.')

def unauthorized(error=None):
    return _build_error_response(401, 'No autorizado', 'No tenes permiso para acceder a esta pagina.')

def internal_server_error(error=None):
    return _build_error_response(500, 'Error interno del servidor', 'Ocurrio un error inesperado en el servidor.')

def forbidden(error=None):
    return _build_error_response(403, 'Prohibido', 'No tenes permiso para acceder a esta pagina.')