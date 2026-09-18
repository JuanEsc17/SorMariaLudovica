from dataclasses import dataclass
from flask import render_template

@dataclass
class HTTPError:
    code: int
    message: str
    description: str

def not_found(error):
    error_info = HTTPError(
        code=404,
        message='Página no encontrada',
        description='Lo sentimos, la página que estás buscando no existe.'
    )
    return render_template('error.html', error=error_info), 404

def unauthorized(error):
    error_info = HTTPError(
        code=401,
        message='No autorizado',
        description='No tenés permiso para acceder a esta página.'
    )
    return render_template('error.html', error=error_info), 401

def internal_server_error(error):
    error_info = HTTPError(
        code=500,
        message='Error interno del servidor',
        description='Ocurrió un error inesperado en el servidor.'
    )
    return render_template('error.html', error=error_info), 500