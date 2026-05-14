class Enemy:
    type_enemy= str
    healt_point= 10
    damage_attack=1

    def __init__(self,type_enemy,healt_points=10,damage_points=1):
        self.__type_enemy=type_enemy
        self.damage_attack=damage_points
        self.healt_point=healt_points
        


    def talk(self):
        print(f"hi i'm a {self.__type_enemy} !!")

    def get_type_enemy(self):
        return self.__type_enemy
    
    def attack(self):
        print(f"The {self.__type_enemy} attacks with {self.damage_attack} damage points")

    def special_attack(self):
        print(f"The {self.__type_enemy} has no special attack!")

    def get_healt_points(self):
        return self.healt_point
    



