from calculadora.resta import restar
from calculadora.division import dividir
from calculadora.suma import sumar
from calculadora.multiplicacion import multiplicar

def main():
    while True:
        print("Seleccione una operación:")
        print("+. Sumar")
        print("-. Restar")
        print("*. Multiplicar")
        print("/. Dividir")
        print("0. Salir")

        operador = input("Ingrese un opcion: ")
        if operador == "0":
            print("Saliendo de la calculadora.")
            break
        
        try:
            op1 = float(input("Ingrese el primer número: "))
            op2 = float(input("Ingrese el segundo número: "))
        except ValueError:
            print("Error: Debe ingresar solo números.")
            continue


        if operador == "+":
            print("El resultado de la suma es:" + str(sumar(op1, op2)))
        elif operador == "-":
            print("El resultado de la resta es:" + str(restar(op1, op2)))
        elif operador == "*":
            print("El resultado de la multiplicación es:" + str(multiplicar(op1,op2)))
        elif operador == "/":
            print("El resultado de la división es:" + str(dividir(op1, op2)))
        else:
            print("Operación no válida. Intente de nuevo.")


main() #para ejecutar la funcion