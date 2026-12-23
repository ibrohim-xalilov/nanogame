"""The help texts: everything public has one, every argument is explained, every example runs."""

import ast
import inspect
import os
import re
import struct
import tempfile
import textwrap
import unittest

import nanogame
from nanogame.__main__ import check

SOURCE = open(nanogame.__file__, encoding="utf-8").read()
TREE = ast.parse(SOURCE)
CLASSES = {n.name: n for n in TREE.body if isinstance(n, ast.ClassDef)}
THINGS = ["_Thing", "_Circle", "_Rect", "_Line", "_Polygon", "_Text", "_Sprite", "Figure"]
PUBLIC_CLASSES = THINGS + ["Group", "_Screen", "_Touch", "_Keys", "_Tilt", "_Music", "Ease", "Swipe", "Sound"]


def functions(node):
    return [n for n in node.body if isinstance(n, ast.FunctionDef)]


def public(name):
    return not name.startswith("_") or name in ("__call__",)


def documented():
    """(name, function or class node) of everything a program can use."""
    for f in functions(TREE):
        if f.name in nanogame.__all__:
            yield f.name, f
    for name in PUBLIC_CLASSES:
        yield name, CLASSES[name]
        for f in functions(CLASSES[name]):
            setter = any(isinstance(d, ast.Attribute) and d.attr == "setter" for d in f.decorator_list)
            if public(f.name) and not setter:
                yield name + "." + f.name, f


def examples():
    texts = [("the module", ast.get_docstring(TREE))] + [(n, ast.get_docstring(f)) for n, f in documented()]
    for name, doc in texts:
        lines = (doc or "").split("\n")
        for i, line in enumerate(lines):
            if line.strip() not in ("Example:", "from nanogame import *"):
                continue
            whole = line.strip() != "Example:"      # the module's own: a complete program
            indent = len(line) - len(line.lstrip()) + (0 if whole else 1)
            code = [line] if whole else []
            for following in lines[i + 1:]:
                if following.strip() and len(following) - len(following.lstrip()) < indent:
                    break
                code.append(following)
            yield name, textwrap.dedent("\n".join(code)).strip() + "\n"


class Docs(unittest.TestCase):
    def test_everything_has_help_and_types(self):
        for name, node in documented():
            with self.subTest(name):
                self.assertTrue(ast.get_docstring(node), "no docstring")
                if isinstance(node, ast.FunctionDef):
                    self.assertIsNotNone(node.returns, "no return type")
                    a = node.args
                    for arg in a.args + a.kwonlyargs + [a.vararg, a.kwarg]:
                        if arg is not None and arg.arg != "self":
                            self.assertIsNotNone(arg.annotation, arg.arg)

    def test_every_argument_of_a_function_is_explained(self):
        for f in functions(TREE):
            if f.name in nanogame.__all__ and f.name not in ("wait", "every"):   # "some seconds" says it
                doc = ast.get_docstring(f)
                starts = " ".join(l.split(":")[0].replace(",", " ") for l in doc.split("\n") if ":" in l).split()
                for arg in f.args.args + f.args.kwonlyargs:
                    self.assertIn(arg.arg, starts, f.name)

    def test_the_numbers_of_things_are_explained(self):
        for name in THINGS:
            cls = getattr(nanogame, name)
            said = set()
            for base in cls.__mro__[:-1]:
                body = CLASSES[base.__name__].body
                for n, after in zip(body, body[1:]):
                    if isinstance(n, ast.AnnAssign) and isinstance(after, ast.Expr):
                        said.add(n.target.id)
                said.update(f.name for f in functions(CLASSES[base.__name__]) if ast.get_docstring(f))
            for field in cls._numbers + cls._fields:
                self.assertIn(field, said, name)

    def test_the_lists_in_enums_are_complete(self):
        for kind in (nanogame.Ease, nanogame.Swipe, nanogame.Sound):
            for m in kind:
                self.assertIn(m.name, re.findall(r"\w+", inspect.getdoc(kind)), kind.__name__)

    def test_lists_are_not_run_together(self):
        """A list that is not indented deeper becomes one long line on the website."""
        for name, node in documented():
            for line in ast.get_docstring(node).split("\n"):
                if not line.startswith("    "):
                    self.assertNotRegex(line, r"\w  +\w", name)

    def test_examples_run(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            with open(os.path.join(folder, "cat.png"), "wb") as f:
                f.write(b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", 20, 10))
            for name in ("boom.wav", "theme.mp3"):
                open(os.path.join(folder, name), "wb").close()
            count = 0
            for name, code in examples():
                with self.subTest(name):
                    if not code.startswith("from nanogame"):
                        code = "from nanogame import *\n" + code
                    path = os.path.join(folder, "example%d.py" % count)
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(code)
                    error, ticks, how = check(path, frames=600)
                    self.assertIsNone(error, "%s\n%s" % (code, error))
                    count += 1
            self.assertGreater(count, 25)
            if os.environ.get("NANOGAME_KEEP_EXAMPLES"):
                import shutil
                shutil.copytree(folder, os.environ["NANOGAME_KEEP_EXAMPLES"], dirs_exist_ok=True)


if __name__ == "__main__":
    unittest.main()
