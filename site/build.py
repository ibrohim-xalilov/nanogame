"""Builds the website: the lessons, the reference and the texts for AI.

    python site/build.py [folder]        (site/out if no folder is given)

    index.html                           the first page, out of site/home.html
    examples/<name>/index.html           a game from examples/ with its picture and program
    learn/<name>/index.html              a lesson, out of site/learn (see lessons.py)
    learn/<name>.md                      the same lesson as Markdown
    reference/<name>/index.html          a page about a name, out of nanogame's own docstrings
    reference/<name>.md                  the same page as Markdown
    llms.txt, llms-full.txt              the list of those, and everything in one text
    sitemap.xml, robots.txt, style.css

Nothing is written twice: change a docstring in src/nanogame/__init__.py and build again. The
pictures are drawn by running the examples and the steps of the lessons. Standard library only.
"""

import ast
import html
import io
import json
import keyword
import os
import random
import re
import shutil
import sys
import tempfile
import textwrap
import tokenize

SITE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SITE)
sys.path[:0] = [os.path.join(ROOT, "src"), SITE]

import nanogame                                # noqa: E402
import lessons                              # noqa: E402
from nanogame.__main__ import check            # noqa: E402

BASE = "https://nanogame.xalilov.uz"
GITHUB = "https://github.com/ibrohim-xalilov/nanogame"
AUTHOR = {"@type": "Person", "@id": "https://xalilov.uz/#person", "name": "Ibrohim Khalilov",
          "url": "https://xalilov.uz/en/"}
# Files that go to the website as they are
ASSETS = ["style.css", "copy.js", "home.js", "icon.svg", "favicon.ico", "apple-touch-icon.png", "og-image.png"]

# The order of the menu. A page is about one name or more: names that differ only by a capital
# letter share one, because /sound/ and /Sound/ are the same folder on Windows and macOS.
MENU = [
    ("Draw", ["circle", "rect", "line", "polygon", "text", "sprite", "background"]),
    ("Things", ["things", "figure", "group"]),
    ("Time", ["frame", "wait", "wait_tap", "every"]),
    ("Screen and input", ["screen", "touch", "swipe", "keys", "tilt", "vibrate"]),
    ("Sound", ["sound", "tone", "melody", "music"]),
    ("Animation", ["ease"]),
    ("Help", ["mistakes"]),
]
SHARED = {"figure": ["figure", "Figure"], "sound": ["sound", "Sound"], "swipe": ["Swipe"], "ease": ["Ease"]}
# What a function gives back, or what an object is: the class with its numbers and methods
CLASS_OF = {"circle": "_Circle", "rect": "_Rect", "line": "_Line", "polygon": "_Polygon", "text": "_Text",
            "sprite": "_Sprite", "group": "Group", "screen": "_Screen", "touch": "_Touch", "keys": "_Keys",
            "tilt": "_Tilt", "music": "_Music", "figure": "Figure"}
# How the thing is called in the signatures of its methods
CALLED = {"_Thing": "thing", "_Circle": "ball", "_Rect": "box", "_Line": "line", "_Polygon": "shape",
          "_Text": "words", "_Sprite": "picture", "Figure": "fig", "Group": "group", "_Screen": "screen",
          "_Touch": "touch", "_Keys": "keys", "_Tilt": "tilt", "_Music": "music"}
TYPES = {"float": "number", "int": "whole number", "str": "text", "bool": "True or False", "object": "anything",
         "str | float": "text or number", "float | str": "number or text", "Sound | str": "Sound or text",
         "Any": "", "Swipe | None": "Swipe or None", "Sequence[Sequence[float]]": "list of corners",
         "_Thing | Sequence[_Thing]": "things", "_ThingT": "thing", "list[_Some]": "list of things",
         "list[tuple[float, float]]": "list of corners"}

# (wrong, right, why, whether nanogame stops with an error). Both sides are run by the build.
MISTAKES = [
    ('circle(200, 300, 20, "red")', 'circle(200, 300, 20, "#ff0000")', "Colors are written as #rrggbb.", True),
    ('text(200, 60, "Score")', 'text("Score", 200, 60)', "In text and sprite the content comes first.", True),
    ('sound("coin")', "sound(Sound.COIN)", "Sounds, swipes and eases are names, not text in quotes.", True),
    ('ball = circle(200, 300, 20)\nwhile frame():\n    if touch.swipe == "left":\n        ball.x -= 50',
     'ball = circle(200, 300, 20)\nwhile frame():\n    if touch.swipe == Swipe.LEFT:\n        ball.x -= 50',
     "The same with swipes. This one stops only when somebody swipes.", True),
    ('line(0, 0, 100, 100, width=4)', 'line(0, 0, 100, 100, thick=4)', "A line's thickness is thick.", True),
    ('ball = circle(200, 300, 20)\nball.radius = 30', 'ball = circle(200, 300, 20)\nball.r = 30',
     "A circle's size is r.", True),
    ('x = 0\nwhile frame():\n    circle(x, 300, 20)\n    x += 3',
     'ball = circle(0, 300, 20)\nwhile frame():\n    ball.x += 3',
     "A thing stays on the screen. Make it once, before the loop, and change it in the loop.", False),
    ('score = 0\nwhile frame():\n    text(score, 200, 60)',
     'score = 0\nwords = text("0", 200, 60)\nwhile frame():\n    words.text = score',
     "Change .text; a new text every time is drawn over the old ones.", False),
    ('ball = circle(200, 0, 20)\nwhile True:\n    ball.y += 5\n    if ball.y > 9000:\n        break',
     'ball = circle(200, 0, 20)\nwhile frame():\n    ball.y += 5',
     "Without frame() nothing is shown in between, and touch and keys do not change.", False),
    ('import time\nball = circle(200, 0, 20)\ntime.sleep(0.1)\nball.y = 300',
     'ball = circle(200, 0, 20)\nwait(0.1)\nball.y = 300', "time.sleep() freezes the game; wait() does not.", False),
    ('box = rect(0, 0, 100, 50)', 'box = rect(0, 0, 100, 50)\nbox.left = 0\nbox.top = 0',
     "x, y is the middle of a thing, not its corner. To place it by an edge, set the edge.", False),
    ('floor = rect(200, 700, 400, 20)', 'floor = rect(200, 0, 400, 20)\nfloor.bottom = screen.height',
     "The screen is always 400 wide, but its height depends on the window.", False),
]
# Complete games that go into llms-full.txt
GAMES = ["bounce", "snake"]


