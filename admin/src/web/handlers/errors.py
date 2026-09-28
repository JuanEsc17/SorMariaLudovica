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

def not_found(error):
    description = getattr(error, 'description', 'La pagina solicitada no existe.')
    return _build_error_response(
        code=404,
        message='Pagina no encontrada',
        description=description
    )

def unauthorized(error):
    description = getattr(error, 'description', 'No tenes permiso para acceder a esta pagina.')
    return _build_error_response(
        code=401,
        message='No autorizado',
        description=description
    )

def internal_server_error(error):
    description = getattr(error, 'description', 'Ocurrio un error inesperado en el servidor.')
    return _build_error_response(
        code=500,
        message='Error interno del servidor',
        description=description
    )