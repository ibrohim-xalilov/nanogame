# Jump over the spikes
A game with real jumping: speed, gravity, buttons, and a game that gets faster and faster.

A hero stands on the ground. Spikes come from the right, and coins hang in the air. Jump over the first and catch the second.

This lesson uses the game loop, groups and `every` from [Catch the stars](/learn/stars/), and `figure` from [Draw a scene](/learn/scene/).

## The ground and the hero

[[1]]

Night, some ground, and a yellow hero made of three parts.

`floor` is the top of the ground. The hero will land on it, so we work it out once and use its name everywhere.

> **Try it.** Give the hero a hat or a mouth: one more shape inside `figure`.

## Walk

[[2 right@5-40 left@50-75 at=3,40,70]]

Hold the arrow keys and the hero walks. On a phone there are buttons under the game.

- `keys.left` and `keys.right` are true while the button is held.
- `hero.flip = True` is a mirror: the hero looks the way it walks.
- `and hero.left > 0` stops it at the edge of the screen.

> **Try it.** Run while B is held (the X key): when `keys.b` is true, take steps of 8.

## Jump

[[3 a@10-14 at=12,20,29,40]]

Press Z, the space bar or the screen. The hero shoots up, gets slower, and comes down faster and faster, like a real ball.

This is the most important step of the lesson. The hero now has a **speed**, `vy`: how far it moves down in one frame. Below zero is up.

- `vy = -13` is the jump: all at once, a big speed up.
- `vy += 0.7` is **gravity**. In every frame the speed changes a little towards down. Going up, the hero slows, stops, and then falls.
- `hero.y += vy` moves the hero by its speed.
- When its feet are below the floor, we put it back on the floor and the speed is 0.
- `on_ground` lets it jump only from the ground, not in the air.

> **Try it.** Change -13 to -18 for a high jump. Change 0.7 to 0.3 to jump like on the Moon. Which one is nicer to play?

## Spikes

[[4 right@1-2 at=30,60,86]]

Spikes come from the right. Touch one and the game stops.

- A new spike starts at x 420, outside the screen, so it comes in instead of popping up.
- When `spike.right < 0` it has left the screen. We remove it, or there would be more and more spikes nobody can see.
- `hero.touches(spikes)` asks about the whole group at once.
- `speed` has a name because soon it will change.

> **Try it.** Sometimes send two spikes side by side: `for i in range(random.choice([1, 2])):` and add `i * 40` to every x.

## Coins

[[5 a@80-90 a@175-185 at=40,130]]

Coins hang at different heights. Some you get only with a jump.

`floor - random.randint(60, 170)` is a height above the ground, picked by luck. The number jumps with `animate`, as in the last lesson. It changes nothing in the game, but catching a coin feels better.

> **Try it.** Let a caught coin fly up to the number. Before `coin.remove()`, make a second coin in the same place: `sprite("🪙", coin.x, coin.y, size=30).animate(x=200, y=50, opacity=0, seconds=0.4)`.

## Faster and faster

[[6 a@80-90 a@175-185 at=130]]

Two lines, and a dull game becomes an exciting one. Every 8 seconds everything comes a little faster: easy while you learn, hard when you are good at it.

> **Try it.** Show "Faster!" for a moment when it happens, and let it fade with `animate(opacity=0, seconds=1)`.

## The start and the end

[[7 seed=11 tap@20 a@80-83 a@134-137 a@183-186 a@229-232 a@278-281 at=10,300,3000]]

The game waits for you, and when you hit a spike the hero falls over and fades.

The program ends after "Game over", but the last animation still plays to its end.

> **Try it.** Say how many coins you got under "Game over".

## Make it yours

- A second jump in the air. Count the jumps, and set the count back to 0 on the ground.
- Three lives. When a spike hits, remove the spike and take a life.
- Night turns to day: use `every(20)` to change the `background`.

## One problem

Think of more enemies: a frog that hops, a bat that flies in waves, a slow turtle. Each needs its own `for` and its own `if` in the loop. Soon the loop is 100 lines long, and it is hard to see which line belongs to whom.

There is a better way: let every enemy look after itself. That is the next lesson.
