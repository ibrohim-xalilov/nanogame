from nanogame import *
import math   #: 8
import random   #: 2

background("#1d2b53")
ground = rect(200, 0, 400, 120, "#5d4037")
ground.bottom = screen.height
floor = ground.top
#: 5


class Score(Figure):
    def __init__(self):
        self.label = text("0", 0, 0, size=36)
        super().__init__(self.label)
        self.x = 200
        self.y = 50
        self.points = 0

    def add(self, n):
        self.points += n
        self.label.text = self.points
        self.scale = 1.4
        self.animate(scale=1, seconds=0.3, ease=Ease.BACK)
#: 6


class Hero(Figure):
    def __init__(self):
        super().__init__(
            rect(0, 0, 40, 48, "#ffcc00", round=10),
            circle(9, -8, 5, "#ffffff"),
            circle(11, -8, 2, "#000000"),
        )
        self.x = 80
        self.bottom = floor
        self.vy = 0
        self.dead = False   #: 7

    def update(self):
#: 7
        if self.dead:
            return
#: 6
        if keys.left and self.left > 0:
            self.x -= 4
            self.flip = True
        if keys.right and self.right < screen.width:
            self.x += 4
            self.flip = False
        if keys.a and self.bottom >= floor:
            self.vy = -13
            sound(Sound.JUMP)
        self.vy += 0.7
        self.y += self.vy
        if self.bottom > floor:
            self.bottom = floor
            self.vy = 0
#: 7

    def hit(self):
        self.dead = True
        sound(Sound.LOSE)
        vibrate(0.3)
        self.animate(angle=90, opacity=0.4, seconds=0.5)


class Enemy(Figure):
    def __init__(self, *parts):
        super().__init__(*parts)
        self.x = 440
        self.bottom = floor
        self.speed = 3

    def update(self):
        self.x -= self.speed
        if self.right < 0:
            self.remove()
        elif self.touches(hero) and not hero.dead:
            hero.hit()

    def on_tap(self):
        sound(Sound.POP)
        score.add(1)
        self.remove()


class Spike(Enemy):
    def __init__(self):
        super().__init__(polygon([(-20, 17), (0, -17), (20, 17)], "#e0e0e0"))
#: 1


class Frog(Figure):   #: 1-6
    def __init__(self, x):   #: 1-6
class Frog(Enemy):   #: 7
    def __init__(self):   #: 7
        super().__init__(
            circle(0, 0, 18, "#2ecc71"),
            circle(-7, -14, 6, "#ffffff"),
            circle(7, -14, 6, "#ffffff"),
            circle(-7, -14, 3, "#000000"),
            circle(7, -14, 3, "#000000"),
        )
        self.x = x   #: 1-6
        self.bottom = floor   #: 1-6
        self.speed = random.choice([1, 2, 3])   #: 2-6
        self.vy = 0   #: 3
#: 2

    def update(self):
#: 2-6
        self.x -= self.speed
        if self.right < 0:
            self.remove()
#: 3
        if self.bottom >= floor and every(1.2):
            self.vy = -10
        self.vy += 0.6
        self.y += self.vy
        if self.bottom > floor:
            self.bottom = floor
            self.vy = 0
        super().update()   #: 7
#: 4-6

    def on_tap(self):
        sound(Sound.POP)
        score.add(1)   #: 5-6
        self.remove()
#: 8


class Bat(Enemy):
    def __init__(self):
        super().__init__(
            polygon([(-26, -6), (-10, -14), (0, -4), (10, -14), (26, -6), (0, 10)], "#b26bd6"),
            circle(-4, -2, 2, "#ff0000"),
            circle(4, -2, 2, "#ff0000"),
        )
        self.home = floor - random.randint(90, 160)
        self.time = 0

    def update(self):
        self.time += 0.08
        self.y = self.home + math.sin(self.time) * 30
        super().update()
#: 1


#: 1-1
Frog(100)
Frog(200)
Frog(300)
#: 5
score = Score()
hero = Hero()   #: 6
#: 8

hello = text("← → walk · Z jump · tap the enemies", 200, 300, size=20)
wait_tap()
hello.remove()
#: 2

while frame():
#: 2-6
    if every(1):
        Frog(440)
#: 7
    if every(1.3):
        kind = random.choice([Spike, Frog])   #: 7-7
        kind = random.choice([Spike, Frog, Bat])   #: 8
        kind()
    if hero.dead:
        break
#: 8

text("Game over", 200, 300, size=44)
