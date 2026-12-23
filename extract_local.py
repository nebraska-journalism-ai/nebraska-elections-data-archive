#!/usr/bin/env python3
"""Extract local board races (community colleges, Learning Community, natural resources districts, the Metropolitan
Utilities District, public power, reclamation and Educational Service Units) into a long/tidy CSV.

    python3 extract_local.py            # check, then write data/local_results.csv
    python3 extract_local.py --list     # also print every race

One row per election x race x jurisdiction x candidate, like race_results.csv. Nothing is written unless every check
passes. See data/local_results.ERRATA.md. The five scanned books come from corrections/local_<book>.txt, transcribed from
the page images.

How a page is read: a county name followed by numbers is a row; rows stacked in one place are a table. The header above
the rows gives the candidates, the label above the header gives the district, and the heading above that gives the board.
"""
import csv
import re
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import pdfplumber

from ocr_registration import COUNTIES
from race_blocks import center_x, center_y, cluster_lines
from race_text_tables import assign_groups

ROOT = Path(__file__).resolve().parent
# PDF pages of the local section of each book. The first page may still hold the end of the Legislature or Regents.
BOOKS = {
    "2002_primary": (48, 59), "2004_primary": (33, 54), "2004_general": (33, 70), "2008_primary": (39, 59),
    "2008_general": (27, 63), "2010_primary": (32, 46), "2010_general": (38, 72), "2012_primary": (37, 60),
    "2012_general": (23, 55), "2014_primary": (40, 57), "2014_general": (34, 66), "2016_primary": (26, 37),
    "2016_general": (32, 59), "2018_primary": (35, 48), "2018_general": (31, 64), "2020_primary": (30, 42),
    "2020_general": (36, 78), "2022_primary": (36, 49), "2022_general": (39, 81), "2024_primary": (31, 44),
    "2024_general": (32, 73), "2026_primary": (40, 54), "2026_general": (40, 82),
}
NEWSPAPER = {"2016_general", "2018_general"}  # text runs down the left column, then down the right one
SCANS = ("2000_primary", "2000_general", "2002_general", "2006_primary", "2006_general")
OFFICES = [("community college", "Community College Board of Governors"), ("learning community", "Learning Community Coordinating Council"),
           ("natural resources", "Natural Resources District Board"), ("utilities district", "Metropolitan Utilities District Board"),
           ("reclamation", "Reclamation District Board"), ("educational service unit", "Educational Service Unit Board"),
           ("public power", "Public Power District Board"), ("irrigation", "Public Power District Board")]
NUM = re.compile(r"^\d[\d,]*$")
MARK = re.compile("[\u2713\u2714\uf0fc\uf050]")
WORDS = {w: i + 1 for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split())}
ORDINALS = {"first": "One", "second": "Two", "third": "Three", "fourth": "Four", "fifth": "Five"}
N = r"(\d+|" + "|".join(WORDS) + r")"
NAMES = {c.lower(): c for c in COUNTIES}
DISTRICT = re.compile(r"^(?:(sub)?dis?t[ri]*ct|subdivision|subcouncil|ward)\s*" + N + r"\b|^(?:[A-Z][A-Za-z]+ ){1,2}(?:Subdivision|Subdistrict|(?<=County )District)\b|^at[ -]large\b", re.I)
NOFILE = re.compile(r"no (?:candidates? )?(?:filings?|filed)|without oppo|write-in candidates only", re.I)
BOILER = re.compile(r"^(term length|term start|statutory|elected per|nominees per|auto-advance|nonpartisan primary|party affil|primary election ballot|"
                    r"general election\b|primary election|candidates\. |not appear|nominated to|“?.?vote for.? number|page\b|reported)", re.I)


def number(s):
    return WORDS.get(s.lower()) or int(s)


def to_int(s):
    return int(s.replace(",", ""))


def load(job):
    stem, pages = job
    out = []
    with pdfplumber.open(ROOT / "pdfs" / f"{stem}.pdf", pages=pages) as pdf:
        for p in pdf.pages:
            words = p.extract_words()
            if stem == "2022_general":  # winners carry a check mark drawn as a shape, not typed as a character
                for x0, top, x1, bottom in sorted({(c["x0"], c["top"], c["x1"], c["bottom"]) for c in p.curves if c["x1"] - c["x0"] < 14}):
                    words.append({"text": "\u2714", "x0": x0, "x1": x1, "top": top, "bottom": bottom})
            lines = [(r["x0"], r["top"], r["x1"], r["bottom"]) for r in list(p.rects) + list(p.lines)]
            out.append((stem, p.page_number, float(p.width), float(p.height), words, lines))
    return out


