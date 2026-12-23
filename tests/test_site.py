"""The website builds, its links lead somewhere, and the text for AI has every name."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser

import nanogame

BUILD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site", "build.py")
VOID = {"meta", "link", "br", "img", "hr", "input"}


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids, self.links, self.open, self.wrong, self.h1 = [], [], [], [], 0
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.h1 += tag == "h1"
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag in ("a", "link") and "href" in attrs and attrs.get("rel") != "canonical":
            self.links.append(attrs["href"])
        if tag not in VOID:
            self.open.append(tag)

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if not self.open or self.open.pop() != tag:
            self.wrong.append(tag)


@unittest.skipUnless(os.path.exists(BUILD), "the website is only in the repository")
class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        r = subprocess.run([sys.executable, BUILD, folder.name], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        cls.files = {}
        for where, _, names in os.walk(folder.name):
            for name in names:
                path = os.path.join(where, name)
                with open(path, encoding="utf-8", errors="replace") as f:
                    cls.files["/" + os.path.relpath(path, folder.name).replace(os.sep, "/")] = f.read()
        cls.pages = {k: Page(v) for k, v in cls.files.items() if k.endswith(".html")}

    def test_pages_are_whole(self):
        self.assertGreater(len(self.pages), 25)
        for name, page in self.pages.items():
            with self.subTest(name):
                self.assertEqual((page.wrong, page.open, page.h1), ([], [], 1))
                self.assertEqual(len(page.ids), len(set(page.ids)), "an id twice")

    def test_links_lead_somewhere(self):
        for name, page in self.pages.items():
            for link in page.links:
                if link.startswith("https://"):
                    continue
                with self.subTest(name + " -> " + link):
                    path, _, part = link.partition("#")
                    path = path or name
                    path += "index.html" if path.endswith("/") else ""
                    self.assertIn(path, self.files)
                    if part:
                        self.assertIn(part, self.pages[path].ids)

    def test_what_search_engines_read(self):
        def data(page):
            return json.loads(re.search(r'ld\+json">(.*?)</script>', page, re.S)[1])

        for name, page in self.files.items():
            if name.endswith(".html") and name != "/404.html":
                with self.subTest(name):
                    self.assertEqual(data(page)["@context"], "https://schema.org")
                    self.assertNotIn("{{", page)
                    self.assertIn("uz%s</loc>" % name.replace("index.html", ""), self.files["/sitemap.xml"])
        self.assertGreater(len(data(self.files["/index.html"])["@graph"][1]["mainEntity"]), 5)

    def test_the_text_for_ai_has_every_name(self):
        text = self.files["/llms-full.txt"]
        for name in nanogame.__all__:
            self.assertRegex(text, r"\b%s\b" % name)
        for cls in (nanogame._Thing, nanogame.Group):
            for name in vars(cls):
                if not name.startswith("_"):
                    self.assertRegex(text, r"\.%s\b" % name)
        self.assertEqual(text.count("```") % 2, 0)


if __name__ == "__main__":
    unittest.main()
