from nanogame import *
import random   #: 8

circle(200, 300, 50, "#ffcc00")   #: 1-1
circle(0, 0, 50, "#ff0000")   #: 2-2
#: 5
background("#87ceeb")

#: 3
sun = circle(0, 0, 50, "#ffd700")
sun.top = 10
sun.right = screen.width - 10

grass = rect(200, 0, 400, 120, "#2e8b57")
grass.bottom = screen.height
#: 4

floor = grass.top
text("My world", 170, 60, "#ffffff", size=34)
#: 10

windows = []


def house(x, size, wall):
    window = rect(25, -10, 34, 34, "#bfe6ff")
    windows.append(window)
    h = figure(
        rect(0, 0, 120, 100, wall),
        polygon([(-75, -50), (0, -120), (75, -50)], "#8b4513"),
        rect(-25, 20, 34, 60, "#5d4037", round=4),
        window,
        x=x,
    )
    h.scale = size
    h.bottom = floor
    return h


house(305, 1, "#c0392b")
house(200, 0.6, "#2980b9")
house(35, 0.4, "#8e44ad")
#: 4-8

# The house: wall, roof, door, window
rect(280, floor - 50, 120, 100, "#c0392b")
polygon([(205, floor - 100), (280, floor - 170), (355, floor - 100)],
        "#8b4513")
rect(255, floor - 30, 34, 60, "#5d4037", round=4)
window = rect(305, floor - 60, 34, 34, "#bfe6ff")
#: 9-9

window = rect(25, -10, 34, 34, "#bfe6ff")
house = figure(
    rect(0, 0, 120, 100, "#c0392b"),   # wall
    polygon([(-75, -50), (0, -120), (75, -50)], "#8b4513"),   # roof
    rect(-25, 20, 34, 60, "#5d4037", round=4),   # door
    window,
    x=280,
)
house.bottom = floor
#: 4

sprite("🌳", 105, floor - 48, size=110)
line(0, floor, 400, floor, "#1e6b41", thick=4)
#: 5

circle(90, 150, 30, "#ffffffb0")
circle(130, 140, 40, "#ffffffb0")
circle(170, 150, 30, "#ffffffb0")
#: 6

hill = circle(150, screen.height + 40, 300, "#57b96b")
hill.layer = -1
#: 7

wait(1)
sun.color = "#ff8c00"
background("#f4a582")
wait(1)
sun.hide()
background("#101030")
window.color = "#ffeb3b"   #: 7-9
for window in windows:   #: 10
    window.color = "#ffeb3b"   #: 10
sprite("🌙", 340, 60, size=70)
#: 8

for i in range(60):
    x = random.randint(0, 400)
    y = random.randint(0, 400)
    star = circle(x, y, random.choice([1, 1, 2, 3]), "#ffffff")
    star.layer = -2
