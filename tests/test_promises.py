"""What the help texts promise about the less obvious things."""

import unittest

import nanogame
from nanogame import *


class Script(nanogame.Headless):
    """Input at given frames, counted from now."""

    def __init__(self):
        super().__init__(0)
        self.at = {}

    def poll(self):
        return self.at.pop(self.rt.ticks, [])

    def later(self, frames, *messages):
        self.at.setdefault(self.rt.ticks + frames, []).extend(messages)


def down(x, y):
    return {"t": "down", "x": x, "y": y}


class Promises(unittest.TestCase):
    def setUp(self):
        for thing in (nanogame._rt, touch, keys, tilt):
            thing.__init__()
        self.input = Script()
        nanogame._rt.attach(self.input)
        screen.clear()
        self.assertEqual(screen.height, 722)    # opens the window

    def test_a_circle_is_round_against_a_box(self):
        box = rect(18, 18, 20, 20)
        self.assertFalse(circle(0, 0, 10).touches(box))
        self.assertTrue(circle(0, 0, 13).touches(box))

    def test_a_figure_is_a_straight_box_around_its_shown_parts(self):
        leg = figure(line(0, 0, 0, 40), x=5, y=6)
        hero = figure(circle(0, 0, 10), leg, x=100, y=100)
        before = hero.width, hero.height, hero.bottom
        self.assertEqual(before[2], 146)
        hero.angle = 90
        leg.angle = 45
        self.assertEqual((hero.width, hero.height, hero.bottom), before)
        self.assertEqual((leg.x, leg.y), (5, 6))
        leg.hide()
        self.assertEqual(hero.bottom, 110)

    def test_a_figures_place_is_the_middle_of_its_parts_places(self):
        self.assertEqual(figure(rect(50, 0, 20, 20), x=100).left, 140)

    def test_clear_keeps_the_background_and_ends_update(self):
        class Bird(Figure):
            n = 0

            def update(self):
                self.n += 1
        background("#123456")
        bird = Bird(circle(0, 0, 5))
        frame()
        self.assertEqual(bird.n, 1)
        screen.clear()
        frame()
        self.assertEqual((bird.n, nanogame._rt.bg), (1, "#123456"))

    def test_who_gets_a_tap(self):
        taps = []

        class Button(Figure):
            def on_tap(self):
                taps.append((self, touch.x, touch.y))
        under, over = Button(rect(0, 0, 50, 50), x=100, y=100), Button(rect(0, 0, 50, 50), x=100, y=100)
        cover = rect(100, 100, 80, 80)
        self.input.later(1, down(100, 90))
        frame()
        self.assertEqual(taps, [(over, 100, 90)])
        self.assertTrue(under.tapped and over.tapped and cover.tapped)

    def test_taps_during_wait_are_not_kept(self):
        self.input.later(2, down(1, 1))
        wait(0.1)
        self.assertFalse(touch.pressed)

    def test_wait_tap_wants_a_new_tap(self):
        self.input.later(1, down(1, 1))
        frame()
        self.assertTrue(touch.down)
        start = screen.frame
        self.input.later(5, down(1, 1))
        wait_tap()
        self.assertEqual(screen.frame - start, 5)

    def test_time_goes_with_the_frames_when_there_is_no_window(self):
        start = screen.time
        wait(30)
        self.assertAlmostEqual(screen.time - start, 30)

    def test_resized_is_for_one_frame(self):
        self.input.later(1, {"t": "size", "h": 600})
        frame()
        self.assertTrue(screen.resized)
        self.input.later(1, {"t": "size", "h": 500})
        wait(0.1)
        self.assertFalse(screen.resized)
        self.assertEqual(screen.height, 500)


if __name__ == "__main__":
    unittest.main()