# ---------------------------------------------------------------- reading the source

def functions(node):
    return [n for n in node.body if isinstance(n, ast.FunctionDef)]


def is_checking(n):
    return isinstance(n, ast.If) and ast.unparse(n.test) == "TYPE_CHECKING"


def decorators(f):
    return [ast.unparse(d) for d in f.decorator_list]


class Source:
    def __init__(self):
        with open(nanogame.__file__, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        self.doc = ast.get_docstring(tree)
        self.functions = {f.name: f for f in functions(tree)}
        self.classes = {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}

    def members(self, name):
        """[(name, kind, node or type, doc, can be set)] of a class; kind: number or method."""
        cls, found = self.classes[name], {}
        body = list(cls.body)
        for n in cls.body:
            if is_checking(n):      # width and height of every thing are written only for editors
                body += [f for f in n.body if "overload" not in decorators(f)]
        for n, after in zip(body, body[1:] + [None]):
            if isinstance(n, ast.AnnAssign) and isinstance(after, ast.Expr):
                doc = " ".join(textwrap.dedent(after.value.value).split())
                found[n.target.id] = [n.target.id, "number", ast.unparse(n.annotation), doc, True]
            elif isinstance(n, ast.FunctionDef) and (not n.name.startswith("_") or n.name == "__call__"):
                how = decorators(n)
                if any(d.endswith(".setter") for d in how):
                    found[n.name][4] = True
                elif "property" in how:
                    found[n.name] = [n.name, "number", ast.unparse(n.returns), ast.get_docstring(n), False]
                else:
                    found[n.name] = [n.name, "method", n, ast.get_docstring(n), False]
        if name == "_Circle":       # height = width
            found["height"] = ["height", "number", "float", "How high it is: r * 2. Setting it changes r.", True]
        return list(found.values())


def arguments(f):
    """[(name, type, default or None)]; the ones for nanogame's own error messages are left out."""
    a = f.args
    defaults = [None] * (len(a.args) - len(a.defaults)) + a.defaults
    out = [(x.arg, x, d) for x, d in zip(a.args, defaults) if x.arg != "self"]
    if a.vararg:
        out.append(("*" + a.vararg.arg, a.vararg, None))
    out += [(x.arg, x, d) for x, d in zip(a.kwonlyargs, a.kw_defaults)]
    if a.kwarg and ast.unparse(a.kwarg.annotation) != "NoReturn":
        out.append(("**" + a.kwarg.arg, a.kwarg, None))
    return [(n, friendly(ast.unparse(x.annotation)), None if d is None else source_of(d)) for n, x, d in out]


def source_of(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return '"%s"' % node.value
    return ast.unparse(node)


def friendly(annotation):
    return TYPES.get(annotation, annotation.lstrip("_"))


def signature(called, f):
    return "%s(%s)" % (called, ", ".join(n if d is None else "%s=%s" % (n, d) for n, _, d in arguments(f)))


# A docstring as blocks: ("p", text), ("code", text), ("args", [(names, text)]), ("example", code)
def blocks(doc, names=()):
    out = []
    lines = doc.split("\n")
    i = 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        if lines[i].strip() == "Example:":
            code, i = deeper(lines, i + 1)
            # Shown whole, so that it runs as it is when somebody copies it
            out.append(("example", "from nanogame import *\n\n" + code))
            continue
        if lines[i].startswith("    "):
            code, i = deeper(lines, i)
            out.append(("code", code))
            continue
        part = []
        while i < len(lines) and lines[i].strip() and lines[i].strip() != "Example:":
            part.append(lines[i])
            i += 1
        args = []
        for line in part:
            m = re.match(r"([\w, ]+): (.+)", line)
            if m and all(n in names for n in m[1].split(", ")):
                args.append([m[1], m[2]])
            elif args and line.startswith("    "):
                args[-1][1] += " " + line.strip()
            else:
                args = None
                break
        if args:
            out.append(("args", [tuple(a) for a in args]))
        elif part[0].startswith("- "):
            out.append(("list", [" ".join(x.split()) for x in re.split(r"^- ", "\n".join(part), flags=re.M) if x]))
        else:
            out.append(("p", " ".join(x.strip() for x in part)))
    return out


def deeper(lines, i):
    code = []
    while i < len(lines) and (not lines[i].strip() or lines[i].startswith("    ")):
        code.append(lines[i])
        i += 1
    return textwrap.dedent("\n".join(code)).strip("\n"), i


# ---------------------------------------------------------------- pages

def menu():
    return [slug for _, slugs in MENU for slug in slugs]


def pages(src):
    """slug -> page: title, about (one sentence), sections: [title or None, signature or None, blocks,
    argument types, members]"""
    covered = {n for slug in menu() for n in SHARED.get(slug, [slug])}
    missing = set(nanogame.__all__) - covered
    if missing:
        raise SystemExit("not in MENU: " + ", ".join(sorted(missing)))
    made = {}
    for slug in menu():
        if slug == "mistakes":
            made[slug] = {"title": "Common mistakes", "about": "What goes wrong most often in nanogame programs, "
                          "and how to write it instead.", "sections": []}
            continue
        sections = []
        if slug == "things":
            title = "What every thing can do"
            sections.append(section(src, "_Thing", None, None))
        else:
            title = {"figure": "figure() and Figure", "sound": "sound() and Sound"}.get(slug)
            for name in SHARED.get(slug, [slug]):
                if name in src.functions:
                    sections.append(section(src, None, src.functions[name], name))
                else:
                    sections.append(section(src, CLASS_OF.get(name, name), None, name))
            if slug in CLASS_OF and slug in src.functions and slug != "figure":
                s = section(src, CLASS_OF[slug], None, "The %s you get back" % slug)
                sections.append(s)
            first = SHARED.get(slug, [slug])[0]
            title = title or (first + "()" if first in src.functions else first)
        about = next(text for kind, text in sections[0]["blocks"] if kind == "p")
        made[slug] = {"title": title, "about": about, "sections": sections}
    return made


def section(src, cls, f, title):
    if f is not None:
        args = arguments(f)
        names = [n.lstrip("*") for n, _, _ in args]
        return {"title": None, "signature": signature(f.name, f), "blocks": blocks(ast.get_docstring(f), names),
                "args": args, "members": [], "of": None}
    members = []
    if cls not in ("Ease", "Swipe", "Sound"):
        common = {m[0] for m in src.members("_Thing")} if cls != "_Thing" else set()
        for name, kind, node, doc, settable in src.members(cls):
            is_thing = any(isinstance(b, ast.Name) and b.id == "_Thing" for b in src.classes[cls].bases)
            if is_thing and name in common and name not in ("width", "height"):
                continue
            called = CALLED[cls]
            if kind == "method":
                args = arguments(node)
                full = called if name == "__call__" else called + "." + name
                members.append({"name": name, "signature": signature(full, node), "args": args, "type": "",
                                "blocks": blocks(doc, [n.lstrip("*") for n, _, _ in args]), "settable": True})
            else:
                readable = cls in ("_Touch", "_Keys", "_Tilt", "_Screen")   # nobody sets these anyway
                members.append({"name": name, "signature": called + "." + name, "args": [],
                                "type": friendly(node), "blocks": blocks(doc), "settable": settable or readable
                                or (cls == "_Thing" and name in ("width", "height"))})
    init = [f for f in functions(src.classes[cls]) if f.name == "__init__" and cls == "Figure"]
    doc_names = [n.lstrip("*") for f in init for n, _, _ in arguments(f)]
    return {"title": title, "signature": "class %s(Figure)" % "Bird" if init else None,
            "blocks": blocks(ast.get_docstring(src.classes[cls]), doc_names),
            "args": arguments(init[0]) if init else [], "members": members, "of": cls}


# ---------------------------------------------------------------- pictures of the examples

HEIGHT = 700
# The frame to draw, where the usual 45 shows little
SHOT = {"wait_tap": 10, "melody": 5, "wait": 45, "Swipe": 5, "animate": 4, "every": 95, "tapped": 5,
        "touches": 40, "group": 75}


class Finger(nanogame.Headless):
    """Stops at a frame. A finger comes down at 20, moves, and taps again at 40 and 60."""

    def __init__(self, stop):
        super().__init__(0, player=False, height=HEIGHT)
        self.stop = stop

    def poll(self):
        n = self.rt.ticks
        if n >= self.stop:
            raise nanogame._Done(n)
        x = 120 + n * 2.5
        if n in (20, 40, 60):
            return [{"t": "up", "x": x, "y": 380}, {"t": "down", "x": x, "y": 380}]
        return [{"t": "move", "x": x, "y": 380}] if n > 20 else []


class Script(Finger):
    """Stops at a frame, and does what a lesson says: {frame: [events]}."""

    def __init__(self, stop, events):
        super().__init__(stop)
        self.events = events

    def poll(self):
        if self.rt.ticks >= self.stop:
            raise nanogame._Done(self.rt.ticks)
        return self.events.get(self.rt.ticks, [])


def play(code, player, seed=1):
    """The scene of an example when its player stops; None if it draws nothing."""
    random.seed(seed)       # the same pictures in every build
    with tempfile.TemporaryDirectory() as folder:
        for name in ("cat.png", "sky.png", "boom.wav", "theme.mp3"):
            open(os.path.join(folder, name), "wb").close()
        path = os.path.join(folder, "example.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code if "from nanogame import" in code else "from nanogame import *\n" + code)
        error, _, _ = check(path, backend=player)
    if error:
        raise SystemExit("an example does not run:\n%s\n%s" % (code, error))
    scene = nanogame._rt.scene()
    return None if scene["empty"] or not scene["objs"] and scene["bg"] == "#000000" else scene


def num(v):
    return ("%.2f" % v).rstrip("0").rstrip(".")


def svg_thing(o):
    if o["k"] == "ln":
        return '<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" stroke-width="%s" stroke-linecap="round" opacity="%s"/>' % (
            *map(num, (o["x1"], o["y1"], o["x2"], o["y2"])), o["c"], num(o["w"]), num(o["op"]))
    move = "translate(%s %s)" % (num(o["x"]), num(o["y"]))
    if o["a"]:
        move += " rotate(%s)" % num(o["a"])
    paint = 'fill="%s"' % o["c"]
    if o.get("o"):
        paint = 'fill="none" stroke="%s" stroke-width="%s"' % (o["c"], num(o["o"]))
    if o["k"] == "f":
        move += " scale(%s %s)" % (num(-o["s"] if o["f"] else o["s"]), num(o["s"]))
        inside = "".join(svg_thing(p) for p in sorted(o["parts"], key=lambda p: p["l"]))
    elif o["k"] == "c":
        inside = '<circle r="%s" %s/>' % (num(max(0, o["r"])), paint)
    elif o["k"] == "r":
        inside = '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" %s/>' % (
            *map(num, (-o["w"] / 2, -o["h"] / 2, o["w"], o["h"], min(o["rd"], o["w"] / 2, o["h"] / 2))), paint)
    elif o["k"] == "p":
        inside = '<polygon points="%s" stroke-linejoin="round" %s/>' % (
            " ".join("%s,%s" % (num(x), num(y)) for x, y in o["pts"]), paint)
    else:
        if o.get("f"):
            move += " scale(-1 1)"
        words = o["s"] if o["k"] == "t" else "🐱" if o["file"] else o["img"]
        inside = '<text font-size="%s" text-anchor="middle" dominant-baseline="central" %s>%s</text>' % (
            num(o["size"]), paint, html.escape(words))
    return '<g transform="%s" opacity="%s">%s</g>' % (move, num(max(0, min(1, o["op"]))), inside)


def picture(code, name):
    return svg(play(code, Finger(SHOT.get(name, 45))))


def svg(scene):
    if scene is None:
        return ""
    return ('<svg class="shot" viewBox="0 0 400 %d" role="img" aria-label="What this program draws">'
            '<rect width="400" height="%d" fill="%s"/>%s</svg>'
            % (HEIGHT, HEIGHT, scene["bg"], "".join(svg_thing(o) for o in scene["objs"])))


def complaint(code):
    """The message nanogame stops this program with."""
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "wrong.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write("from nanogame import *\n" + code)
        error, _, _ = check(path, frames=600)   # long enough for the fake player to swipe
    return error.strip().split("\n")[-1] if error else None


# ---------------------------------------------------------------- HTML

def places(src, made):
    """What a name in a text links to: "circle" -> page, "glide" -> a part of a page."""
    where = {}
    for slug, page in made.items():
        for s in page["sections"]:
            for m in s["members"]:
                if s["of"] in ("_Thing", "Group"):
                    where.setdefault(m["name"], "/reference/%s/#%s" % (slug, m["name"]))
    for slug in menu():
        for name in SHARED.get(slug, [slug]):
            where[name] = "/reference/%s/" % slug
    where["help"] = None
    return where


CODE = re.compile(
    r'"#?[^"\s]{1,24}"'                                             # "#ff9000", "cat.png"
    r"|\b(?:touch|screen|keys|tilt|music|Sound|Swipe|Ease|ball|time|score|hero)\.\w+(?:\([^()]*\)|(?: [+-]?= [\w.]+))?"
    r"|\b\w+\([^()]*\)"                                             # frame(), circle(...)
    r"|(?<![\w.])\.\w+\b"                                           # .text
    r"|\bwhile frame\(\):")


def prose(text, where, here=None):
    out, at = [], 0
    for m in CODE.finditer(text):
        out.append(html.escape(text[at:m.start()], quote=False))
        at = m.end()
        bit = m[0]
        name = re.match(r"\w*", bit)[0]
        method = re.search(r"\.(\w+)", bit)
        target = where.get(name) or (where.get(method[1]) if method and "(" in bit else None)
        code = "<code>%s</code>" % html.escape(bit, quote=False)
        out.append('<a href="%s">%s</a>' % (target, code) if target and target != here else code)
    out.append(html.escape(text[at:], quote=False))
    return "".join(out)


def colored(code):
    """Python as HTML, with its words marked."""
    out, lines = [], code.split("\n")
    row, col = 1, 0
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(code + "\n").readline))
    except (tokenize.TokenError, IndentationError):
        return html.escape(code, quote=False)
    for t in tokens:
        kind = {tokenize.STRING: "s", tokenize.COMMENT: "c", tokenize.NUMBER: "n"}.get(t.type)
        if t.type == tokenize.NAME:
            kind = "k" if keyword.iskeyword(t.string) else "e" if t.string in nanogame.__all__ else None
        if not t.string.strip() or t.start[0] > len(lines):
            continue
        while row < t.start[0]:
            out.append(html.escape(lines[row - 1][col:], quote=False) + "\n")
            row, col = row + 1, 0
        out.append(lines[row - 1][col:t.start[1]])
        word = html.escape(t.string, quote=False)
        out.append('<span class="%s">%s</span>' % (kind, word) if kind else word)
        row, col = t.end
    return "".join(out)


def html_code(code):
    return '<pre tabindex="0"><code>%s</code></pre>' % colored(code)


def html_blocks(parts, args, where, here, name):
    out = []
    kinds = {n.lstrip("*"): (t, d) for n, t, d in args}
    for kind, value in parts:
        if kind == "p":
            out.append("<p>%s</p>" % prose(value, where, here))
        elif kind == "list":
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % prose(x, where, here) for x in value))
        elif kind == "code":
            out.append("<pre tabindex=\"0\">%s</pre>" % html.escape(value, quote=False))
        elif kind == "args":
            rows = []
            for names, text in value:
                t, d = kinds.get(names.split(", ")[0], ("", None))
                note = ", ".join(x for x in (t, "optional" if d is not None else "") if x)
                rows.append("<dt><code>%s</code>%s</dt><dd>%s</dd>" % (
                    names, " <small>%s</small>" % note if note else "", prose(text, where, here)))
            out.append("<dl>%s</dl>" % "".join(rows))
        else:
            shot = picture(value, name)
            out.append('<div class="example">%s%s</div>' % (html_code(value), shot))
    return "\n".join(out)


