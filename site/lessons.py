"""Reads the lessons in site/learn/: <name>.md is the text, <name>.py is the program.

A lesson builds one program step by step. The program is written once, and marks in it say in
which steps a line is there:

    #: 4                        the lines below come in step 4 (this line itself is not shown)
    star.y += 4     #: 3-5      only this line: there in steps 3 to 5 (3: from step 3 on)

So every step is a whole program that runs, and the page can show what is new in it. In the text
[[4 at=60 tap@10]] stands for the program of step 4 and its picture:

    at=60,120                   the frames to draw (without it, frame 45)
    tap@10   tap@10:300,200     a tap at a frame, at a place (200,380 if it is not given)
    touch@10-60:300,500         a finger that is down from a frame to a frame
    seed=2                      other random numbers, for a better picture
    right@0-40   a@30-32        a button that is held

Standard library only.
"""

import os
import re

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "learn")
LESSONS = ["scene", "stars", "jumper", "monsters"]
MARK = re.compile(r"\s*#: (\d+)(?:-(\d+))?$")


def read(name):
    with open(os.path.join(FOLDER, name), encoding="utf-8") as f:
        return f.read()


class Program:
    def __init__(self, source):
        self.lines = []             # (text, first step, last step)
        block = (1, 999)
        for line in source.rstrip().split("\n"):
            m = MARK.search(line)
            steps = (int(m[1]), int(m[2] or 999)) if m else block
            text = line[:m.start()] if m else line
            if m and not text.strip():
                block = steps
            else:
                self.lines.append((text, *steps))
        self.steps = max(first for _, first, _ in self.lines)

    def step(self, n):
        """[(line, "" or "new" or "gone")] of step n. Nothing is marked if all of it is new."""
        out = []
        for text, first, last in self.lines:
            if first <= n <= last:
                if text or [t for t, how in out if how != "gone"][-2:] != ["", ""]:
                    out.append((text, "new" if first == n else ""))
            elif last == n - 1:
                out.append((text, "gone"))
        while out and not out[-1][0]:
            out.pop()
        if not any(text and how == "" for text, how in out if not text.startswith(("from ", "import "))):
            out = [(text, "") for text, how in out if how != "gone"]
        return out

    def code(self, n):
        return "\n".join(text for text, how in self.step(n) if how != "gone") + "\n"


def important(lines, near=2):
    """The numbers of the lines that show what is new and where it goes: the new lines, a few
    around them, and the while, class and def they are in."""
    keep = set()
    for i, (text, how) in enumerate(lines):
        if not how or not text:
            continue
        keep.update(range(max(0, i - near), min(len(lines), i + near + 1)))
        indent = len(text) - len(text.lstrip())
        for j in range(i - 1, -1, -1):
            above = lines[j][0]
            if above and lines[j][1] != "gone" and len(above) - len(above.lstrip()) < indent:
                indent = len(above) - len(above.lstrip())
                keep.add(j)
    # A gap of one or two lines is not worth hiding
    for i in range(len(lines)):
        if i not in keep and any(a in keep for a in (i - 1, i - 2)) and any(b in keep for b in (i + 1, i + 2)):
            keep.add(i)
    return keep


def parse(text):
    """{"title", "about", "blocks": [("h2" or "p" or "try" or "list" or "steps" or "code" or "program", ...)]}"""
    head, _, body = text.partition("\n\n")
    title, about = head.split("\n", 1)
    out = []
    for part in re.findall(r"```\n.*?\n```|(?:[^\n]+\n?)+", body, re.S):
        part = part.strip()
        flat = " ".join(x.strip() for x in part.split("\n"))
        m = re.fullmatch(r"\[\[(\w+)(.*)\]\]", flat)
        if m and m[1].isdigit():
            out.append(("program", int(m[1]), shots(m[2])))
        elif m:
            out.append((m[1], None))
        elif part.startswith("## "):
            out.append(("h2", flat[3:]))
        elif part.startswith("> "):
            out.append(("try", " ".join(x.lstrip("> ") for x in part.split("\n"))))
        elif part.startswith("- "):
            out.append(("list", [" ".join(x.split()) for x in re.split(r"^- ", part, flags=re.M) if x]))
        elif part.startswith("1. "):
            out.append(("steps", [" ".join(x.split()) for x in re.split(r"^\d+\. ", part, flags=re.M) if x]))
        elif part.startswith("```"):
            out.append(("code", part.strip("`\n")))
        else:
            out.append(("p", flat))
    return {"title": title.lstrip("# "), "about": about.replace("\n", " "), "blocks": out}


def shots(words):
    """(frames to draw, {frame: [events of the player]}, seed of the random numbers)"""
    frames, events, seed = [45], {}, 1
    for word in words.split():
        if word.startswith("at="):
            frames = [int(x) for x in word[3:].split(",")]
            continue
        if word.startswith("seed="):
            seed = int(word[5:])
            continue
        what, when, where = re.fullmatch(r"(\w+)@([\d-]+)(?::([\d,]+))?", word).groups()
        first, _, last = when.partition("-")
        first, last = int(first), int(last or int(first) + 3)
        x, y = map(int, (where or "200,380").split(","))
        if what in ("tap", "touch"):
            pair = {"t": "down", "x": x, "y": y}, {"t": "up", "x": x, "y": y}
        else:
            pair = {"t": "key", "k": what, "v": True}, {"t": "key", "k": what, "v": False}
        events.setdefault(first, []).append(pair[0])
        events.setdefault(last, []).append(pair[1])
    return frames, events, seed
