'''
A = 90 - 100

B = 80 - 89

C = 70-79

D = 60 - 69

F = 0 - 59
'''

grade = int(input("what is your score"))
if grade >100:
    print ("are u Marcelo or what!!!?")
elif  100< grade >= 90:
    print("u have A")
elif grade <90 and grade >= 80:
    print("u have B")
elif grade <80 and grade >= 70:
    print("u have C")
elif grade <70 and grade >= 60:
    print("u have D")
elif grade <60 and grade >= 0:
    print("u have F")

elif grade <0:
    print("wtf just happend")