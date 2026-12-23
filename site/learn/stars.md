# Catch the stars
Your first game: stars fall, and you catch them in a basket. The game loop, touch, collisions, points and lives.

Stars fall from the sky and you catch them with your finger, or with the mouse on a computer. Miss three and the game is over. After every step you have a program that runs.

You need to know how to put things on the screen. If that is new, do [Draw a scene](/learn/scene/) first.

## The sky and the basket

[[1]]

A dark sky and a basket near the bottom. `basket` is a name, because next we will move it.

> **Try it.** Change the basket to a bucket: 🪣. Add a moon to the sky.

## Follow the finger

[[2 touch@10-90:300,500 at=5,40]]

Press anywhere: the basket jumps to that place and follows your finger.

- `while frame():` is the game loop. What is inside it runs 60 times a second. Every game has this line.
- `touch.down` is true while a finger is on the screen.
- `touch.x` is where the finger is.

> **Try it.** Let the basket go up and down as well, with `touch.y`. Then put it back.

## Make it smooth

[[3 touch@10-90:340,500 at=5,14,40]]

Press far from the basket. Before, it was there at once. Now it slides.

`basket.glide(x, y)` moves a thing smoothly to a place. You may call it in every frame: it starts again from where the basket is now. We do not want to go up or down, so we give it the y it already has: `basket.y`.

> **Try it.** Say how many seconds it takes: `basket.glide(touch.x, basket.y, 0.1)` is quick, 0.6 is heavy. Which one is better for the game?

## A star falls

[[4 at=20,60,100]]

A star falls through the screen and is gone.

`star.y += 4` moves it 4 down in every frame. That is 240 in a second, because there are 60 frames in one.

> **Try it.** Make it slower. Make it fall at a slant: change `star.x` too.

## Catch it

[[5 touch@10-400:200,500 at=100,200]]

When the star touches the basket you hear a coin, and the star starts again at the top in another place. If you miss it, it starts again too.

- `star.touches(basket)` is true when the two touch.
- `sound(Sound.COIN)` plays a sound that comes with nanogame. There are more in the [list of sounds](/reference/sound/), for example `Sound.POP` and `Sound.LASER`.
- `random.randint(20, 380)` is a number picked by luck. 20 and 380 keep the star inside the screen.

No sound? Browsers start silent. Click the page once.

> **Try it.** Let the star turn while it falls: `star.angle += 3`.

## Many stars

[[6 at=50,200]]

A new star every 0.8 seconds. The ones you catch disappear.

- `stars = group()` is a place for many things of one kind. `stars.add(...)` puts one in.
- `every(0.8)` is true once every 0.8 seconds.
- `for star in stars:` does the same for each star.
- `star.remove()` takes a star off the screen and out of the group.

A star starts at y -20, above the screen, so it does not pop up out of nowhere.

> **Try it.** Make the stars come more often. Let other things fall as well: `random.choice(["⭐", "🌟", "💎"])` in place of `"⭐"`.

## Points and lives

[[7 touch@10-900:240,500 at=200,3000]]

Catch a star and the number grows. Miss one and a heart goes. After three the game ends.

- `points` and `lives` are numbers the program remembers. `score` and `hearts` are the words you see. When a number changes, change the words too: `score.text = points`.
- `"❤️" * lives` is a heart, as many times as there are lives.
- `break` leaves the loop. What is written after the loop comes next: the sad sound and "Game over".

To play again, press **R** or "Run again" on the page.

> **Try it.** Make it harder as you go. Put the 4 in a variable called `speed`, and make it grow a little with every star you catch.

## Start when you are ready

[[8 seed=38 tap@20 touch@60-200:341,500 touch@210-300:231,500 touch@310-420:66,500 at=10,400]]

`wait_tap()` waits until somebody taps the screen, so the game does not begin while you are still reaching for the mouse.

The two lines with `score.size` make the number jump when it changes. It becomes big at once, and `animate` brings it back to 32 in 0.3 seconds. `Ease.BACK` makes it go a little too far and come back. The [list of eases](/reference/ease/) has the others.

> **When to use glide and animate.** They are for effects: a number that jumps, a basket that slides. A star that falls or a hero who jumps should move by a speed you add in the loop, like `star.y += 4`. Then it can hit something on the way and stop.

**Your first game is ready.** Show it to somebody.

## Make it yours

- Bombs fall too: 💣. Catch one and you lose a life, with `sound(Sound.EXPLODE)` and `vibrate()`.
- Move the basket by tilting the phone: `basket.x += tilt.x * 10`. On a computer, hold A and D.
- Play a tune at the start: `melody("C4 E4 G4 C5", tempo=240)`.
