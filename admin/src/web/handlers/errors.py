"""Módulo de manejo de errores HTTP para la aplicación Flask.
Proporciona funciones para generar respuestas HTTP con códigos de estado y mensajes de error apropiados."""
from dataclasses import dataclass
from flask import render_template, request, jsonify, current_app


@dataclass
class HTTPError:
    """Clase para representar un error HTTP con código, mensaje y descripción."""
    code: int
    message: str
    description: str


def _resolver_descripcion_y_detalles(error, description, default_desc, details=None):
    """Normaliza la descripción y los detalles resolviendo llamadas manuales y excepciones."""
    desc_final = default_desc

    if description and description != default_desc:
        desc_final = description
    elif isinstance(error, str) and error.strip():
        desc_final = error.strip()
    elif error is not None and hasattr(error, 'description') and error.description:
        desc_final = str(error.description)

    detalles_final = details
    if detalles_final is None and hasattr(error, 'data') and isinstance(error.data, dict):
        detalles_final = error.data.get('details')

    return desc_final, detalles_final


def _build_error_response(code, message, description, details=None):
    """
    Funcion auxiliar: si la ruta empieza con '/api/', retorna JSON unificado.
    Si no, renderiza la vista de error HTML.
    """
    if code >= 500:
        current_app.logger.error("Error %s en %s: %s", code, request.path, description)
    elif code in (401, 403):
        current_app.logger.warning("Acceso denegado (%s) en %s", code, request.path)
    elif code in (400, 409):
        current_app.logger.info("Solicitud rechazada (%s) en %s: %s", code, request.path, description)
           
    if request.path.startswith('/api/'):
        body = {
            "code": code,
            "message": message,
            "description": description
        }
        if details is not None:
            body["details"] = details
        return jsonify({"error": body}), code

    error_info = HTTPError(code=code, message=message, description=description)
    return render_template('error.html', error=error_info), code


def not_found(error=None, description='La pagina solicitada no existe.', details=None):
    """Respuesta 404 cuando la ruta no existe."""
    desc, det = _resolver_descripcion_y_detalles(error, description, 'La pagina solicitada no existe.', details)
    return _build_error_response(404, 'Pagina no encontrada', desc, det)


def unauthorized(error=None, description='Debe iniciar sesion o el token es invalido o expiro.'):
    """Respuesta 401 cuando el usuario no está autenticado o el token no es válido."""
    desc, _ = _resolver_descripcion_y_detalles(error, description, 'Debe iniciar sesion o el token es invalido o expiro.')
    return _build_error_response(401, 'No autorizado', desc)


def internal_server_error(error=None):
    """Respuesta 500 cuando ocurre un error inesperado en el servidor."""
    return _build_error_response(500, 'Error interno del servidor', 'Ocurrio un error inesperado en el servidor.')


def forbidden(error=None, description='No tenes permiso para acceder a esta pagina.', details=None):
    """Respuesta 403 cuando el usuario no tiene permisos para acceder a un recurso."""
    desc, det = _resolver_descripcion_y_detalles(error, description, 'No tenes permiso para acceder a esta pagina.', details)
    return _build_error_response(403, 'Prohibido', desc, det)


def bad_request(error=None, description='Los datos enviados no son validos.', details=None):
    """Respuesta 400 cuando la solicitud es inválida o los datos enviados no son válidos."""
    desc, det = _resolver_descripcion_y_detalles(error, description, 'Los datos enviados no son validos.', details)
    return _build_error_response(400, 'Solicitud invalida', desc, det)


def method_not_allowed(error=None):
    """Respuesta 405 cuando el metodo HTTP no esta permitido en la ruta."""
    return _build_error_response(505, 'Metodo no permitido', 'El metodo HTTP no esta permitido en esta ruta.')

def conflict(error=None, description='El recurso entra en conflicto con el estado actual.', details=None):
    """Respuesta 409 cuando el recurso entra en conflicto con el estado actual."""
    desc, det = _resolver_descripcion_y_detalles(error, description, 'El recurso entra en conflicto con el estado actual.', details)
    return _build_error_response(409, 'Conflicto', desc, det)


