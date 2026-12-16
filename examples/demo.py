"""Build the included reading sample without a network connection."""

from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"


def build(out):
    with TemporaryDirectory() as tmp:

        def run(script, *args):
            subprocess.run(
                [sys.executable, SCRIPTS / script, *args, "--workdir", tmp], check=True
            )

        for asset in [
            "gloss.tsv",
            "notes.json",
            "summaries.json",
            "artwork.json",
            "art.webp",
        ]:
            shutil.copy(HERE / asset, tmp)
        run(
            "extract.py",
            HERE / "sample.txt",
            "--title",
            "The Wonderful Wizard of Oz",
            "--author",
            "L. Frank Baum · Excerpt",
        )
        run("vocab.py")
        run("build.py", "--out", out)


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("Leaf.html"))
