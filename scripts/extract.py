#!/usr/bin/env python3
"""extract.py — turn a book file into chapters.json for the reading desk.

Usage:
  python3 extract.py BOOK.pdf --workdir ./work --title "Book Title" --author "Book Author"
  python3 extract.py BOOK.epub --workdir ./work
  python3 extract.py BOOK.txt  --workdir ./work --split "CHAPTER"

Produces:  <workdir>/chapters.json   ([{n,title,paras}] — paragraphs already cleaned)
Report:    <workdir>/extract_report.txt  (chapter count, first/last paragraph of each — READ THIS,
           it is the only reliable way to confirm the split is sane)

Chapter splitting strategy, in order:
  1. --manual <json>  explicit list: [{"title":"...","start_page":12,"end_page":30}]  (PDF only) — most reliable
  2. PDF outline / EPUB spine / TXT heading lines matching --split
  3. heading heuristic: short lines with no terminal punctuation that are all-caps or Title Case,
     appearing at the top of a page (PDF) or on their own line (EPUB/TXT)

PDF paragraph detection: a new paragraph starts when the line is indented further than --indent-x
(default: auto = median left margin + 6pt). Lines are re-joined otherwise.
"""
from functools import partial
from builtins import open as _open

import argparse, json, os, re, sys, statistics

# All project text files use UTF-8 on every platform.
open = partial(_open, encoding="utf-8")


def clean(s):
    s = s.replace("\u00ad", "")
    s = re.sub(r"([A-Za-z])-\s+([a-z])", r"\1\2", s)  # de-hyphenate line breaks
    s = re.sub(r"\s+", " ", s)
    return s.strip()


# ---------------- PDF ----------------
def pdf_lines(page):
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            txt = "".join(s["text"] for s in l["spans"])
            if txt.strip():
                out.append(
                    (round(l["bbox"][0], 1), round(l["bbox"][1], 1), txt.strip())
                )
    out.sort(key=lambda x: (x[1], x[0]))
    return out


def pdf_extract(path, args, report):
    import pymupdf

    doc = pymupdf.open(path)
    n = doc.page_count
    drop = set()
    for token in filter(None, args.drop_pages.split(",")):
        span = list(map(int, token.split("-")))
        drop.update(range(span[0], span[-1] + 1))
    report.append(f"Excluded pages (zero based): {sorted(drop)}")
    # median left edge of body lines = paragraph margin
    xs = []
    for i in range(min(n, 60)):
        for x0, y, t in pdf_lines(doc[i]):
            if len(t) > 25:
                xs.append(x0)
    base = statistics.median(xs) if xs else 60
    indent_x = args.indent_x if args.indent_x is not None else base + 6

    # chapter starts
    starts = []  # (page, title)
    if args.manual:
        for m in json.load(open(args.manual)):
            starts.append((m["start_page"], m["title"], m.get("end_page")))
        starts.sort()
        bounds = [
            (
                s[0],
                (
                    s[2]
                    if s[2] is not None
                    else (starts[i + 1][0] if i + 1 < len(starts) else n)
                ),
                s[1],
            )
            for i, s in enumerate(starts)
        ]
    else:
        toc = doc.get_toc() or []
        chapter_pages = {}
        for lvl, title, page in toc:
            if lvl <= 2 and page > 0 and page - 1 not in chapter_pages:
                chapter_pages[page - 1] = title.strip()
        if len(chapter_pages) >= 2:
            ps = sorted(chapter_pages)
            bounds = [
                (ps[i], ps[i + 1] if i + 1 < len(ps) else n, chapter_pages[ps[i]])
                for i in range(len(ps))
            ]
            report.append(f"chapters from PDF outline: {len(bounds)}")
        else:
            bounds = []
            for i in range(n):
                lines = [l[2] for l in pdf_lines(doc[i])]
                if not lines:
                    continue
                first = lines[0]
                if re.fullmatch(r"\d{1,3}", first) and len(lines) > 1:
                    t = " ".join(lines[1:4])
                    if len(t) < 110 and not t.endswith("."):
                        bounds.append((i, None, t))
                elif (
                    len(first) < 90
                    and not re.search(r"[.!?,;:—]$", first)
                    and (first.isupper() or first.istitle())
                ):
                    bounds.append((i, None, first))
            bounds = [
                (b[0], bounds[i + 1][0] if i + 1 < len(bounds) else n, b[2])
                for i, b in enumerate(bounds)
            ]
            report.append(f"chapters from heading heuristic: {len(bounds)}")

    chapters = []
    if not bounds:
        bounds = [(0, n, args.title or "Reading")]
    for idx, (pg, end, title) in enumerate(bounds, 1):
        lines = pdf_lines(doc[pg])
        tw = set(re.findall(r"[A-Za-z]+", title.lower()))
        skip_y = None
        for x0, y, t in lines:
            if re.fullmatch(r"\d{1,3}", t):
                continue
            ws = set(re.findall(r"[A-Za-z]+", t.lower()))
            headingish = t.isupper() or (
                len(t) < 95
                and not re.search(r"[.!?…”]$", t)
                and len(ws & tw) / max(1, len(tw)) > 0.5
            )
            if headingish:
                skip_y = y
                continue
            break
        paras, cur = [], ""
        for pgi in range(pg, min(end, n)):
            if pgi in drop:
                continue
            for x0, y, t in pdf_lines(doc[pgi]):
                if re.fullmatch(r"[0-9]{1,4}", t):
                    continue
                if pgi == pg and skip_y is not None and y <= skip_y:
                    continue
                if not cur:
                    cur = t
                elif x0 > indent_x:
                    paras.append(cur)
                    cur = t
                else:
                    cur += " " + t
        if cur:
            paras.append(cur)
        paras = [p for p in (clean(x) for x in paras) if len(p) > 1]
        # drop leftover heading fragments at the top of the chapter
        if paras:
            chapters.append(
                {"n": len(chapters) + 1, "title": clean(title), "paras": paras}
            )
    return chapters


