"""Armado de respuestas CSV para las exportaciones de la API."""
import csv
import io

from flask import Response


def respuesta_csv(nombre_archivo, encabezados, filas):
    """
    Devuelve una respuesta HTTP con un archivo CSV para descargar.

    Args:
        nombre_archivo: nombre sugerido del archivo.
        encabezados: lista con los nombres de las columnas.
        filas: lista de listas, en el mismo orden que los encabezados.
    """
    buffer = io.StringIO()
    escritor = csv.writer(buffer)
    escritor.writerow(encabezados)
    escritor.writerows(filas)

    # El BOM (﻿) hace que Excel detecte UTF-8 y muestre bien tildes y ñ.
    contenido = "﻿" + buffer.getvalue()
    return Response(
        contenido,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nombre_archivo}"'},
    )
  