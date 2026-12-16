"""Integration checks using only the standard library."""

from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReaderTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.page = self.work / "reader.html"

    def script(self, name, *args, ok=True):
        result = subprocess.run(
            [sys.executable, ROOT / "scripts" / name, *args, "--workdir", self.work],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stderr

    def test_short_chapter_and_body_text(self):
        source = self.work / "sample.txt"
        source.write_text(
            "Chapter I\n\nThe start.\n\nPart of the path was wet.\n\nChapter II\n\nHome.",
            encoding="utf-8",
        )
        self.script("extract.py", source)
        chapters = json.loads((self.work / "chapters.json").read_text(encoding="utf-8"))
        self.assertEqual(len(chapters), 2)
        self.assertEqual(chapters[-1]["paras"], ["Home."])

    def test_draft_and_unsafe_text(self):
        data = {
            "meta": {"title": "Test"},
            "chapters": [
                {
                    "title": "One",
                    "n": 1,
                    "paras": ["</script><script>alert(1)</script>"],
                }
            ],
            "gloss": {},
        }
        (self.work / "data.json").write_text(json.dumps(data), encoding="utf-8")
        args = ["--out", self.page]
        self.assertIn("Missing summary", self.script("build.py", *args, ok=False))
        self.script("build.py", *args, "--draft", "--english-only")
        page = self.page.read_text(encoding="utf-8")
        self.assertNotIn("</script><script>alert", page)
        self.assertIn('"englishOnly":true', page)
        (self.work / "art.webp").write_bytes(b"test")
        self.assertIn("artwork", self.script("build.py", *args, "--draft", ok=False))

    def test_end_to_end(self):
        subprocess.run(
            [sys.executable, ROOT / "examples/demo.py", self.page],
            check=True,
            stdout=subprocess.PIPE,
        )
        page = self.page.read_text(encoding="utf-8")
        for phrase in [
            "The Cyclone",
            "covered with grass",
            "a green plant",
            "data:image/webp;base64,",
            "Wordset, Inc.",
            "Who lived with Dorothy?",
        ]:
            self.assertIn(phrase, page)
        self.assertNotIn("__DATA__", page)


if __name__ == "__main__":
    unittest.main()
