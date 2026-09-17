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