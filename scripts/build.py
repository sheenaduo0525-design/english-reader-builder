"""Build a portable reading desk. No remote resources are needed to read."""

import json, base64, hashlib, argparse, sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--workdir", type=Path, default=Path("."))
parser.add_argument("--out", type=Path, required=True)
parser.add_argument(
    "--english-only",
    action="store_true",
    help="Disable selection notes and online translation",
)
parser.add_argument("--draft", action="store_true")
args = parser.parse_args()
W = args.workdir


def load(n, default=None):
    path = W / (n + ".json")
    return json.loads(path.read_text(encoding="utf8")) if path.exists() else default


data = load("data")
if not data or not data.get("chapters"):
    sys.exit("Run extract and vocab first.")
ch = data["chapters"]
if any(c["n"] != i or not c["paras"] for i, c in enumerate(ch, 1)):
    sys.exit("Check chapter numbers or empty text")
data["sums"] = load("summaries", data.get("sums", {}))
invalid = []
for c in ch:
    v = data["sums"].get(str(c["n"]), {})
    if (
        not v.get("s", "").strip()
        or not isinstance(v.get("p"), list)
        or len(v.get("p", [])) != 3
        or not all(isinstance(a, str) and a.strip() for a in v.get("p", []))
    ):
        invalid.append(str(c["n"]))
if invalid and not args.draft:
    sys.exit(
        "Missing summary or three prompts for chapters "
        + ",".join(invalid)
        + " (use --draft for preview)"
    )
data["key"] = hashlib.sha256(
    json.dumps(
        [data["meta"], [c["title"] for c in ch], ch[0]["paras"][0]], sort_keys=True
    ).encode()
).hexdigest()[:16]
data["notes"] = load("notes", {})
data["englishOnly"] = args.english_only
if args.english_only:
    data["notes"] = {}
    data["zhw"] = {}
data["credits"] = (Path(__file__).resolve().parents[1] / "assets/NOTICE.txt").read_text(
    encoding="utf-8"
)
data["artwork"] = load("artwork", [])
if (W / "art.webp").exists():
    if (
        not isinstance(data["artwork"], list)
        or len(data["artwork"]) != len(ch)
        or any(type(i) is not int or i not in range(4) for i in data["artwork"])
    ):
        sys.exit("Check artwork.json. One index from 0 to 3 per chapter.")
    data["art"] = (
        "data:image/webp;base64,"
        + base64.b64encode((W / "art.webp").read_bytes()).decode()
    )
html = (Path(__file__).resolve().parents[1] / "assets/reader_template.html").read_text(
    encoding="utf8"
)
assert html.count("__DATA__") == 1
js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
args.out.write_text(html.replace("__DATA__", js), encoding="utf8")
print(
    args.out,
    len(ch),
    "chapters",
    len(data["gloss"]),
    "entries",
    args.out.stat().st_size,
    "bytes",
)
