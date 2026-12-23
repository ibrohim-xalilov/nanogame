# nanogame

**Easy games in Python.** A circle, a loop, and you have a game.

```python
from nanogame import *

ball = circle(200, 100, 30, "#ff9000")
speed = 0

while frame():
    speed += 0.5
    ball.y += speed
    if ball.bottom > screen.height:
        ball.bottom = screen.height
        speed = -15
    if touch.pressed:
        ball.x = touch.x
        sound(Sound.POP)
```

```
pip install nanogame
python game.py
```

The game opens in your browser, in a phone-shaped window. Save the file and it starts again.
There is nothing else to install: nanogame has no dependencies. Python 3.10 or newer.

> nanogame is new (0.x): names may still change between versions.

## What is in it

| | |
|---|---|
| Things to draw | `circle` `rect` `line` `polygon` `text` `sprite` `background` |
| Put together | `figure` `Figure` `group` |
| The loop | `while frame():` `wait` `wait_tap` `every` |
| Input | `touch` `keys` `tilt` |
| Movement | `glide` `animate` with `Ease.BOUNCE`, `Ease.BACK`… |
| Sound | `sound(Sound.COIN)` `tone` `melody` `music` `vibrate` |

- The screen is always 400 wide; `screen.height` depends on the window. `x`, `y` are the middle of a thing.
- `sprite` draws an emoji, or a picture next to your program: `sprite("cat.png", 200, 300)`.
- Colors are `"#rrggbb"`, or `"#rrggbbaa"` to see through.

[examples/](https://github.com/ibrohim-xalilov/nanogame/tree/main/examples) has 15 games and scenes to run and change.

## In the browser window

- The mouse is the finger. The arrow keys, Z (A) and X (B) are the buttons, W A S D tilt the phone.
- **Run again** (or R) starts the game again, **Stop** stops it.
- Close the page, or press Ctrl+C in the terminal, to finish.
- Browsers start silent: click once to hear the game.

The page is served only to your own computer (127.0.0.1).

## Checking games without a window

```
python -m nanogame check examples/*.py
```

plays every game for 15 seconds with a fake player and reports errors.

## On a phone

The same programs run on Android in Void IDE, where nanogame is built in.

## Development

```
pip install -e .
python -m unittest discover -s tests
```

The website is built with `python site/build.py`; then `python -m http.server -d site/out` and open
http://localhost:8000/. The reference and the texts for AI (`llms.txt`, `llms-full.txt`) are made
from the docstrings. A lesson is a text and a program in `site/learn/`; `site/lessons.py` tells how
the steps are marked. The program on the first page is the first one in this README.

## License

Apache License 2.0, see [LICENSE](LICENSE).
