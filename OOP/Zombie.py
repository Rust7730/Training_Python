import random

from Enemy import Enemy

class Zombie(Enemy):
    def __init__(self,
                type_enemy="Zombie",
                healt_points=10, 
                damage_point=1,
                infectation=10):
        super().__init__(type_enemy, healt_points, damage_point)
        self.infectation=infectation
    
    def talk(self):
        print("*Grumbling*")
    
    def special_attack(self):
        special_works= random.random() < 0.5
        if special_works:
            self.healt_point+=2
            print("The zombie healt points increased!") 
