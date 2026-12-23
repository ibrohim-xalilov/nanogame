# Draw a scene
Where things go on the screen, shapes, colors, what is in front of what, and your own shapes. No loop and no movement yet.

Before the first game, meet the screen. You will start with one circle and end with a small village where night falls.

## The screen is a grid

[[1]]

A yellow circle. The numbers say where it is, how big it is, and what color.

- `x` goes from left to right: the left edge is 0, the right edge is 400.
- `y` goes from the top **down**: the top is 0 and it grows towards the bottom. In math class it is the other way round.
- The third number is the radius: from the middle of the circle to its edge.

The screen is always 400 wide. How high it is depends on the window, so ask for it: `screen.height`.

> **Try it.** Put the circle in the middle of the screen: 200 and `screen.height / 2`. Then draw three circles in a column, like a traffic light.

## x and y are the middle

[[2]]

Only a quarter of the circle is on the screen. That is because `x` and `y` are the **middle** of a thing. The middle is in the corner, and the rest of the circle is outside.

This is true for almost everything: circles, rectangles, words and pictures.

> **Try it.** Draw `rect(200, 300, 100, 60, "#00aaff")`. At which x is its left edge? (200 - 100 / 2 = 150.)

## Place things by their edges

[[3]]

A sun in the corner and grass at the bottom, with no arithmetic. Every thing has four edges, `left`, `right`, `top` and `bottom`, and you can set them. `grass.bottom = screen.height` says: the bottom of the grass is at the bottom of the screen.

To set an edge later, the thing needs a name. That is what `sun = ...` and `grass = ...` are for.

> **Try it.** Put a circle in each of the four corners.

## Shapes

[[4]]

A house with a door and a window, a tree, and a title.

- `rect(x, y, width, height, color)` is a rectangle. `round=4` makes its corners round.
- `polygon([(x1, y1), (x2, y2), (x3, y3)], color)` is a shape made of corners. Here it is the roof.
- `line(x1, y1, x2, y2, color, thick=4)` goes from one point to another.
- `text("My world", x, y, color, size=34)` writes words. The words come first.
- `sprite("🌳", x, y, size=110)` draws an emoji. The emoji comes first.

The top of the grass got the name `floor`. The house and the tree count up from it, so they stand on the ground in a window of any height.

> **Try it.** Draw a snowman: three circles on top of each other, two eyes, and a carrot nose made with `polygon`.

## Colors

[[5]]

A blue sky, and a cloud you can see through.

A color is `#` and six signs. They are three pairs: red, green and blue. Each pair goes from `00` (none) to `ff` (all of it). So `"#ff0000"` is red, `"#ffffff"` is white and `"#000000"` is black. You do not have to know the codes: search the web for "color picker" and copy one.

Two more signs at the end say how solid the color is: `"#ffffffb0"` is white that lets some sky through. `ff` is solid and `00` cannot be seen at all.

`background("#87ceeb")` colors the whole screen, behind everything.

> **Try it.** Look where the circles of the cloud cross. Why is it whiter there? Make the cloud thinner with `40` at the end.

## What is in front

[[6]]

A green hill **behind** the house.

Things are like paper on a table: what you make later lies on top. The hill was made last, so it would cover the house. `hill.layer = -1` puts it behind. Everything is on layer 0 until you say something else, and a bigger layer is in front.

You could also write the hill earlier in the program. Layers are for the times when you cannot: a cloud that comes in the middle of a game must still be behind the birds.

> **Try it.** Take out the line `hill.layer = -1` and look. Then put it back, and put the tree behind the hill (it needs a name first).

## Change things later

[[7 at=30,90,130]]

The sun turns orange, then night falls and a light goes on in the window.

A thing that has a name can be changed after you have made it: `sun.color`, `sun.x`, `sun.r`. `sun.hide()` hides it, `sun.show()` brings it back, and `sun.remove()` takes it away for good.

`wait(1)` waits for one second. Without it everything would happen at once, and you would see only the night.

> **Try it.** Let the morning come: wait again, then bring back the blue sky and the sun.

## Many things: a loop and some luck

[[8 at=130]]

Sixty stars, in other places every time you run it.

- `for i in range(60):` does what is inside it 60 times.
- `random.randint(0, 400)` is a whole number from 0 to 400, picked by luck.
- `random.choice([1, 1, 2, 3])` picks one from the list. 1 is in it twice, so small stars come more often.

The stars are made last, so they need `layer = -2`: behind the hill, which is on -1.

> **Try it.** Plant a forest of small trees with `for`: `sprite("🌲", ...)` with a random x and a random size.

## Your own shape

[[9 at=20]]

The scene looks the same, but now the house is **one thing**.

`figure(...)` puts parts together. The numbers inside it count from the middle of the house, not from the corner of the screen: (0, 0) is the middle of the wall. After that the whole house moves together when you write `house.x = 100`. It can turn with `house.angle = 8` and grow with `house.scale = 1.5`.

The window has its own name because we need it later, to turn the light on.

> **Try it.** Turn the house by 8 and make it half as big. Then write `house.copy(x=100)`.

## Your own command

[[10 at=20,130]]

Three houses in three colors, one of them near and two far away.

`def house(x, size, wall):` makes a new command, like `circle` but your own. What is inside it runs each time you write `house(...)`. `x`, `size` and `wall` are what you give it, so every house can be different. `return h` gives the finished house back, to use it later: `home = house(305, 1, "#c0392b")`.

Every window goes into the list `windows`. At night the loop turns them all on.

> **Try it.** Build a street of five houses with `for` and random colors. Turn on only some of the windows.

## Now draw your own

No more steps here. Draw your yard, space, or the bottom of the sea. Try to use:

- four kinds of shapes
- a thing placed by its edge
- a color you can see through
- a thing behind another one
- many things made with `for`
- your own shape, made with `def` and `figure`, more than once
- one change at the end, with `wait`