def html_page(slug, page, made, where):
    here = "/reference/%s/" % slug
    out = ["<h1>%s</h1>" % html.escape(page["title"])]
    if slug == "mistakes":
        out.append("<p>%s</p>" % page["about"])
        for wrong, right, why, stops in MISTAKES:
            message = complaint(wrong) if stops else None
            out.append('<section class="mistake"><p>%s</p><h2 class="no">Not this</h2>%s%s'
                       '<h2 class="yes">This</h2>%s</section>' % (
                           prose(why, where), html_code(wrong),
                           '<p class="says">nanogame says: <samp>%s</samp></p>' % html.escape(message, quote=False)
                           if message else "", html_code(right)))
    for i, s in enumerate(page["sections"]):
        if i and s["title"]:
            out.append('<h2 id="%s">%s</h2>' % (re.sub(r"\W+", "-", s["title"]).strip("-").lower() + (
                "-class" if s["title"].lower() == slug else ""), html.escape(s["title"])))
        if s["signature"]:
            out.append('<pre class="sign" tabindex="0"><code>%s</code></pre>' % colored(s["signature"]))
        out.append(html_blocks(s["blocks"], s["args"], where, here, s["title"] or slug))
        numbers = [m for m in s["members"] if not m["signature"].endswith(")")]
        methods = [m for m in s["members"] if m["signature"].endswith(")")]
        if numbers:
            out.append("<h3>%s</h3><dl>" % ("What it knows" if s["of"][0] == "_" and s["of"] in (
                "_Screen", "_Touch", "_Keys", "_Tilt") else "What you can read and change"))
            for m in numbers:
                note = ", ".join(x for x in (m["type"], "" if m["settable"] else "read only") if x)
                out.append('<dt id="%s"><code>%s</code> <small>%s</small></dt><dd>%s</dd>' % (
                    m["name"], m["signature"], note,
                    html_blocks(m["blocks"], [], where, here, m["name"])))
            out.append("</dl>")
        for m in methods:
            out.append('<h3 id="%s"><code>%s</code></h3>' % (m["name"], html.escape(m["signature"], quote=False)))
            out.append(html_blocks(m["blocks"], m["args"], where, here, m["name"]))
        if i and s["of"] in CALLED and s["of"] != "Group" or s["of"] == "Figure":
            out.append('<p>And all that <a href="/reference/things/">every thing can do</a>: '
                       "x, y, left, right, angle, opacity, touches(), glide(), remove()…</p>")
    order = menu()
    at = order.index(slug)
    near = []
    if at:
        near.append('<a rel="prev" href="/reference/%s/">← %s</a>' % (order[at - 1], made[order[at - 1]]["title"]))
    if at + 1 < len(order):
        near.append('<a rel="next" href="/reference/%s/">%s →</a>' % (order[at + 1], made[order[at + 1]]["title"]))
    out.append('<nav class="near" aria-label="Next pages">%s</nav>' % "".join(near))
    return frame_html(here, page["title"] + " · nanogame", page["about"], "\n".join(out), made, here.rstrip("/") + ".md")