# ---------------- EPUB ----------------
def epub_extract(path, args, report):
    try:
        import ebooklib
        from ebooklib import epub
        from bs4 import BeautifulSoup
    except ImportError:
        sys.exit("epub support needs: pip install ebooklib beautifulsoup4")
    book = epub.read_epub(path)
    items = [book.get_item_with_id(i) for i, linear in book.spine if linear != "no"]
    items = [
        i
        for i in items
        if i
        and i.get_type() == ebooklib.ITEM_DOCUMENT
        and not isinstance(i, epub.EpubNav)
    ]
    chapters = []
    for it in items:
        soup = BeautifulSoup(it.get_content(), "html.parser")
        for tag in soup(["script", "style", "nav"]):
            tag.decompose()
        h = soup.find(["h1", "h2", "h3"])
        title = (
            clean(h.get_text())
            if h
            else clean(it.get_name().split("/")[-1].rsplit(".", 1)[0])
        )
        paras = [clean(p.get_text()) for p in soup.find_all("p")]
        paras = [p for p in paras if p]
        if not paras:
            continue
        chapters.append(
            {
                "n": len(chapters) + 1,
                "title": title or f"Chapter {len(chapters) + 1}",
                "paras": paras,
            }
        )
    report.append(f"chapters from epub documents: {len(chapters)}")
    return chapters


# ---------------- TXT ----------------
def txt_extract(path, args, report):
    text = open(path, encoding="utf-8-sig").read()
    text = re.split(r"(?im)^\*\*\* END OF (?:THE|THIS) PROJECT GUTENBERG", text)[0]
    pat = (
        args.split
        or r"(?m)^(?:(?:CHAPTER|Chapter)[ \t]+[\w]+|(?:PART|Part)[ \t]+(?:[0-9]+|[IVXLCDM]+|One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten)\b)[^\n]*$"
    )
    marks = list(re.finditer(pat, text, re.MULTILINE))
    if not marks and args.split:
        sys.exit("No headings match --split")
    chapters = []
    for i in range(len(marks) or 1):
        title = marks[i].group().strip() if marks else (args.title or "Reading")
        block = text[
            marks[i].end() if marks else 0 : (
                marks[i + 1].start() if i + 1 < len(marks) else len(text)
            )
        ]
        paras = [clean(x) for x in re.split(r"\n[ \t]*\n+", block.strip()) if clean(x)]
        if (
            len(paras) > 1
            and re.fullmatch(r"(?i)(?:chapter|part)\s+[\w]+", title)
            and len(paras[0]) < 90
            and not re.search(r"[.!?”]$", paras[0])
        ):
            title = paras.pop(0)
        if paras:
            chapters.append(
                {"n": len(chapters) + 1, "title": clean(title), "paras": paras}
            )
    report.append(f"chapters from text regex: {len(chapters)}")
    return chapters


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("--workdir", default="work")
    ap.add_argument("--title", default="")
    ap.add_argument("--author", default="")
    ap.add_argument(
        "--manual", default=None, help="JSON list of {title,start_page,end_page} (PDF)"
    )
    ap.add_argument(
        "--indent-x",
        type=float,
        default=None,
        help="left edge (pt) below which a line continues the paragraph",
    )
    ap.add_argument("--split", default=None, help="regex for chapter headings (TXT)")
    ap.add_argument(
        "--drop-pages",
        default="",
        help='comma list of page ranges to drop, e.g. "0-4,360-374" (PDF)',
    )
    args = ap.parse_args()

    os.makedirs(args.workdir, exist_ok=True)
    report = []
    ext = args.book.lower().rsplit(".", 1)[-1]
    if ext == "pdf":
        chapters = pdf_extract(args.book, args, report)
    elif ext == "epub":
        chapters = epub_extract(args.book, args, report)
    else:
        chapters = txt_extract(args.book, args, report)

    if not chapters:
        sys.exit("No readable paragraphs. Check the source or use OCR first.")
    for i, c in enumerate(chapters, 1):
        c["n"] = i
    json.dump(
        chapters,
        open(os.path.join(args.workdir, "chapters.json"), "w"),
        ensure_ascii=False,
        indent=0,
    )
    meta = {"title": args.title, "author": args.author}
    json.dump(
        meta,
        open(os.path.join(args.workdir, "book.json"), "w"),
        ensure_ascii=False,
        indent=1,
    )

    words = sum(len(p.split()) for c in chapters for p in c["paras"])
    rep = [f"chapters: {len(chapters)}", f"total words: {words}"] + report
    for c in chapters:
        rep.append(
            f"[{c['n']}] {c['title']}  | {len(c['paras'])} paras | {sum(len(p.split()) for p in c['paras'])} words"
        )
        rep.append("    first: " + c["paras"][0][:150])
        rep.append("    last : " + c["paras"][-1][:150])
    open(os.path.join(args.workdir, "extract_report.txt"), "w").write("\n".join(rep))
    print("\n".join(rep[:6]))
    print("... full report in", os.path.join(args.workdir, "extract_report.txt"))


if __name__ == "__main__":
    main()
