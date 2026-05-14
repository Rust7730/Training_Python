import random

from Enemy import Enemy

class Ogre(Enemy):
    def __init__(self,
                type_enemy="Ogre",
                healt_points=20, 
                damage_attack=4,
                intimidation=15):
        super().__init__(type_enemy, healt_points, damage_attack)
        self.intimidation=intimidation
    
    def talk(self):
        print("*I gonna kill you!!*")


    def special_attack(self):
        special_works= random.random() < 0.2
        if special_works:
            self.damage_attack+=4
            print("The ogre damage points increased!") 
            