def data_script(data):
    return '<script type="application/ld+json">%s</script>' % json.dumps(
        {"@context": "https://schema.org", **data}, ensure_ascii=False).replace("<", "\\u003c")


def frame_html(path, title, about, body, made, markdown="/llms-full.txt"):
    """A page with the menu at its side."""
    side = ["<h2>Learn</h2><ul>%s</ul>" % "".join(
        '<li><a href="/learn/%s"%s>%s</a></li>' % (
            x, ' aria-current="page"' if path == "/learn/" + x else "", html.escape(t))
        for x, t in [("", "Start here")] + [(n + "/", x["title"]) for n, x in LEARN.items()])]
    for group, slugs in MENU:
        side.append("<h2>%s</h2><ul>%s</ul>" % (group, "".join(
            '<li><a href="/reference/%s/"%s>%s</a></li>' % (
                x, ' aria-current="page"' if path == "/reference/%s/" % x else "", html.escape(made[x]["title"])) for x in slugs)))
    data = {"@type": "TechArticle", "author": AUTHOR, "headline": title, "description": about,
            "url": BASE + path, "inLanguage": "en", "programmingLanguage": "Python",
            "about": {"@type": "SoftwareSourceCode", "name": "nanogame", "programmingLanguage": "Python"}}
    return shell(path, title, about, """<div class="page">
<nav class="side" aria-label="Pages"><details open><summary>Pages</summary>%s</details></nav>
<main id="main">
%s
</main>
</div>""" % ("".join(side), body), data, markdown)


