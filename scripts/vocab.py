#!/usr/bin/env python3
"""vocab.py — build data.json (gloss + ipa + difficulty + summaries) for the reading desk.

Run inside the workdir produced by extract.py:

  python3 vocab.py --workdir ./work

Optional inputs it picks up automatically from --workdir:
  gloss.tsv       word<TAB>pos<TAB>simple English definition      (your hand-written layer, wins over the dictionary)
  zhw.tsv         word<TAB>Chinese gloss                          (shown when the reader selects a sentence)
  summaries.json  {"1": {"s": "one-paragraph model summary", "p": ["key point", ...]}, ...}
  book.json       {"title": ..., "author": ...}                    (written by extract.py)

Outputs:
  data.json       (chapters + gloss + ipa + z + zhw + sums + meta)
  vocab_report.txt  (coverage, and the uncovered high-frequency words worth hand-glossing)
"""
from functools import partial
from builtins import open as _open

import argparse, gzip, json, os, re, sys
from collections import Counter, defaultdict

# All project text files use UTF-8 on every platform.
open = partial(_open, encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")


def load_assets():
    from wordfreq import zipf_frequency

    return zipf_frequency


def plainify(d):
    d = d.strip()
    d = re.sub(r"\(.*?\)", "", d).strip()
    d = re.sub(r"^of( or relating to)?\s+", "about ", d, flags=re.I)
    d = re.sub(r"in a (\w+) manner", r"in a \1 way", d)
    d = re.sub(
        r"\s*;\s*(act|feel|give|be|have|make|cause|provide|produce|consist|include|as in)\b.*$",
        "",
        d,
    )
    d = re.sub(r"^(a|the) person who ", "someone who ", d)
    d = re.sub(r"^(one|he|she) who ", "someone who ", d)
    d = re.sub(r"with (the )?intent(ion)? (to|of) ", "in order to ", d)
    return re.sub(r"\s+", " ", d).strip(" ;,")[:190]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--max-senses", type=int, default=4)
    args = ap.parse_args()
    W = args.workdir
    try:
        zipf_frequency = load_assets()
        from nltk.stem import PorterStemmer as _PS

        ps = _PS()
    except ImportError:
        print(
            "Basic mode: using spelling and book frequency, no external frequency corpus."
        )

        class Basic:
            def stem(self, w):
                return w.removesuffix("'s")

        ps = Basic()

        def zipf_frequency(w, lang):
            return min(6.8, 3.5 + (1.4 if len(w) < 5 else 0) + min(2.2, surf[w] * 0.07))

    chap = json.load(open(os.path.join(W, "chapters.json")))
    book = (
        json.load(open(os.path.join(W, "book.json")))
        if os.path.exists(os.path.join(W, "book.json"))
        else {}
    )

    with gzip.open(os.path.join(ASSETS, "wordset.json.gz"), "rt", encoding="utf-8") as f:
        ws = {k.lower(): v for k, v in json.load(f).items()}
    ipa = {}
    for line in open(os.path.join(ASSETS, "ipa_en.txt")):
        p = line.rstrip("\n").split("\t")
        if len(p) >= 2:
            ipa[p[0].lower()] = p[1].split(",")[0].strip()

    hand = {}
    nameset = set()
    gp = os.path.join(W, "gloss.tsv")
    if os.path.exists(gp):
        for line in open(gp):
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3:
                hand[p[0].lower()] = (p[1], p[2])
    np_ = os.path.join(W, "names.tsv")
    if os.path.exists(np_):
        for line in open(np_):
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3:
                hand[p[0].lower()] = (p[1], p[2])
                nameset.add(p[0].lower())

    surf = Counter()
    for c in chap:
        for p in c["paras"]:
            for w in re.findall(r"[A-Za-z][A-Za-z’'-]*[A-Za-z]", p):
                surf[w.lower().replace("’", "'")] += 1

    groups = defaultdict(list)
    for w in surf:
        groups[ps.stem(w)].append(w)
    form2g = {w: g for g, fs in groups.items() for w in fs}
    g2hand = {}
    for k, v in hand.items():
        g2hand.setdefault(form2g.get(k, ps.stem(k)), (k, v))

    IRREG = {
        "went": "go",
        "gone": "go",
        "took": "take",
        "taken": "take",
        "came": "come",
        "brought": "bring",
        "bought": "buy",
        "caught": "catch",
        "threw": "throw",
        "thrown": "throw",
        "met": "meet",
        "ran": "run",
        "meant": "mean",
        "grew": "grow",
        "grown": "grow",
        "knew": "know",
        "known": "know",
        "told": "tell",
        "gave": "give",
        "given": "give",
        "sat": "sit",
        "stood": "stand",
        "saw": "see",
        "seen": "see",
        "said": "say",
        "made": "make",
        "found": "find",
        "held": "hold",
        "kept": "keep",
        "left": "leave",
        "lost": "lose",
        "paid": "pay",
        "sent": "send",
        "spent": "spend",
        "thought": "think",
        "understood": "understand",
        "wore": "wear",
        "worn": "wear",
        "won": "win",
        "drove": "drive",
        "driven": "drive",
        "ate": "eat",
        "eaten": "eat",
        "fell": "fall",
        "fallen": "fall",
        "felt": "feel",
        "fought": "fight",
        "flew": "fly",
        "flown": "fly",
        "forgot": "forget",
        "forgotten": "forget",
        "got": "get",
        "gotten": "get",
        "hung": "hang",
        "heard": "hear",
        "hid": "hide",
        "hidden": "hide",
        "hit": "hit",
        "hurt": "hurt",
        "laid": "lay",
        "led": "lead",
        "lent": "lend",
        "lit": "light",
        "rode": "ride",
        "ridden": "ride",
        "rang": "ring",
        "rose": "rise",
        "risen": "rise",
        "shook": "shake",
        "shaken": "shake",
        "shone": "shine",
        "shot": "shoot",
        "sang": "sing",
        "sung": "sing",
        "sank": "sink",
        "slept": "sleep",
        "spoke": "speak",
        "spoken": "speak",
        "stole": "steal",
        "stolen": "steal",
        "stuck": "stick",
        "struck": "strike",
        "swam": "swim",
        "swum": "swim",
        "swore": "swear",
        "swept": "sweep",
        "taught": "teach",
        "tore": "tear",
        "torn": "tear",
        "woke": "wake",
        "woken": "wake",
        "wrote": "write",
        "written": "write",
    }

    def lookup_ws(w):
        if w in IRREG and IRREG[w] in ws:
            return ws[IRREG[w]]
        if w in ws:
            return ws[w]
        for suf in ["s", "es", "ed", "ing", "d", "er", "ly"]:
            if w.endswith(suf) and w[: -len(suf)] in ws:
                return ws[w[: -len(suf)]]
        return None

    def senses_of(entry):
        out = []
        for m in entry["meanings"][:5]:
            dd = plainify(m.get("def", ""))
            sp = (m.get("speech_part") or "").replace("_", " ")
            syn = [
                x
                for x in (m.get("synonyms") or [])
                if isinstance(x, str) and " " not in x
            ][:3]
            if dd and all(o[1] != dd for o in out):
                out.append([sp[:4], dd, syn])
        return out[: args.max_senses]

    gloss = {}
    for g, fs in groups.items():
        if g in g2hand:
            named = g2hand[g][0] in nameset
            for w in fs:
                gloss[w] = {
                    "d": g2hand[g][1][1],
                    "p": g2hand[g][1][0],
                    "s": [],
                    **({"n": 1} if named else {}),
                }
            continue
        entry, cand0 = None, None
        for cand in fs:
            if cand in ws:
                entry, cand0 = ws[cand], cand
                break
            if cand.endswith("'s") and cand[:-2] in ws:
                entry, cand0 = ws[cand[:-2]], cand
                break
            if cand in IRREG and IRREG[cand] in ws:
                entry, cand0 = ws[IRREG[cand]], cand
                break
        if not entry:
            continue
        ss = senses_of(entry)
        if ss:
            for w in fs:
                gloss[w] = {"s": ss, "k": 1}

    # Exact senses and inflections have priority over stem matches.
    for word in surf:
        k = word.removesuffix("'s")
        if word in hand or k in hand:
            key = word if word in hand else k
            gloss[word] = {
                "d": hand[key][1],
                "p": hand[key][0],
                "s": [],
                "n": int(key in nameset),
            }
        elif not gloss.get(word, {}).get("d"):
            entry = lookup_ws(k)
            if entry and (ss := senses_of(entry)):
                gloss[word] = {"s": ss, "k": 1}
    for k, (pos, d) in hand.items():
        gloss[k] = {"d": d, "p": pos, "n": int(k in nameset)}
    for line in open(os.path.join(ASSETS, "core.tsv"), encoding="utf-8"):
        key, pos, d = line.strip().split(chr(9))
        if key not in hand:
            gloss[key] = {"d": d, "p": pos, "basic": 1}
    # second pass: explain every content word used inside an explanation
    WJ = re.compile(r"[A-Za-z][A-Za-z'-]*[A-Za-z]")
    for _ in range(2):
        need = set()
        for v in gloss.values():
            txt = [v.get("d", "")] if v.get("d") else []
            for x in v.get("s", []):
                txt += [x[1], " ".join(x[2])]
            for t in txt:
                for w in WJ.findall(t):
                    k = w.lower()
                    if k not in gloss and len(k) > 2:
                        need.add(k)
        for k in sorted(need):
            e = lookup_ws(k)
            if not e:
                continue
            ss = senses_of(e)
            if ss:

                def cost(x):
                    return (
                        sum(
                            1
                            for w in WJ.findall(x[1])
                            if zipf_frequency(w.lower(), "en") < 4.6
                        )
                        * 12
                        + len(x[1]) / 40
                    )

                best = min(ss, key=cost)
                gloss[k] = {"s": [[best[0], best[1], []]], "k": 1}

    z = {
        w: round(max(zipf_frequency(w, "en"), zipf_frequency(ps.stem(w), "en")), 1)
        for w in gloss
    }

    zhw = {}
    zp = os.path.join(W, "zhw.tsv")
    if os.path.exists(zp):
        for line in open(zp):
            p = line.rstrip("\n").split("\t")
            if len(p) >= 2:
                zhw[p[0].lower()] = p[1]

    sums = {}
    sp = os.path.join(W, "summaries.json")
    if os.path.exists(sp):
        sums = {str(k): v for k, v in json.load(open(sp)).items()}

    for w in surf:
        if w not in ipa and w.endswith("'s") and w[:-2] in ipa:
            ipa[w] = ipa[w[:-2]]
    for k in surf:
        if k not in zhw and k.removesuffix("'s") in zhw:
            zhw[k] = zhw[k.removesuffix("'s")]
    data = {
        "meta": book,
        "zhw": zhw,
        "sums": sums,
        "chapters": [
            {"n": c["n"], "title": c["title"], "paras": c["paras"]} for c in chap
        ],
        "gloss": gloss,
        "ipa": {
            w: ipa[w]
            .replace("\u026b", "l")
            .replace("\u025d", "\u025cr")
            .replace("\u025a", "\u0259r")
            for w in gloss
            if w in ipa
        },
        "z": z,
    }
    json.dump(
        data,
        open(os.path.join(W, "data.json"), "w"),
        ensure_ascii=False,
        separators=(",", ":"),
    )

    if not surf:
        sys.exit("No English tokens found")
    covered = sum(n for w, n in surf.items() if w in gloss)
    total = sum(surf.values())
    miss = [
        (w, n)
        for w, n in surf.items()
        if w not in gloss and zipf_frequency(w, "en") < 5.2
    ]
    miss.sort(key=lambda x: -x[1])
    rep = [
        f"words in book: {len(surf)} | tokens: {total}",
        f"gloss entries: {len(gloss)} | token coverage: {covered / total:.1%}",
        f"zhw entries: {len(zhw)} | chapter summaries: {len(sums)}",
        f'data.json: {os.path.getsize(os.path.join(W, "data.json")) / 1e6:.2f} MB',
        "",
        "top uncovered words (consider a hand-written gloss.tsv line for these):",
        " ".join(f"{w}({n})" for w, n in miss[:150]),
    ]
    open(os.path.join(W, "vocab_report.txt"), "w").write("\n".join(rep))
    print("\n".join(rep))

    if not sums:
        print(
            "\nWARNING: no summaries.json — the end-of-chapter model summary will be empty."
        )
    if not zhw:
        print(
            "WARNING: zhw.tsv missing or small — add keyword translations or local sentence notes."
        )


if __name__ == "__main__":
    main()
