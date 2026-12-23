"""Every example plays 15 seconds with a fake player, without errors."""

import glob
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Examples(unittest.TestCase):
    def test_all(self):
        files = sorted(glob.glob(os.path.join(ROOT, "examples", "*.py")))
        self.assertTrue(files)
        r = subprocess.run([sys.executable, "-m", "nanogame", "check", *files], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