def shell(path, title, about, body, data, markdown="/llms-full.txt", kind="article", script="copy.js"):
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(about)s">
<link rel="canonical" href="%(base)s%(path)s">
<link rel="alternate" type="text/markdown" href="%(markdown)s">
<meta property="og:type" content="%(kind)s">
<meta property="og:site_name" content="nanogame">
<meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(about)s">
<meta property="og:url" content="%(base)s%(path)s">
<meta property="og:image" content="%(base)s/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="author" content="Ibrohim Khalilov">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/style.css">
<script src="/%(script)s" defer></script>
%(data)s
</head>
<body>
<a class="skip" href="#main">Skip to the text</a>
<header><a class="logo" href="/">nanogame</a> <span>easy games in Python</span>
<nav aria-label="Site"><a href="/learn/">Learn</a> <a href="/examples/">Examples</a> <a href="/reference/">Reference</a></nav></header>
%(body)s
<footer>nanogame %(version)s, made by <a href="https://xalilov.uz/en/">Ibrohim Khalilov</a> · <a href="%(github)s">GitHub</a> · <a href="https://pypi.org/project/nanogame/">PyPI</a> · Apache License 2.0<br><a href="%(markdown)s">this page as text</a> · <a href="/llms-full.txt">everything as text, for AI</a></footer>
</body>
</html>
""" % {"title": html.escape(title), "about": html.escape(about), "base": BASE, "path": path, "kind": kind, "github": GITHUB,
       "script": script,
       "body": body, "version": nanogame.__version__, "markdown": markdown,
       "data": data_script(data)}


# ---------------------------------------------------------------- Markdown

def md_code(code):
    return "```python\n%s\n```" % code


def md_blocks(parts, args):
    out = []
    kinds = {n.lstrip("*"): (t, d) for n, t, d in args}
    for kind, value in parts:
        if kind == "p":
            out.append(value)
        elif kind == "list":
            out.append("\n".join("- " + x for x in value))
        elif kind == "code":
            out.append("```\n%s\n```" % value)
        elif kind == "args":
            rows = []
            for names, text in value:
                t, d = kinds.get(names.split(", ")[0], ("", None))
                rows.append("- `%s`%s: %s" % (names, " (%s)" % t if t else "", text))
            out.append("\n".join(rows))
        else:
            out.append(md_code(value))
    return out


def md_page(slug, page, level=1):
    h = "#" * level
    out = ["%s %s" % (h, page["title"])]
    if slug == "mistakes":
        out.append(page["about"])
        for wrong, right, why, stops in MISTAKES:
            out += [why, "Not this:", md_code(wrong)]
            if stops:
                out.append("nanogame says: `%s`" % complaint(wrong))
            out += ["This:", md_code(right)]
    for i, s in enumerate(page["sections"]):
        if i and s["title"]:
            out.append("%s# %s" % (h, s["title"]))
        if s["signature"]:
            out.append(md_code(s["signature"]))
        out += md_blocks(s["blocks"], s["args"])
        numbers = [m for m in s["members"] if not m["signature"].endswith(")")]
        simple, rows = [], []
        for m in numbers:
            if any(k != "p" for k, _ in m["blocks"]):
                simple.append(m)
            else:
                note = ", ".join(x for x in (m["type"], "" if m["settable"] else "read only") if x)
                rows.append("- `%s` (%s): %s" % (m["signature"], note, " ".join(v for _, v in m["blocks"])))
        if rows:
            out.append("\n".join(rows))
        for m in simple + [m for m in s["members"] if m["signature"].endswith(")")]:
            out.append("%s## `%s`" % (h, m["signature"]))
            out += md_blocks(m["blocks"], m["args"])
        if i and s["of"] in CALLED and s["of"] != "Group" or s["of"] == "Figure":
            out.append("And everything in \"What every thing can do\" (x, y, left, right, angle, touches(), glide()…).")
    return "\n\n".join(out) + "\n"


# ---------------------------------------------------------------- lessons

LEARN = {name: lessons.parse(lessons.read(name + ".md")) for name in lessons.LESSONS}
PROGRAMS = {name: lessons.Program(lessons.read(name + ".py")) for name in lessons.LESSONS}
INLINE = re.compile(r"`([^`]+)`|\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)]+)\)")


def rich(text, where, seen):
    """`code`, **bold** and [links](/...) as HTML. A name links to its page the first time only."""
    out, at = [], 0
    for m in INLINE.finditer(text):
        out.append(html.escape(text[at:m.start()], quote=False))
        at = m.end()
        if m[1]:
            name = re.match(r"(?:\w+\.(?=glide|touches|animate|remove|hide|show|layer|flip|scale|angle|copy))?(\w*)", m[1])[1]
            code = "<code>%s</code>" % html.escape(m[1], quote=False)
            target = where.get(name) if name not in seen else None
            seen.add(name)
            out.append('<a href="%s">%s</a>' % (target, code) if target else code)
        elif m[2]:
            out.append("<strong>%s</strong>" % rich(m[2], where, seen))
        else:
            out.append('<a href="%s">%s</a>' % (m[4], html.escape(m[3], quote=False)))
    out.append(html.escape(text[at:], quote=False))
    return "".join(out)


def html_step(program, n, frames, events, seed):
    """The program of a step with its new lines marked, and its pictures. Of a long one only the
    parts around the new lines are shown, and all of it can be opened."""
    lines = program.step(n)
    now = iter(colored(program.code(n)).split("\n"))
    before = colored(program.code(n - 1)).split("\n") if n > 1 else []
    old = {}
    for x, plain in zip(before, program.code(n - 1).split("\n") if n > 1 else []):
        old.setdefault(plain, x)
    done = [(old[text] if how == "gone" else next(now), how) for text, how in lines]
    keep = lessons.important(lines) if len(lines) > 24 else set()
    if not keep or len(keep) > len(lines) * 0.8:
        keep = set(range(len(lines)))

    def mark(i):
        x, how = done[i]
        if how == "new" and x:
            return '<ins>%s</ins>' % x
        if how == "gone":
            start = len(x) - len(x.lstrip())
            return '<span class="gone">%s<del>%s</del></span>' % (x[:start], x[start:])
        return x + "\n"

    shown = []
    for i in range(len(lines)):
        if i in keep:
            shown.append(mark(i))
        elif not i or i - 1 in keep:
            shown.append('<span class="gap">⋯</span>\n')
    code = '<pre tabindex="0"><code>%s</code></pre>' % "".join(shown).rstrip("\n")
    if len(keep) < len(lines):
        code += "<details><summary>The whole program</summary>%s</details>" % html_code(program.code(n).rstrip())
    pictures = "".join(svg(play(program.code(n), Script(f, events), seed)) for f in frames)
    return '<div class="step%s"><div class="program">%s</div><div class="shots">%s</div></div>' % (
        " many" if len(frames) > 1 else "", code, pictures)


def last_picture(name):
    """What a lesson leads to: the first picture of its last step that is not a start screen."""
    last = [b for b in LEARN[name]["blocks"] if b[0] == "program"][-1]
    frames, events, seed = last[2]
    return svg(play(PROGRAMS[name].code(last[1]), Script(frames[len(frames) // 2], events), seed))


def lesson_html(name, page, made, where):
    out, seen = ["<h1>%s</h1>" % html.escape(page["title"])], set()
    parts = page["blocks"]
    for i, b in enumerate(parts):
        kind, value = b[0], b[1]
        if kind == "h2":
            after = parts[i + 1] if i + 1 < len(parts) else ("", None)
            number = "%d. " % after[1] if after[0] == "program" else ""
            out.append('<h2 id="%s">%s%s</h2>' % (
                re.sub(r"\W+", "-", value).strip("-").lower(), number, html.escape(value)))
        elif kind == "p":
            out.append("<p>%s</p>" % rich(value, where, seen))
        elif kind == "try":
            out.append('<p class="try">%s</p>' % rich(value, where, seen))
        elif kind in ("list", "steps"):
            tag = "ul" if kind == "list" else "ol"
            out.append("<%s>%s</%s>" % (tag, "".join("<li>%s</li>" % rich(x, where, seen) for x in value), tag))
        elif kind == "code":
            out.append(html_code(value))
        elif kind == "program":
            out.append(html_step(PROGRAMS[name], value, *b[2]))
        elif kind == "lessons":
            out.append('<ol class="cards">%s</ol>' % "".join(
                '<li><a href="/learn/%s/">%s<strong>%s</strong></a><p>%s</p></li>' % (
                    n, last_picture(n), html.escape(x["title"]), html.escape(x["about"], quote=False))
                for n, x in LEARN.items()))
    path = "/learn/%s/" % name if name else "/learn/"
    if name:
        order = list(LEARN)
        at = order.index(name)
        back = ("/learn/%s/" % order[at - 1], LEARN[order[at - 1]]["title"]) if at else ("/learn/", "Start here")
        on = ("/learn/%s/" % order[at + 1], LEARN[order[at + 1]]["title"]) if at + 1 < len(order) else (
            "/reference/", "Reference")
        out.append('<nav class="near" aria-label="Next pages"><a rel="prev" href="%s">← %s</a>'
                   '<a rel="next" href="%s">%s →</a></nav>' % (*back, *on))
    title = page["title"] + (" · nanogame" if name else ": easy games in Python, step by step")
    return frame_html(path, title, page["about"], "\n".join(out), made, path.rstrip("/") + ".md")


def lesson_md(name, page):
    out = ["# " + page["title"], page["about"]]
    for b in page["blocks"]:
        kind, value = b[0], b[1]
        if kind == "list":
            value = "\n".join("- " + x for x in value)
        elif kind == "steps":
            value = "\n".join("%d. %s" % x for x in enumerate(value, 1))
        elif kind == "code":
            value = md_code(value)
        elif kind == "program":
            value = md_code(PROGRAMS[name].code(value).rstrip())
        elif kind == "lessons":
            value = "\n".join("- [%s](%s/learn/%s.md): %s" % (x["title"], BASE, n, x["about"]) for n, x in LEARN.items())
        out.append({"h2": "## ", "try": "> "}.get(kind, "") + value)
    return "\n\n".join(out).replace("](/", "](%s/" % BASE) + "\n"


# ---------------------------------------------------------------- the first page and the examples

# name -> the frame to draw and, where the fake player loses too soon, what the player does
EXAMPLES = {"jumper": "at=150", "snake": "at=150", "space": "at=300", "flappy": "at=300 seed=28 tap@10 tap@34 tap@66 tap@94 tap@123 tap@152 tap@175 tap@207 tap@240 tap@263 tap@289",
            "birds": "at=300", "monsters": "at=150", "bricks": "at=500", "walker": "at=800", "bounce": "at=300",
            "apples": "at=60", "stars": "at=150", "piano": "at=500", "pong": "at=150", "house": "at=150",
            "easing": "at=150"}
AT_HOME = 5         # so many of them are on the first page


def example(name):
    """{"title", "about", "code", "picture"} of a game: its first comment says what it is."""
    with open(os.path.join(ROOT, "examples", name + ".py"), encoding="utf-8") as f:
        code = f.read().rstrip()
    about = " ".join(line[2:] for line in code[:code.index("\nfrom ")].split("\n"))
    title = "Ways to move" if name == "easing" else about.split(":")[0]
    frames, events, seed = lessons.shots(EXAMPLES[name])
    player = Script(frames[0], events) if events else nanogame.Headless(frames[0], height=HEIGHT)
    return {"title": title, "about": about, "code": code, "picture": svg(play(code, player, seed)),
            "lines": code.count("\n") + 1}


def example_cards(found, names):
    return '<ul class="cards">%s</ul>' % "".join(
        '<li><a href="/examples/%s/">%s<strong>%s</strong></a><p>%d lines</p></li>' % (
            n, found[n]["picture"], html.escape(found[n]["title"]), found[n]["lines"]) for n in names)


def example_html(name, found, made):
    e, order = found[name], list(found)
    at = order.index(name)
    near = '<a rel="prev" href="/examples/%s">← %s</a>' % (
        (order[at - 1] + "/", found[order[at - 1]]["title"]) if at else ("", "All examples"))
    if at + 1 < len(order):
        near += '<a rel="next" href="/examples/%s/">%s →</a>' % (order[at + 1], found[order[at + 1]]["title"])
    body = """<h1>%s</h1>
