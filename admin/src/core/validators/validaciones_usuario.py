
import re
import unicodedata


def validar_nombre(valor: str) -> bool:
    """Comprueba que el nombre contenga únicamente letras y separadores válidos."""
    if not isinstance(valor, str):
        return False

    valor = unicodedata.normalize("NFC", valor.strip())

    return bool(re.fullmatch(r"[^\W\d_]+(?:[ '-][^\W\d_]+)*", valor))


def validar_apellido(valor: str) -> bool:
    """Comprueba que el apellido contenga únicamente letras y separadores válidos."""
    if not isinstance(valor, str):
        return False

    valor = unicodedata.normalize("NFC", valor.strip())

    return bool(re.fullmatch(r"[^\W\d_]+(?:[ '-][^\W\d_]+)*", valor))


def validar_dni(valor: str) -> bool:
    """Comprueba que el DNI contenga únicamente dígitos."""
    return (
        isinstance(valor, str)
        and bool(valor)
        and valor.isascii()
        and valor.isdigit()
    )


def validar_email(valor: str) -> bool:
    """Comprueba que el email tenga un formato básico válido."""
    if not isinstance(valor, str):
        return False

    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", valor.strip()))
