# Monsters with a life of their own
Make your own kinds of things with class: every monster knows how it looks, how it moves and what happens when you tap it.

We go back to the hero and the spikes, and add a frog that hops and a bat that flies in waves. Each of them will look after itself, so the game loop stays tiny.

You need [Jump over the spikes](/learn/jumper/) before this one. What is new is `class`.

## A class is a mold

[[1]]

Three frogs from one description.

A **class** is like a cookie cutter: it says what a frog is like. `Frog(100)` cuts one out. You can make as many as you want, and each is a frog of its own.

- `class Frog(Figure):` says that a frog is a figure. All that a figure can do, a frog can do too: `x`, `angle`, `touches`, `glide` and the rest.
- `__init__` runs when a frog is born. What you write in `Frog(100)` arrives in it as `x`.
- `self` is "me": the one frog that is being born now. `self.x = x` means "my x is this".
- `super().__init__(...)` gives the parts to the figure, the same as in `figure(...)`.

> **Try it.** Give the frog a mouth. Then let every frog have its own color: `def __init__(self, x, color):` and `Frog(100, "#2ecc71")`.

## It moves by itself

[[2 at=60,150]]

A new frog every second, and each walks at its own speed.

`update` is a special name. Write it in your class, and nanogame calls it in every frame, for every frog. You never call it yourself.

`self.speed` belongs to one frog. Ten frogs have ten speeds.

And look at the loop: it only makes frogs. Moving them is their own job now.

> **Try it.** Let the frogs turn as they go: `self.angle -= 3`.

## It hops

[[3 at=60,150]]

This is the jump from the last lesson: a speed and gravity. Only now the speed is `self.vy`, because every frog has its own.

Inside a class, `every(1.2)` is a separate clock for each frog. They do not all hop at the same moment.

> **Try it.** Make some frogs jump higher: pick the power of the jump by luck in `__init__`.

## Tap it

[[4 at=150]]

Tap a frog: pop, and it is gone.

`on_tap` is the second special name. nanogame calls it when somebody taps this thing. If two are on top of each other, only the front one gets the tap.

> **Try it.** Let the frog shrink instead of disappearing: `self.animate(scale=0, seconds=0.2)` in place of `self.remove()`.

## The score is a thing too

[[5 at=150]]

Tap a frog and the number grows.

`add` is a command we made up ourselves. A command inside a class is called a **method**. `score.add(1)` means: score, add 1 to yourself. The score knows its own points, changes its own words, and jumps a little.

So the frog does not need to know how points are counted. It only says that there is one more.

> **Try it.** Fast frogs are harder to tap. Give more points for them: `score.add(self.speed)`.

## The hero

[[6 right@5-30 a@110-114 at=60,126]]

The hero from the last lesson, moved into a class. It is the same code, with `self` in front of what belongs to the hero.

The frogs walk through the hero for now. That is the next step.

Jumping is only on Z now, because a tap is for frogs.

> **Try it.** Make a second hero. Why do both of them move?

## What all enemies share

[[7 at=70,3000]]

Now a frog or a spike hurts the hero, and the game ends.

A spike and a frog have a lot in common. They come from the right, they leave on the left, they hurt the hero, and you can tap them. We write all that **once**, in `Enemy`. Then `class Frog(Enemy):` says that a frog is an enemy, and it gets everything an enemy has. This is called **inheritance**.

- `Spike` has only a shape. The rest comes from `Enemy`.
- `Frog` has its own `update`, which takes the place of the one in `Enemy`. `super().update()` says: now do what every enemy does as well.
- `*parts` means "as many parts as you give me".
- `hero.hit()` tells the hero that it was hit. What happens then is up to the hero.

In the loop, `kind` is a class picked from the list, and `kind()` makes a new one of that kind.

> **Try it.** Spikes should not be so easy to get rid of. Give `Spike` its own `on_tap` that only plays `Sound.CLICK`.

## A bat, and the whole game

[[8 seed=10 tap@5 a@97-100 at=3,115,3000]]

Adding a monster now takes one class and one word in the list. The rest of the game does not change.

The bat flies in waves. `self.time` grows all the time, and `math.sin` turns it into a number that goes gently from -1 to 1 and back. Times 30, that is how far the bat is from its home height.

> **Try it.** Add a rocket: `class Rocket(Enemy):`, up in the air, with `self.speed = 7`.

## Make it yours

- A coin, `class Coin(Figure):`, that gives 5 points when the hero touches it. It is not an enemy, so it does not inherit from `Enemy`.
- A boss that needs three taps: `self.taps = 3` in `__init__`, one less in every `on_tap`.
- Write Catch the stars again with classes: `Star`, and `Bomb(Star)`.

That was the last lesson. You know enough to make a game of your own. The [reference](/reference/) has every name in nanogame, and [common mistakes](/reference/mistakes/) helps when something does not work.
