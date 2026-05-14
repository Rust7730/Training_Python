def fulname (first_name,last_name,age):
    users={
        "first_name":first_name,
        "last_name": last_name,
        "age": age
        }
    return users



f_n=input("Ingresa tu nombre ")
l_n=input("Ingresa tu apellido ")
age=int(input("Ingresa tu edad "))

register= fulname(f_n,l_n,age)


print(register)