def find_rows(words):
    """Every county name or Total followed by numbers. Baselines within a row can differ by a few points."""
    rows, taken = [], set()
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if id(w) in taken:
            continue
        y = center_y(w)
        line = sorted((v for v in words if v["x0"] >= w["x0"] - 0.1 and abs(center_y(v) - y) <= 5.2), key=lambda v: v["x0"])
        name, j = None, 0
        for k in (2, 1):
            t = " ".join(re.sub(r"[*:]", "", v["text"]) for v in line[:k]).lower()
            if len(line) > k and (t in NAMES or t in ("total", "totals")):
                name, j = NAMES.get(t, "Total"), k
                break
        if not name and w["text"] == "Red" and any(v["text"] == "Willow" and abs(v["x0"] - w["x0"]) < 3 and 0 < v["top"] - w["top"] < 16 for v in words):
            name, j = "Red Willow", 1  # wrapped onto a second line
        if not name or line[0] is not w:
            continue
        nums, last = [], line[j - 1]
        while j < len(line) and NUM.match(line[j]["text"]):
            if nums and abs(center_y(line[j]) - center_y(nums[0])) > 4:
                j += 1
                continue
            nums.append(line[j])
            j += 1
        if not nums or any(id(n) in taken for n in nums):
            continue
        used = {id(v) for v in line[:j] if v in nums or v["x0"] <= last["x0"]}
        taken |= used
        rows.append({"name": name, "x0": w["x0"], "nums": nums, "y": y, "ids": used, "x1": nums[-1]["x1"]})
    return rows


def transposed(words):
    """A table printed on its side: counties across the top, candidates down the side (2014 general, p. 46)."""
    lines = cluster_lines(words)
    for i, ln in enumerate(lines):
        t = " ".join(w["text"] for w in ln)
        if not re.match(r"^(County )?([A-Z][a-z]+ ){2,}Total$", t) or not all(x.lower() in " ".join(NAMES).split() for x in t.split()[1:-1]):
            continue
        cols, k = [], 1 if ln[0]["text"] == "County" else 0
        while k < len(ln):
            two = " ".join(w["text"] for w in ln[k:k + 2]).lower()
            step = 2 if two in NAMES else 1
            cols.append(NAMES.get(two if step == 2 else ln[k]["text"].lower(), "Total"))
            k += step
        names, votes, ids, end = [], [], {id(w) for w in ln}, ln
        for q in lines[i + 1:]:
            nums = [w for w in q if NUM.match(w["text"])]
            if len(nums) != len(cols):
                break
            names.append(" ".join(w["text"] for w in q if w not in nums))
            votes.append(nums)
            ids |= {id(w) for w in q}
            end = q
        rows = [{"name": c, "x0": ln[0]["x0"], "nums": [v[k] for v in votes], "y": center_y(ln[0]), "ids": set(), "x1": ln[-1]["x1"]}
                for k, c in enumerate(cols)]
        return {"rows": rows, "x0": min(w["x0"] for w in end + ln), "x1": ln[-1]["x1"], "top": ln[0]["top"], "bottom": center_y(end[0]) + 5,
                "ncol": len(names), "htop": ln[0]["top"] - 1, "grid": False, "cell0": "", "names": names, "hids": ids,
                "lo": end[0]["x0"] - 6, "hi": ln[-1]["x1"] + 12}
    return None


def group(rows, words):
    used = {i for r in rows for i in r["ids"]}
    free = [w for w in words if id(w) not in used]
    tables = []
    for r in sorted(rows, key=lambda r: (r["y"], r["x0"])):
        best = None
        for t in tables:
            q = t["rows"][-1]
            if abs(q["x0"] - r["x0"]) > 25 or not 4 < r["y"] - q["y"] < 32 or abs(q["x1"] - r["x1"]) > 45:
                continue
            between = [w for w in free if q["y"] + 2 < center_y(w) < r["y"] - 2 and min(q["x0"], r["x0"]) - 5 < center_x(w) < r["x1"] + 5
                       and w["text"] != "Willow"]
            if not between:
                best = t
        if best:
            best["rows"].append(r)
        else:
            tables.append({"rows": [r]})
    for t in tables:
        t["x0"] = min(r["x0"] for r in t["rows"])
        t["x1"] = max(r["x1"] for r in t["rows"])
        t["top"] = min(w["top"] for w in t["rows"][0]["nums"])
        t["bottom"] = t["rows"][-1]["y"] + 5
    return tables


