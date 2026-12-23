"""The lessons of the website: every step is a program that runs, and the text goes with it."""

import os
import re
import sys
import tempfile
import unittest

import nanogame
from nanogame.__main__ import check

SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")
if os.path.exists(SITE):
    sys.path.insert(0, SITE)
    import lessons
    sys.path.remove(SITE)


@unittest.skipUnless(os.path.exists(SITE), "the website is only in the repository")
class Lessons(unittest.TestCase):
    def setUp(self):
        self.programs = {n: lessons.Program(lessons.read(n + ".py")) for n in lessons.LESSONS}
        self.texts = {n: lessons.parse(lessons.read(n + ".md")) for n in lessons.LESSONS + ["index"]}

    def test_every_step_runs(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            for name, program in self.programs.items():
                for n in range(1, program.steps + 1):
                    with self.subTest("%s, step %d" % (name, n)):
                        path = os.path.join(folder, "%s%d.py" % (name, n))
                        with open(path, "w", encoding="utf-8") as f:
                            f.write(program.code(n))
                        error, _, _ = check(path, frames=1500)
                        self.assertIsNone(error, "%s\n%s" % (program.code(n), error))
                        # The fake player loses soon: once more without losing, to see the rest
                        if "\n        break\n" in program.code(n):
                            with open(path, "w", encoding="utf-8") as f:
                                f.write(program.code(n).replace("\n        break\n", "\n        pass\n"))
                            error, ticks, _ = check(path, frames=1500)
                            self.assertIsNone(error, "%s\n%s" % (program.code(n), error))
                            self.assertGreater(ticks, 1400)

    def test_programs_look_right(self):
        for name, program in self.programs.items():
            for n in range(1, program.steps + 1):
                with self.subTest("%s, step %d" % (name, n)):
                    code = program.code(n)
                    self.assertNotIn("#:", code)
                    self.assertNotIn("\n\n\n\n", code)
                    self.assertNotRegex(code, r"[ \t]\n")
                    self.assertTrue(n == 1 or code != program.code(n - 1), "nothing is new")
                    # Two empty lines around a class or def, one elsewhere
                    self.assertNotRegex(code, r"[^\n]\n(?:\n)?(?:class|def) ")

    def test_the_text_has_every_step_once(self):
        for name, program in self.programs.items():
            steps = [b[1] for b in self.texts[name]["blocks"] if b[0] == "program"]
            self.assertEqual(steps, list(range(1, program.steps + 1)), name)
            kinds = [b[0] for b in self.texts[name]["blocks"]]
            for i, kind in enumerate(kinds):
                if kind == "program":
                    self.assertEqual(kinds[i - 1], "h2", name)
                    after = kinds[i + 1:]
                    after = after[:after.index("h2")] if "h2" in after else after
                    self.assertIn("try", after, "%s: a step with nothing to try" % name)

    def test_names_in_the_text_exist(self):
        """`Sound.POP`, `basket.glide(...)`: whatever is written after a dot is a real name."""
        known = {"randint", "choice", "sin", "org", "py", "add", "speed", "vy", "time", "taps", "hit", "update"}
        for cls in (nanogame._Thing, nanogame.Figure, nanogame._Circle, nanogame._Text, nanogame.Group, nanogame._Touch, nanogame._Keys,
                    nanogame._Tilt, nanogame._Screen):
            known.update(vars(cls), getattr(cls, "_numbers", ()), getattr(cls, "_fields", ()))
        known.update(vars(nanogame.screen), vars(nanogame.touch), vars(nanogame.keys), vars(nanogame.tilt))
        for enum in (nanogame.Sound, nanogame.Ease, nanogame.Swipe):
            known.update(enum.__members__)
        for name in self.texts:
            for code in re.findall(r"`([^`\n]+)`", lessons.read(name + ".md")):
                for word in re.findall(r"\.([a-zA-Z_]\w*)", re.sub(r'"[^"]*"', "", code)):
                    self.assertIn(word, known, "%s: %s" % (name, code))


if __name__ == "__main__":
    unittest.main()
