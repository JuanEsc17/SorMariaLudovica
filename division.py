def dividir(operando, divisor):
    try:
        return operando / divisor
    except ZeroDivisionError:
        return "Error: No se puede dividir por cero."

input_operando = float(input("Ingrese el operando: "))
input_divisor = float(input("Ingrese el divisor: "))

print(dividir(input_operando, input_divisor))