def header_of(t, words, lines, tables):
    """Find the header box above the first row and cut its words into the first cell and one name per column."""
    vert = [(a, b, c, d) for a, b, c, d in lines if c - a <= 2.5 and d - b >= 4 and t["x0"] - 14 <= a <= t["x1"] + 130]
    ncol = max(len(r["nums"]) for r in t["rows"])
    # vertical grid lines of the first row give the column edges; following them up gives the top of the header
    y = t["rows"][0]["y"]
    here = sorted(a for a, b, c, d in vert if b - 1 <= y <= d + 1)
    edges = []
    for x in here:
        if (not edges or x - edges[-1] > 4) and not (edges and edges[-1] > t["x1"] - 2):  # stop at the table's right side
            edges.append(x)
    grid = len(edges) >= ncol + 2 or (len(edges) >= ncol + 1 and edges[-1] > t["x1"] - 2)
    floor = max([u["bottom"] for u in tables if u is not t and u["bottom"] < t["top"] and u["x0"] < t["x1"] and u["x1"] > t["x0"]] or [0])
    first = t["top"]
    county = [w for w in words if w["text"] in ("County", "Candidate") and abs(w["x0"] - t["x0"]) < 30 and floor < center_y(w) < first and first - w["top"] < 60]
    if grid:
        lo, hi = edges[0], edges[-1]
        top, moved = first, True
        while moved:
            moved = False
            for a, b, c, d in vert:
                if lo - 2 <= a <= hi + 2 and b < top - 2 and d >= top - 8 and b > floor - 2 and first - b < 75:
                    top, moved = b, True
    elif county:
        lo, hi = t["x0"] - 6, t["x1"] + 12
        top = max(w["top"] for w in county) - 2
    else:
        lo, hi, top = t["x0"] - 6, t["x1"] + 12, first
    head = [w for w in words if lo - 3 <= center_x(w) <= hi + 3 and top - 2 <= center_y(w) < first - 1]
    cell0, cols = [], defaultdict(list)
    if grid and len(edges) == ncol + 2:
        t["edges"] = edges
        for ln in cluster_lines(head):
            for w in ln:
                k = max(i for i in range(len(edges)) if i == 0 or center_x(w) >= edges[i])
                k = min(k, ncol)
                (cell0 if k == 0 else cols[k - 1]).append(w["text"])
    else:
        full = [r for r in t["rows"] if len(r["nums"]) == ncol]
        centers = [sorted(center_x(r["nums"][k]) for r in full)[len(full) // 2] for k in range(ncol)]
        rights = [max(r["nums"][k]["x1"] for r in full) for k in range(ncol)]
        for ln in cluster_lines(head):
            toks = []
            for w in ln:
                if w["text"] in ("County", "Candidate") and w["x0"] < t["x0"] + 30:
                    cell0.append(w["text"])
                else:
                    toks.append(w)
            if toks:
                parts = [[toks[0]]]
                for w in toks[1:]:
                    if w["x0"] - parts[-1][-1]["x1"] > 8:
                        parts.append([])
                    parts[-1].append(w)
                for k, g in enumerate(parts if len(parts) == ncol else assign_groups(toks, centers, rights)):
                    cols[k] += [w["text"] for w in g]
    t["ncol"], t["htop"], t["grid"] = ncol, top, grid
    t["cell0"] = re.sub(r"\b(County|Candidate)\b", "", " ".join(cell0)).strip()
    t["names"] = [" ".join(cols[k]) for k in range(ncol)]
    t["hids"] = {id(w) for w in head}
    t["lo"], t["hi"] = lo, hi


def phrases(words, gap):
    out = []
    for ln in cluster_lines(words):
        cur = [ln[0]]
        for w in ln[1:] + [None]:
            if w is None or w["x0"] - cur[-1]["x1"] > gap:
                out.append({"text": " ".join(x["text"] for x in cur), "x0": cur[0]["x0"], "x1": cur[-1]["x1"], "y": center_y(cur[0]),
                            "top": min(x["top"] for x in cur), "h": max(x["bottom"] - x["top"] for x in cur)})
                cur = []
            cur.append(w)
    return out


BOARD = re.compile(r"(community college|learning community|coordinating council|natural resources district|utilities district|public power (?:and irrigation )?district|"
                   r"irrigation district|reclamation district|educational service unit no\. ?\d+)", re.I)
OTHER = re.compile(r"legislature|regents|board of education", re.I)


def titles(ph):
    """Board headings, joined where one wraps onto a second line."""
    out, skip = [], set()
    for i, p in enumerate(ph):
        if i in skip or BOILER.match(p["text"]):
            continue
        text, bottom = p["text"], p["y"]
        for j, q in enumerate(ph[i + 1:i + 6], i + 1):
            if (0 < q["y"] - bottom < 26 and q["h"] > 11 and p["h"] > 11 and q["x0"] < p["x1"] and q["x1"] > p["x0"] and not DISTRICT.match(q["text"])
                    and not BOARD.search(q["text"][:0] + p["text"] if BOARD.search(p["text"]) and not re.search(r"learning|irrigation$", p["text"], re.I) else "")
                    and re.match(r"(natural )?(resources|power|irrigation|coordinating|community|public|district|college|reclamation|and )", q["text"], re.I)):
                text, bottom = text + " " + q["text"], q["y"]
                skip.add(j)
        if BOARD.search(text) or (OTHER.search(text) and p["h"] > 11):
            text = re.sub(r"\s*[-–—]*\s*\(?cont(inued|\.)?\)?\W*$", "", text.strip("() "), flags=re.I).strip()
            out.append({**p, "text": text, "bottom": bottom})
    return out


def read_page(stem, pno, W, H, words, lines):
    side = transposed(words)
    if side:
        words = [w for w in words if id(w) not in side["hids"]]
    rows = find_rows(words)
    tables = group(rows, words)
    for t in tables:
        header_of(t, words, lines, tables)
    tables += [side] if side else []
    used = {i for r in rows for i in r["ids"]} | {i for t in tables for i in t["hids"]}
    ph = phrases([w for w in words if id(w) not in used], 14)
    heads = titles(phrases([w for w in words if id(w) not in used], 22))
    orphans, stranded = [], None  # a header at the foot of a page whose rows start on the next page
    for w in words:
        if w["text"] == "County" and id(w) not in used:
            y = center_y(w)
            tail = [v for v in sorted(words, key=lambda v: v["x0"]) if abs(center_y(v) - y) < 4 and v["x0"] > w["x1"]]
            orphans.append(" ".join(v["text"] for v in tail))
            if tail and y > H - 110 and not any(t["top"] > y for t in tables) and not re.search(r"district|power|county|no candidate", orphans[-1], re.I):
                above = [p["text"] for p in ph if 0 < y - p["y"] < 40 and DISTRICT.match(p["text"])]
                stranded = {"names": [p["text"] for p in phrases(tail, 14)], "label": above[-1]}
    lost = Counter()
    left = [w for w in words if id(w) not in {i for r in rows for i in r["ids"]}]
    for ln in cluster_lines(left):
        toks = [w["text"] for w in ln]
        for i, x in enumerate(toks):
            prev = toks[i - 1] if i else ""
            if NUM.match(x) and not re.match(r"(sub)?(district|division|council)|no\.|page|\||§|ward|november|may|january|june", prev, re.I) \
                    and not (i + 1 < len(toks) and re.match(r"y(ea)?r|elected|nominated|-|–", toks[i + 1], re.I)) and not re.match(r"(19|20)\d\d$", x) and x != str(pno):
                lost[x] += 1
    return {"stem": stem, "page": pno, "W": W, "tables": tables, "ph": ph, "heads": heads, "lost": lost, "orphans": [x for x in orphans if x], "stranded": stranded}


def clean_board(text):
    text = re.sub(r"\s*\ufffd", "", text)
    text = re.sub(r"^\W*(member of (the )?|member |director )?(board of governors? )?", "", text, flags=re.I).strip()
    m = re.match(r"educational service unit (?:no\.|number) ?(\d+)", text, re.I)
    if m:
        return "Educational Service Unit No. " + m[1]
    m = re.search(r"learning community", text, re.I)
    if m:
        return "Learning Community of Douglas and Sarpy Counties"
    if re.search(r"utilities district", text, re.I):
        return "Metropolitan Utilities District"
    text = " ".join(w if w in ("KBR",) else w.capitalize() for w in re.sub(r"\s+", " ", text).split())
    for a, b in (("Mccook", "McCook"), (" And ", " and "), (" & ", " and "), ("Tri-basin", "Tri-Basin"), ("Papio Missouri", "Papio-Missouri"),
                 ("Papio-missouri", "Papio-Missouri"), ("Mid-plains", "Mid-Plains"), ("Cedar-knox", "Cedar-Knox"), ("Mid Plains", "Mid-Plains")):
        text = text.replace(a, b)
    return SAME.get(text, text)


SAME = {  # one board, printed two ways
    "Butler County Public Power District": "Butler Public Power District",
    "Dawson County Public Power District": "Dawson Public Power District",
    "Central Nebraska Public Power District": "Central Nebraska Public Power and Irrigation District",
    "Seward County Public Power District": "Seward County Rural Public Power District",
    "Cuming Public Power District": "Cuming County Public Power District",
    "Howard Greeley Public Power District": "Howard Greeley Rural Public Power District",
    "KBR Public Power District Rock": "KBR Rural Public Power District",
    "Loup Valleys Public Power District": "Loup Valleys Rural Public Power District",
    "North Loup Public Power District": "North Loup River Public Power and Irrigation District",
    "Northwest Public Power District": "Northwest Rural Public Power District",
    "Polk Public Power District": "Polk County Rural Public Power District",
    "Southern Nebraska Rural Public Power District": "Southern Public Power District",  # the name in 2000 and 2002
    "Stanton Public Power District": "Stanton County Public Power District",
}


def label(text):
    """district, term, vote_for, seats and recount flag from the text above a table."""
    d = {"district": "", "term": "", "vote_for": "", "seats": "", "recount": bool(re.search("recount", text, re.I))}
    text = re.sub(r"SubdivisionT wo", "Subdivision Two", text)
    text = re.sub(r"^(first|second|third|fourth|fifth) district", lambda m: "District " + ORDINALS[m[1].lower()], text, flags=re.I)
    text = re.sub(r"[-–(\s]*recount( conducted)?( on)?[\s:]*([A-Z][a-z]+\.? \d+, \d{4}|\d+[-/]\d+[-/]\d+)?\)?\s*", " ", text, flags=re.I).strip()
    m = re.search(r"\b((?:sub)?dis?t[ri]*ct|subdivision|subcouncil|ward)\s*" + N + r"\b(?![- ]*y(?:ea)?r)", text, re.I)
    if m:
        d["district"] = f"{re.sub('^[Dd]is.*', 'District', m[1]).capitalize()} {number(m[2])}"
    elif re.search(r"\bat[ -]large\b", text, re.I):
        d["district"] = "At Large"
    else:
        m = re.match(r"((?:[A-Z][A-Za-z]+ ?){1,3}?) ?(Subdivision|Subdistrict|District)\b", text)
        if m:
            d["district"] = f"{m[1].strip()} {m[2]}"
    m = re.search(N + r"\s*[- ]?\s*(?:year|yar|yr)\.?[- ]term|" + N + r"YT\b", text, re.I)
    if m:
        d["term"] = "Zero One Two Three Four Five Six".split()[number(m[1] or m[2])] + " Year Term"
    m = re.search(r"vote for (?:up to )?" + N + r"\b", text, re.I)
    if m:
        d["vote_for"] = number(m[1])
    m = re.search(r"\belect (?:up to )?" + N + r"\b", text, re.I) or re.search(r"\b" + N + r" elected", text, re.I)
    if m:
        d["seats"] = number(m[1])
    return d


def read_book(pages):
    """Tables of one book in reading order, each with board, label and candidates."""
    out, board = [], None
    for pg in pages:
        mid = pg["W"] / 2
        news = pg["stem"] in NEWSPAPER
        full = [h["y"] for h in pg["heads"] if h["x0"] < mid - 20 and h["x1"] > mid + 20 and h["x0"] > 60]  # centred headings
        wide = lambda o: o["x0"] < mid - 40 and o["x1"] > mid + 40
        side = lambda o: (sum(y <= o.get("y", o.get("htop")) for y in full), int(not wide(o) and (o["x0"] + o["x1"]) / 2 > mid)) if news else 0
        items = [("head", h["y"], h) for h in pg["heads"]] + [("table", t["htop"], t) for t in pg["tables"]]
        for t in pg["tables"]:
            t["slot"] = side(t)
            t["half"] = 2 if t["x0"] < mid - 40 and t["x1"] > mid + 40 else int(t["x0"] + t["x1"] > pg["W"])
        order = sorted(items, key=lambda z: (side(z[2]), z[1]))
        carried = board
        for kind, y, o in order:
            if kind == "head":
                board = o["text"]
                continue
            if news:
                o["board"] = board
                continue
            above = [h for h in pg["heads"] if h["y"] < o["htop"]]
            pick = carried
            for h in sorted(above, key=lambda h: h["y"]):
                twin = [g for g in pg["heads"] if g is not h and abs(g["y"] - h["y"]) < 20 and (g["x0"] > mid - 10) != (h["x0"] > mid - 10)]
                if twin and o["half"] != 2 and int(h["x0"] > mid - 10) != o["half"]:
                    continue
                pick = h["text"]
            o["board"] = pick
        if not news and pg["heads"]:
            board = sorted(pg["heads"], key=lambda h: (round(h["y"] / 20), h["x0"]))[-1]["text"]
        for t in sorted(pg["tables"], key=lambda t: (t["slot"], t["htop"] if news or t["half"] == 2 else t["htop"], t["x0"])):
            t["page"], t["stem"] = pg["page"], pg["stem"]
            floor = max([u["bottom"] for u in pg["tables"] if u is not t and u["bottom"] <= t["htop"] + 2 and u["x0"] < t["x1"] + 5 and u["x1"] > t["x0"] - 5] or [0])
            hf = max([h["bottom"] for h in pg["heads"] if h["y"] < t["htop"] and h["x0"] < t["x1"] + 5 and h["x1"] > t["x0"] - 5] or [0])
            lo, hi = t["lo"] - 12, max(t["hi"], t["x1"]) + 12
            near = [p for p in pg["ph"] if max(floor - 1, hf + 1) < p["y"] < t["htop"] + 1 and p["x0"] < hi and p["x1"] > lo and not BOILER.match(p["text"])]
            near.sort(key=lambda p: (round(p["y"]), p["x0"]))
            k = max([i for i, p in enumerate(near) if DISTRICT.match(p["text"])] or [-1])
            lab = [p["text"] for i, p in enumerate(near) if k < 0 or i >= k or (re.search("recount", p["text"], re.I) and p["y"] > near[k]["y"] - 16)]
            t["label"] = " ".join([t["cell0"]] + lab).strip()
            out.append(t)
    return out


def build(stem, pages):
    tables = read_book(pages)
    races, stranded = [], {pg["page"] + 1: pg["stranded"] for pg in pages if pg["stranded"]}
    for t in tables:
        if t["page"] in stranded and not any(t["names"]) and not t["label"]:
            t.update(stranded.pop(t["page"]))
        t.update(label(t["label"]))
        blank = not any(t["names"])
        if NOFILE.search(t["label"] + " " + " ".join(t["names"])) and not any(to_int(w["text"]) for r in t["rows"] for w in r["nums"]):
            continue  # an empty table for a seat nobody filed for
        prev = races[-1] if races else None
        if prev and t["ncol"] == prev["ncol"] and not t["recount"]:
            same = t["names"] == prev["names"] and t["district"] in ("", prev["district"]) and \
                not ({r["name"] for r in t["rows"]} & {r["name"] for r in prev["rows"]})
            if same or (blank and not t["district"]):
                prev["rows"] += t["rows"]
                prev["pages"].append(t["page"])
                continue
        if prev and not t["label"] and not blank and t["page"] == prev["page"] and [r["name"] for r in t["rows"]] == [r["name"] for r in prev["rows"]]:
            for q, r in zip(prev["rows"], t["rows"]):  # more candidates of the same race in a second table underneath
                q["nums"] = q["nums"] + r["nums"]
            prev["names"] += t["names"]
            prev["ncol"] += t["ncol"]
            continue
        t["pages"] = [t["page"]]
        races.append(t)
    return races


def transcribed(stem):
    """Races of a scanned book from corrections/local_<stem>.txt, in the shape build() gives. In the file, "@page" gives the
    PDF page, "@board" the heading, "@race" the label, "@cols" the candidates; then rows, "County 12 34; County 5 6"."""
    races, page, board = [], None, None
    for line in (ROOT / "corrections" / f"local_{stem}.txt").read_text().splitlines():
        key, _, rest = line.partition(" ")
        if not line or key == "#":
            continue
        if key == "@page":
            page = int(rest)
        elif key == "@board":
            board = rest
        elif key == "@race":
            races.append({"pages": [page], "board": board, "label": rest, "rows": [], **label(rest)})
        elif key == "@cols":
            races[-1]["names"] = rest.split(" | ")
            races[-1]["ncol"] = len(races[-1]["names"])
        else:
            for row in line.split("; "):
                m = re.fullmatch(r"(\D+?)((?: \d+)+)", row)
                if not m or (m[1] != "TOTAL" and m[1] not in COUNTIES):
                    sys.exit(f"local_{stem}.txt, p. {page}: cannot read {row!r}")
                races[-1]["rows"].append({"name": NAMES.get(m[1].lower(), "Total"), "nums": [{"text": x} for x in m[2].split()]})
    return races


# Printed totals that do not equal the sum of the printed counties. Both are kept as printed.
# (book, board, district, candidate): (sum of the counties, printed total)
BOOK_ERRORS = {
    ("2000_primary", "Western Community College", "District 2", "Write In"): (1, 0),
    ("2000_general", "Western Community College", "District 2", "Dennis W. Miller, Jr."): (6138, 6136),
    ("2000_general", "Wheat Belt Public Power District", "North Subdivision", "Paul D. Robinson"): (542, 562),
    ("2004_general", "Northeast Community College", "District 3", "Betty J. Curry"): (7327, 8327),
    ("2004_general", "Middle Republican Natural Resources District", "At Large", "Mary J. Robinson"): (2864, 2870),
    ("2012_general", "Wheat Belt Public Power District", "South Subdivision", "Brian Zimmerman"): (1129, 1229),
    ("2016_general", "Northeast Community College", "District 4", "Gene L. Willers"): (9804, 9814),
    ("2016_general", "Lower Platte South Natural Resources District", "Subdistrict 1", "Scattering Write In"): (148, 132),
    ("2016_general", "Upper Niobrara White Natural Resources District", "Subdistrict 1", "Rich Zochol"): (9137, 8723),
    ("2016_general", "Twin Loups Reclamation District", "Subdivision 3", "Donald E. Hughes"): (265, 235),
}
MARKED = {"2022_general", "2024_general", "2026_primary", "2026_general"}  # books that put a check mark next to winners
COLUMNS = ["election_date", "election_type", "race_id", "office", "board", "board_as_printed", "district", "district_as_printed", "term",
           "vote_for", "seats", "is_recount", "jurisdiction", "jurisdiction_type", "candidate", "party", "candidate_as_printed", "is_write_in",
           "winner", "votes", "total_derived"]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def candidate(text, write_ins_only=False):
    """candidate, party, as printed, is_write_in, marked as a winner. Same rules as race_results.csv."""
    marked = bool(MARK.search(text))
    printed = re.sub(r"\s+", " ", MARK.sub(" ", text)).strip()
    if re.match(r"write[- ]?ins?\b|scattering", printed, re.I):
        return printed, "", printed, True, marked
    name, party = printed, ""
    declared = re.sub(r"^declared write[- ]in - | declared write-in$", "", name, flags=re.I)
    if declared != name:
        return declared, "Write-In", printed, False, marked
    m = re.search(r"[\s,/\u2013(-]*\b(write[- ]?in|by petition)\)?$", name, re.I)
    if m:
        name, party = name[:m.start()], "By Petition" if "petition" in m[1].lower() else "Write-In"
    elif write_ins_only:
        party = "Write-In"
    name = re.sub(r"\b([A-Z]) \.(?=[A-Z])", r"\1. ", name)
    name = re.sub(r"\b([A-Z])\.(?=[A-Z][a-z])", r"\1. ", name)
    name = re.sub(r"(?<=[a-z]{3})\.$", "", name).strip()
    return name, party, printed, False, marked


def section_rules(pages):
    """vote_for and seats stated once for a whole section: at the top of it (2024, 2026) or under the Learning Community heading."""
    rules, now, learning = {}, ("", ""), ("", "")
    for pg in pages:
        text = "\n".join(p["text"] for p in pg["ph"])
        if re.search(r"vote for.{0,3} number", text, re.I):
            seats = "" if "primary" in pg["stem"] else 2 if re.search(r"top two vote-getters\.", text, re.I) else 1
            now = (1, seats)
        rules[pg["page"]] = now
        if any("Learning Community" in h["text"] for h in pg["heads"]):
            if re.search(r"vote for one\b", text, re.I):
                learning = (1, 2 if re.search(r"two elected|top two vote-getters\.", text, re.I) and "primary" not in pg["stem"] or re.search(r"\(two elected", text, re.I) else "")
            elif re.search(r"^two elected", text, re.I | re.M):
                learning = ("", 2)
    return rules, learning


def read_election(stem, pages, election):
    """Rows of one book, and everything about it that needs an explanation."""
    rows, problems, seen = [], [], Counter()
    rules, learning = section_rules(pages)
    for t in transcribed(stem) if stem in SCANS else build(stem, pages):
        if not t["board"] or OTHER.search(t["board"]):
            continue  # the end of the Legislature or the Regents
        board = clean_board(t["board"])
        if board in ("KBR Rural Public Power District", "Wheat Belt Public Power District"):  # "Rock County District", "Rock District", ...
            t["district"] = re.sub(r"^(\D+?)( County)? (District|Subdistrict)$", r"\1 Subdivision", t["district"])
        where = f"{stem} p. {t['pages'][0]} {board} {t['district']}"
        office = next((o for k, o in OFFICES if k in board.lower()), "")
        if not office or not t["district"]:
            problems.append(f"{where}: no office or no district in {t['label']!r}")
        vote_for, seats = t["vote_for"], t["seats"]
        base = learning if "Learning" in board else rules.get(t["pages"][0], ("", ""))
        if not vote_for:
            vote_for = base[0] if not (seats and "Learning" not in board) else ""
        if not seats:
            seats = base[1] if not (t["vote_for"] and "Learning" not in board) else ""
        rid = "-".join(x for x in (election["election_date"], slug(board), slug(t["district"]), slug(t["term"]), "recount" if t["recount"] else "") if x)
        seen[rid] += 1
        if seen[rid] > 1:
            if rid != "2004-11-02-northeast-nebraska-public-power-district-subdivision-1":  # printed twice, with different candidates
                problems.append(f"{where}: {rid} appears twice")
            rid += f"-{seen[rid]}"
        cands = [candidate(n, "write-in candidates only" in t["label"]) for n in t["names"]]
        if len({c[0] for c in cands}) < len(cands) or any(not c[3] and not re.match(r"[A-Z]\S*( \S+)+$", c[0]) for c in cands):
            problems.append(f"{where}: candidate names {t['names']}")
        if any(len(r["nums"]) != t["ncol"] for r in t["rows"]):
            problems.append(f"{where}: rows of different lengths")
        votes = [(r["name"], [to_int(w["text"]) for w in r["nums"]]) for r in t["rows"]]
        if max(Counter(n for n, _ in votes).values()) > 1:
            problems.append(f"{where}: a county appears twice")
        if stem in SCANS and (len(votes) > 1) != any(n == "Total" for n, _ in votes):
            problems.append(f"{where}: a transcribed table of several counties has no total")
        counties = sorted((n, v) for n, v in votes if n != "Total")
        sums = [sum(v[k] for _, v in counties) for k in range(t["ncol"])]
        total, derived = next((v for n, v in votes if n == "Total"), None), False
        if total is None:
            total, derived = sums, True
        for c, a, b in zip(cands, sums, total):
            if a != b and BOOK_ERRORS.get((stem, board, t["district"], c[0])) != (a, b):
                problems.append(f"{where}: {c[0]}: counties add to {a}, the book prints {b}")
        marks = sum(c[4] for c in cands)
        if stem.endswith("general") and stem in MARKED and marks != min(int(seats or vote_for or 1), len([c for c in cands if not c[3]])):
            problems.append(f"{where}: {marks} winners marked, vote for {vote_for or '?'}, {seats or '?'} seats, {len(cands)} candidates")
        named = [(v, c[4]) for c, v in zip(cands, total) if not c[3]]
        if marks and min(v for v, m in named if m) < max([v for v, m in named if not m] or [0]):
            problems.append(f"{where}: a check mark is not on the top vote-getters: {named}")
        if stem in MARKED and not marks:
            problems.append(f"{where}: no check mark")
        if stem not in MARKED and marks:
            problems.append(f"{where}: a check mark in a book that has none")
        for name, v in [("Total", total)] + counties:
            for c, n in zip(cands, v):
                rows.append({**election, "race_id": rid, "office": office, "board": board, "board_as_printed": re.sub(r"\s*\ufffd", "", t["board"]).strip(),
                             "district": t["district"], "district_as_printed": re.sub(r"\s+", " ", t["label"].replace("\ufffd", "-")).strip(" -\u2013"), "term": t["term"],
                             "vote_for": vote_for, "seats": seats, "is_recount": t["recount"], "jurisdiction": name,
                             "jurisdiction_type": "race_total" if name == "Total" else "county", "candidate": c[0], "party": c[1],
                             "candidate_as_printed": c[2], "is_write_in": c[3], "winner": c[4] if marks else "", "votes": n,
                             "total_derived": derived and name == "Total"})
    for pg in pages:
        for x, n in pg["lost"].items():
            if not re.match(r"\d,$", x) and (stem, pg["page"], x) not in LOOSE and not (stem == "2004_primary" and x == str(pg["page"] - 1)):
                problems.append(f"{stem} p. {pg['page']}: number {x} was not used")
    return rows, problems


LOOSE = {("2014_general", 59, "6"), ("2016_general", 37, "2")}  # digits inside labels


OVER_BALLOTS = {
    ("2012-11-06-nebraska-public-power-district-subdivision-11", "Wayne"),  # the book's own numbers do not fit; see the ERRATA
    ("2012-05-15-omaha-public-power-district-metropolitan-subdivision", "Douglas"),  # a vote-for-two race; the book does not say so
    ("2000-05-09-northeast-community-college-district-3", "Dixon"),  # Dixon's votes are doubled throughout this book
    ("2000-05-09-northeast-community-college-at-large", "Dixon"),
}
# Boyd's votes in all seven races of this board appear to be doubled; see the ERRATA
OVER_BALLOTS |= {(f"2002-11-05-lower-niobrara-natural-resources-district-{d}", "Boyd")
                 for d in ("subdistrict-1", "subdistrict-2", "subdistrict-3", "subdistrict-6", "subdistrict-7", "subdistrict-8", "at-large")}


def check_ballots(rows):
    """No county can give a race more votes than ballots cast times the number of votes allowed."""
    with open(ROOT / "data" / "voting_by_method.csv", newline="") as f:
        cast = {(r["election_date"], r["jurisdiction"]): int(r["count"]) for r in csv.DictReader(f) if r["method"] == "Total" and r["count"]}
    got, allowed = Counter(), {}
    for r in rows:
        k = (r["election_date"], r["jurisdiction"], r["race_id"])
        got[k] += r["votes"]
        allowed[k] = int(r["vote_for"] or r["seats"] or 1)
    return [f"{k[2]}: {k[1]} has {n:,} votes on {cast.get(k[:2], 0):,} ballots, vote for {allowed[k]}" for k, n in got.items()
            if k[1] != "Total" and (k[2], k[1]) not in OVER_BALLOTS and n > cast.get(k[:2], 0) * allowed[k]]


def read_pages(job):
    return [read_page(*p) for p in load(job)]


def main():
    with open(ROOT / "data" / "elections.csv", newline="") as f:
        elections = {f"{r['election_date'][:4]}_{r['election_type']}": {k: r[k] for k in ("election_date", "election_type")} for r in csv.DictReader(f)}
    jobs = [(s, list(range(a, min(a + 7, b + 1)))) for s, (first, b) in BOOKS.items() for a in range(first, b + 1, 7)]
    by = defaultdict(list)
    with Pool(6) as pool:
        for pages in pool.imap(read_pages, jobs):
            by[pages[0]["stem"]] += pages
    rows, problems = [], []
    for stem in sorted([*BOOKS, *SCANS]):
        got, bad = read_election(stem, by[stem], elections[stem])
        rows += got
        problems += bad
        print(f"{stem}: {len({r['race_id'] for r in got})} races, {len(got):,} rows, {len(bad)} problems")
    problems += check_ballots(rows)
    if "--list" in sys.argv:
        for r in rows:
            if r["jurisdiction"] == "Total":
                print(r["race_id"], "|", r["district_as_printed"], "|", r["vote_for"], r["seats"], "|", r["candidate"], r["party"], r["winner"], r["votes"])
    if problems:
        print(f"{len(problems)} unexplained problems, nothing written")
        sys.exit("\n".join(problems))
    order = {"race_total": 0, "county": 1}
    rows.sort(key=lambda r: (r["election_date"], r["race_id"], order[r["jurisdiction_type"]], r["jurisdiction"]))
    with open(ROOT / "data" / "local_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows):,} rows, {len({r['race_id'] for r in rows}):,} races -> data/local_results.csv")


if __name__ == "__main__":
    main()
