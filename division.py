def dividir(operando, divisor):
    try:
        return operando / divisor
    except ZeroDivisionError:
        return "Error: No se puede dividir por cero."