<p>%s</p>
<div class="step"><div class="program">%s</div><div class="shots">%s</div></div>
<nav class="near" aria-label="Next pages">%s</nav>""" % (
        html.escape(e["title"]), html.escape(e["about"], quote=False), html_code(e["code"]), e["picture"], near)
    return frame_html("/examples/%s/" % name, "%s: a game in Python with nanogame" % e["title"], e["about"], body, made,
                      "/examples/%s.md" % name)


class Recorder(Script):
    """Keeps the scene of every frame."""

    def __init__(self, stop, events):
        super().__init__(stop, events)
        self.scenes = []

    def poll(self):
        self.scenes.append(self.rt.scene())
        return super().poll()


def bouncing(code):
    """The program of the first page, moving: recorded while it runs, and played by the browser
    without a script. It must be one circle that bounces and jumps to the finger."""
    def ball(scene):
        o, = scene["objs"]
        return num(o["x"]), num(o["y"])

    player = Recorder(400, {})
    scene = play(code, player)
    path = [ball(s) for s in player.scenes]
    low = max(range(60, 200), key=lambda i: float(path[i][1]))           # it is on the ground
    turn = next(i for i in range(1, 200) if path[low:low + 60] == path[low + i:low + i + 60])
    taps = [(low + turn * k + turn // 2 - 8, x) for k, x in ((0, 300), (1, 110), (2, 200))]
    events = {}
    for at, x in taps:
        events[at] = [{"t": "down", "x": x, "y": 480}]
        events[at + 14] = [{"t": "up", "x": x, "y": 480}]
    turns = 4
    player = Recorder(low + turn * turns + 2, events)
    play(code, player)
    path = [ball(s) for s in player.scenes][low:low + turn * turns + 1]
    if path[0] != path[-1] or len({x for x, _ in path}) != 3:
        raise SystemExit("the program of the first page does not come back to where it started")
    path.pop()
    seconds = "%.2fs" % (len(path) / nanogame.FPS)
    fingers = []
    for at, x in taps:
        begin = at - low
        fingers.append('<circle cx="%d" cy="480" r="26" fill="#ffffff" opacity="0"><animate attributeName="opacity" '
                       'calcMode="discrete" dur="%s" repeatCount="indefinite" keyTimes="0;%.4f;%.4f" values="0;0.35;0"/></circle>'
                       % (x, seconds, begin / len(path), (begin + 14) / len(path)))
    o, = scene["objs"]
    return ('<svg id="running" viewBox="0 0 400 %d" role="img" aria-label="The program running: an orange ball '
            'bounces, and jumps to the finger when somebody taps"><rect width="400" height="%d" fill="%s"/>%s'
            '<circle r="%s" fill="%s" transform="translate(%s %s)"><animateTransform attributeName="transform" '
            'type="translate" calcMode="discrete" dur="%s" repeatCount="indefinite" values="%s"/></circle></svg>'
            % (HEIGHT, HEIGHT, scene["bg"], "".join(fingers), num(o["r"]), o["c"], *path[0], seconds,
               ";".join("%s %s" % p for p in path)))


def home_html(found):
    with open(os.path.join(SITE, "home.html"), encoding="utf-8") as f:
        body = f.read()
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
        code = re.search(r"```python\n(.*?)\n```", f.read(), re.S)[1]
    says = "".join('<li>%s<p><samp>%s</samp></p></li>' % (html_code(wrong), html.escape(complaint(wrong), quote=False))
                   for wrong, _, _, _ in (MISTAKES[0], MISTAKES[1], MISTAKES[4]))
    for name, value in {"code": html_code(code), "running": bouncing(code), "says": says,
                        "games": example_cards(found, list(found)[:AT_HOME]), "count": str(len(found)),
                        "base": BASE}.items():
        body = body.replace("{{%s}}" % name, value)
    about = ("nanogame is a free Python library for making small games: a circle is one line, the game loop is one line, "
             "and the game opens in your browser. Lessons, examples and a full reference.")
    plain = lambda x: " ".join(html.unescape(re.sub(r"<[^>]+>", "", x)).split())
    questions = re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", body, re.S)
    data = {"@graph": [
        {"@type": "SoftwareSourceCode", "name": "nanogame", "description": about, "url": BASE + "/",
         "programmingLanguage": "Python", "runtimePlatform": "Python 3.10+", "version": nanogame.__version__,
         "license": "https://www.apache.org/licenses/LICENSE-2.0", "author": AUTHOR,
         "codeRepository": GITHUB, "sameAs": [GITHUB, "https://pypi.org/project/nanogame/"]},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}}
            for q, a in questions]}]}
    return shell("/", "nanogame: easy games in Python", about, body, data, "/llms.txt", "website", "home.js")


# ---------------------------------------------------------------- the build

def build(out):
    src = Source()
    made = pages(src)
    where = places(src, made)
    for wrong, right, _, stops in MISTAKES:
        if stops != bool(complaint(wrong)):
            raise SystemExit("MISTAKES: this should %s:\n%s" % ("stop" if stops else "run", wrong))
        if complaint(right):
            raise SystemExit("MISTAKES: this should run:\n%s\n%s" % (right, complaint(right)))

    files = {}
    for slug, page in made.items():
        files["reference/%s/index.html" % slug] = html_page(slug, page, made, where)
        files["reference/%s.md" % slug] = md_page(slug, page)

    start_here = lessons.parse(lessons.read("index.md"))
    for name, page in [("", start_here)] + list(LEARN.items()):
        files[("learn/%s/index.html" % name).replace("//", "/")] = lesson_html(name, page, made, where)
        files["learn/%s.md" % name if name else "learn.md"] = lesson_md(name, page)

    if set(EXAMPLES) != {x[:-3] for x in os.listdir(os.path.join(ROOT, "examples")) if x.endswith(".py")}:
        raise SystemExit("EXAMPLES is not the same as the folder examples/")
    found = {name: example(name) for name in EXAMPLES}
    files["index.html"] = home_html(found)
    about = "%d games and scenes in Python, each one a single file to run, read and change." % len(found)
    files["examples/index.html"] = frame_html(
        "/examples/", "Example games in Python · nanogame", about,
        "<h1>Examples</h1><p>%s Copy one, save it as <code>my_game.py</code>, and run it with "
        "<code>python my_game.py</code>. Most of them say at the top what to try first.</p>%s" % (
            about, example_cards(found, list(found))), made)
    for name, e in found.items():
        files["examples/%s/index.html" % name] = example_html(name, found, made)
        files["examples/%s.md" % name] = "# %s\n\n%s\n\n%s\n" % (e["title"], e["about"], md_code(e["code"]))

    files["404.html"] = shell(
        "/404.html", "Not here · nanogame", "There is no such page.",
        '<main id="main" class="home"><h1>There is no such page</h1><p>Try the <a href="/learn/">lessons</a>, the '
        '<a href="/examples/">examples</a> or the <a href="/reference/">reference</a>.</p></main>', {"@type": "WebPage"})

    guide = blocks(src.doc)
    about = "Every function of nanogame, the Python library for easy games: what it does, its arguments and an example."
    index = ["<h1>nanogame reference</h1>"]
    start = next(i for i, (k, _) in enumerate(guide) if k == "code")
    for i, (kind, value) in enumerate(guide[1:-1], 1):
        index.append(html_blocks([("example" if i == start else kind, value)], [], where, "/reference/", "module"))
    for group, slugs in MENU:
        index.append("<h2>%s</h2><dl>%s</dl>" % (group, "".join(
            '<dt><a href="/reference/%s/">%s</a></dt><dd>%s</dd>' % (
                x, html.escape(made[x]["title"]), prose(made[x]["about"], where)) for x in slugs)))
    files["reference/index.html"] = frame_html("/reference/", "nanogame reference: easy games in Python", about,
                                               "\n".join(index), made)

    head = "# nanogame\n\n> %s No dependencies, Python 3.10 or newer. Version %s.\n" % (
        "Easy games in Python: a circle, a loop, and you have a game.", nanogame.__version__)
    links = "\n## Lessons\n\n%s\n" % "\n".join(
        "- [%s](%s/learn/%s.md): %s" % (x["title"], BASE, n, x["about"]) for n, x in LEARN.items())
    links += "\n## Complete games\n\n%s\n" % "\n".join(
        "- [%s](%s/examples/%s.md): %s" % (e["title"], BASE, n, e["about"]) for n, e in found.items())
    links += "\n".join("\n## %s\n\n%s" % (group, "\n".join(
        "- [%s](%s/reference/%s.md): %s" % (made[x]["title"], BASE, x, made[x]["about"]) for x in slugs))
        for group, slugs in MENU)
    files["llms.txt"] = "%s\nnanogame is not pygame: it has its own, much smaller set of names. Everything in one file: %s/llms-full.txt\n%s\n" % (
        head, BASE, links)
    how = []
    for i, (kind, value) in enumerate(guide[1:-1], 1):
        how += md_blocks([("example" if i == start else kind, value)], [])
    games = []
    for name in GAMES:
        with open(os.path.join(ROOT, "examples", name + ".py"), encoding="utf-8") as f:
            games.append("### %s.py\n\n%s" % (name, md_code(f.read().rstrip())))
    files["llms-full.txt"] = "\n".join(
        [head, "nanogame is not pygame: it has its own, much smaller set of names. Use only the names in this text.\n",
         "Install: `pip install nanogame`\n", "## How a program is written\n", "\n\n".join(how) + "\n",
         md_page("mistakes", made["mistakes"], 2)]
        + [md_page(x, made[x], 2) for x in menu() if x != "mistakes"]
        + ["## Complete games\n", "\n\n".join(games) + "\n"])

    urls = ["/", "/learn/"] + ["/learn/%s/" % x for x in LEARN] + ["/examples/"]
    urls += ["/examples/%s/" % x for x in found] + ["/reference/"] + ["/reference/%s/" % x for x in menu()]
    files["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n'
                            % "\n".join("<url><loc>%s%s</loc></url>" % (BASE, u) for u in urls))
    files["robots.txt"] = "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE

    for name, text in files.items():
        path = os.path.join(out, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    for name in ASSETS:
        shutil.copyfile(os.path.join(SITE, name), os.path.join(out, name))
    return files


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SITE, "out")
    done = build(folder)
    print("%d files in %s; llms-full.txt is %d KB" % (len(done) + len(ASSETS), folder, len(done["llms-full.txt"].encode()) // 1024))
