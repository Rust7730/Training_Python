from Enemy import Enemy
from Zombie import Zombie
from Ogre import Ogre

def battle(e1:Enemy, e2:Enemy):
    print("The battle begins!")
    e1.talk()
    e2.talk()

    while e1.get_healt_points() > 0 and e2.get_healt_points() > 0:
        print("\n----New round!----")
        e1.special_attack()
        e2.special_attack()

        print(f"{e1.get_type_enemy()} has {e1.get_healt_points()} health points left.")
        print(f"{e2.get_type_enemy()} has {e2.get_healt_points()} health points left.")


        e1.attack()
        e1.healt_point -= e2.damage_attack

        e2.attack()
        e2.healt_point -= e1.damage_attack



        if e1.get_healt_points() <= 0:

            print("\n----The battle is over!----")
            print(f"{e1.get_type_enemy()} has been defeated!")
            break
        if e2.get_healt_points() <= 0:
            print("\n----The battle is over!----")
            print(f"{e2.get_type_enemy()} has been defeated!")
            break


zombie=Zombie("zombie",20,2)
ogre=Ogre("ogre",20,4)

battle(zombie, ogre)