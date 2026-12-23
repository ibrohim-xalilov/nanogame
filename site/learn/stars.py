from nanogame import *
import random   #: 5

background("#0b1026")
basket = sprite("🧺", 200, 0, size=70)
basket.bottom = screen.height - 20
star = sprite("⭐", 200, 0, size=36)   #: 4-5
stars = group()   #: 6
#: 7

points = 0
lives = 3
score = text("0", 200, 40, size=32)
hearts = text("❤️❤️❤️", 200, 80, size=20)
#: 8

hello = text("Tap to start", 200, 350, size=28)
wait_tap()
hello.remove()
#: 2

while frame():
    if touch.down:
        basket.x = touch.x   #: 2-2
        basket.glide(touch.x, basket.y)   #: 3
#: 4-5
    star.y += 4
#: 5-5
    if star.touches(basket):
        sound(Sound.COIN)
        star.y = 0
        star.x = random.randint(20, 380)
    elif star.top > screen.height:
        star.y = 0
        star.x = random.randint(20, 380)
#: 6

    if every(0.8):
        stars.add(sprite("⭐", random.randint(20, 380), -20, size=36))
    for star in stars:
        star.y += 4
        if star.touches(basket):
            star.remove()
            sound(Sound.COIN)
            points += 1   #: 7
            score.text = points   #: 7
            score.size = 44   #: 8
            score.animate(size=32, seconds=0.3, ease=Ease.BACK)   #: 8
        elif star.top > screen.height:
            star.remove()
#: 7
            lives -= 1
            hearts.text = "❤️" * lives
            sound(Sound.HIT)

    if lives == 0:
        break

sound(Sound.LOSE)
text("Game over", 200, 350, size=44)
