#!/usr/bin/env python3
"""Extract judicial retention votes ("Shall Judge ... be retained in office?") into a long/tidy CSV.

    python3 extract_judicial_retention.py            # check, then write data/judicial_retention.csv
    python3 extract_judicial_retention.py --list     # also print every judge, court, district and total

One row per judge x jurisdiction x choice. Text-layer books are read by word position; the scanned books (2000, 2002,
2006) come from corrections/retention_<book>.csv, transcribed from the page images. Nothing is written unless every
check passes. See data/judicial_retention.ERRATA.md.
"""
import csv
import re
import sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import pdfplumber

from race_blocks import center_y, cluster_lines

ROOT = Path(__file__).resolve().parent
FIELDS = ["election_date", "election_type", "retention_id", "court", "court_as_printed", "district", "judge",
          "judge_as_printed", "jurisdiction", "jurisdiction_type", "choice", "votes", "total_derived", "not_on_ballot"]
# PDF pages of the retention section in each text-layer general election book. "snake": the page is read down the left
# column, then down the right one. "band": a centred district heading covers the tables below it.
BOOKS = {
    "2004": (13, 26, "band"), "2008": (19, 26, "snake"), "2010": (25, 37, "snake"), "2012": (18, 22, "snake"),
    "2014": (25, 33, "snake"), "2016": (20, 31, "snake"), "2018": (25, 30, "band"), "2020": (26, 35, "band"),
    "2022": (26, 38, "band"), "2024": (26, 31, "band"), "2026": (31, 39, "band"),
}
SCANS = ["2000", "2002", "2006"]
# The book prints this table under the wrong district heading; its counties are the other district's. See the ERRATA.
DISTRICT_FIXES = {("2004", "Kurt T. Rager"): ("District 5", "District 6")}
# Counties that left a judge off the ballot, from the books' "Reported Problems" pages. The books print 0 and 0.
NOT_ON_BALLOT = {("2004", "Daniel J. Beckwith", "Cedar"), ("2004", "Daniel J. Beckwith", "Thurston"),
                 ("2004", "August F. Schuman", "Wheeler"), ("2006", "Kent E. Florom", "Dawson"),
                 ("2006", "Kent E. Florom", "Furnas")}
# Errors in the books, kept as printed; see the ERRATA. Judge -> counties' sum minus the printed total (Yes, No).
KNOWN_SUMS = {("2012", "Kenneth C. Stephan"): (40, 0), ("2012", "James Michael Fitzgerald"): (1000, 0)}
KNOWN_OVER_BALLOTS = {("2012", "James Michael Fitzgerald", "McPherson")}
COURTS = [
    (r"supreme court", "Supreme Court"), (r"court of appeals", "Court of Appeals"),
    (r"workers.? compensation", "Workers' Compensation Court"), (r"district court", "District Court"),
    (r"juvenile", "Separate Juvenile Court"), (r"county court", "County Court"),
]
WORDS = ("One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve").split()
NUM = re.compile(r"^\d[\d,]*$")
YES, NO = re.compile(r"^yes\W*$", re.I), re.compile(r"^no\W*$", re.I)
DISTRICT = re.compile(r"^(?:Judicial )?District\s+(\d+|" + "|".join(WORDS) + r")\b(?:\s*\(?cont\S*\)?)?\s*[-–—]*\s*", re.I)
COUNTY_DISTRICT = re.compile(r"^(Douglas|Lancaster|Sarpy)(?: County\s*[-–—]*\s*|$)")
NOISE = re.compile(r"^(page\b.*|general election.*|judicial retention.*|\W*retention in office.*|\d+|county|[\W]+|"
                   r"\(?continued\)?|judge \w+ cont.d|willow|\*please see reported problems\W*)$", re.I)


def court_of(text):
    return next((name for pat, name in COURTS if re.search(pat, text, re.I)), None)


def district_of(token):
    return f"District {WORDS.index(token.title()) + 1 if token.title() in WORDS else int(token)}"


def segments(line, gap):
    out = [[line[0]]]
    for w in line[1:]:
        if w["x0"] - out[-1][-1]["x1"] > gap:
            out.append([])
        out[-1].append(w)
    return out


def text_of(ws):
    return re.sub(r"\s+", " ", " ".join(w["text"] for w in ws)).strip()


def read_page(page, counties):
    """Data rows, Yes/No headings and label segments of one page, each with its position. Raises on leftovers."""
    rows, heads, labels = [], [], []
    words = [w for w in page.extract_words(x_tolerance=3) if w["text"].strip()]
    names = set(counties) | {"Total", "Red"}
    loose = []
    lines = cluster_lines(words)
    if any("Term Length:" in text_of(ln) for ln in lines):  # the explanation printed above the first table since 2024
        start = next(i for i, ln in enumerate(lines) if re.match(r"Judge of the", text_of(ln)))
        lines = lines[start:]
    for ln in lines:
        if re.match(r"General Election|Page\b", text_of(ln)):
            continue
        i, rest = 0, []
        while i < len(ln):
            hit = None
            for n in (2, 1):
                nm = " ".join(w["text"] for w in ln[i:i + n]).strip()
                nm = "Total" if nm.upper() == "TOTAL" else nm.rstrip("*")
                after = ln[i + n:i + n + 2]
                if nm in names and after and NUM.match(after[0]["text"]) and (len(after) == 1 or after[1]["text"] != "yr"):
                    nums = [w for w in after if NUM.match(w["text"])]
                    if n == 1 and nm == "Red":  # "Red / Willow" wrapped onto two lines
                        nm = "Red Willow"
                    hit = (nm, ln[i], nums)
                    i += n + len(nums)
                    break
            if hit:
                rows.append({"name": hit[0], "x": hit[1]["x0"], "x1": hit[2][-1]["x1"], "y": center_y(hit[1]), "nums": hit[2]})
            else:
                rest.append(ln[i])
                i += 1
        keep = []
        i = 0
        while i < len(rest):
            if YES.match(rest[i]["text"]):
                j = next((k for k in range(i + 1, min(i + 4, len(rest))) if NO.match(rest[k]["text"])), None)
                if j is None:
                    raise RuntimeError(f"page {page.page_number}: Yes without No")
                heads.append({"yes": (rest[i]["x0"] + rest[i]["x1"]) / 2, "no": (rest[j]["x0"] + rest[j]["x1"]) / 2,
                              "y": center_y(rest[i])})
                i = j + 1
                continue
            keep.append(rest[i])
            i += 1
        for w in keep:
            if NUM.match(w["text"]) and "," in w["text"] or (NUM.match(w["text"]) and len(w["text"]) > 2):
                if not (1990 < int(w["text"].replace(",", "")) < 2030):
                    loose.append(w)
        if keep:
            for sg in segments(keep, 14):
                t = text_of(sg)
                labels.append({"t": t, "x0": sg[0]["x0"], "x1": sg[-1]["x1"], "y": center_y(sg[0])})
    for r in rows:  # a number set slightly off its row's line
        if len(r["nums"]) == 1:
            c = [w for w in loose if abs(center_y(w) - r["y"]) < 9 and 0 < abs(w["x0"] - r["nums"][0]["x0"]) < 110]
            if len(c) != 1:
                raise RuntimeError(f"page {page.page_number}: {r['name']} has one number, {len(c)} candidates")
            loose.remove(c[0])
            labels = [l for l in labels if l["t"] != c[0]["text"]]
            r["nums"] = sorted(r["nums"] + c, key=lambda w: w["x0"])
        r["votes"] = tuple(int(w["text"].replace(",", "")) for w in r["nums"])
    if loose:
        raise RuntimeError(f"page {page.page_number}: numbers not on any row {[w['text'] for w in loose]}")
    return rows, heads, labels, page.width


def read_marks(labels, width):
    """Split a page's label text into court headings, district headings and judges' names."""
    courts, districts, judges = [], [], []
    for l in labels:
        t = l["t"]
        l["cx"] = (l["x0"] + l["x1"]) / 2
        c = court_of(t)
        if c:
            t = re.sub(r"Retention in Office.*|\s*[-–—(]*\s*continued\)?|^\(", "", t, flags=re.I).strip()
            courts.append(dict(l, court=c, t=t, right=l["x0"] > width / 2))
            continue
        m, m2 = DISTRICT.match(t), COUNTY_DISTRICT.match(t)
        if m or m2:
            districts.append(dict(l, t=district_of(m.group(1)) if m else m2.group(1) + " County"))
            t = t[(m or m2).end():].strip()
        if t and not NOISE.match(t):
            judges.append(dict(l, t=t))
    return courts, districts, judges


def read_book(year):
    """Every judge's table in one text-layer book: court, district, name and rows, in reading order."""
    first, last, mode = BOOKS[year]
    counties = sorted({j for _, j in ballots_cast()} - {"Statewide"})
    tables, court, court_text, district = [], None, "", ""
    with pdfplumber.open(ROOT / "pdfs" / f"{year}_general.pdf") as pdf:
        for p in range(first, last + 1):
            rows, heads, labels, width = read_page(pdf.pages[p - 1], counties)
            courts, districts, judges = read_marks(labels, width)
            mid = width / 2
            # A court heading that starts on the left cuts the page into bands: nothing above it continues below it.
            cuts = sorted(c["y"] for c in courts if not c["right"])
            band = lambda y: sum(c < y for c in cuts)
            # Blocks: a Yes/No heading with the rows under it, or rows at the top of a column with no heading.
            blocks = [{"head": h, "y": h["y"], "rows": []} for h in heads]
            for r in sorted(rows, key=lambda r: r["y"]):
                num = (r["nums"][0]["x0"] + r["nums"][0]["x1"]) / 2
                above = [b for b in blocks if b["head"] and b["y"] < r["y"] and band(b["y"]) == band(r["y"])
                         and r["x"] - 5 < b["head"]["yes"] < r["x1"] + 5]
                b = max(above, key=lambda b: b["y"]) if above else next(
                    (b for b in blocks if not b["head"] and abs(b["num"] - num) < 40 and band(b["y"]) == band(r["y"])), None)
                if b is None:
                    b = {"head": None, "y": r["y"], "num": num, "rows": []}
                    blocks.append(b)
                b["rows"].append(r)
            for b in blocks:
                if not b["rows"]:
                    raise RuntimeError(f"{year} p{p}: heading with no rows")
                b["x0"], b["x1"] = min(r["x"] for r in b["rows"]), max(r["x1"] for r in b["rows"])
                b["cx"] = (b["x0"] + b["x1"]) / 2
                b["top"], b["bottom"] = min(r["y"] for r in b["rows"]), max(r["y"] for r in b["rows"])
                b["band"], b["right"], b["names"] = band(b["top"]), b["x0"] > mid - 60, []
            for l in judges:
                below = [b for b in blocks if b["top"] > l["y"] - 2 and b["band"] == band(l["y"]) and b["head"]]
                over = [b for b in below if b["x0"] - 25 < l["cx"] < b["x1"] + 25] or [
                    b for b in below if l["x1"] > b["x0"] and l["x0"] < b["x1"] + 60]
                if not over:
                    raise RuntimeError(f"{year} p{p}: text not used: {l['t']!r}")
                min(over, key=lambda b: (round(b["top"] / 4), b["x0"]))["names"].append(l)
            for b in blocks:  # one table can fill two or three columns: a column with no name follows the one to its left
                near = [o for o in blocks if o["names"] and o["x0"] < b["x0"] and o["band"] == b["band"] and abs(o["y"] - b["y"]) < 60]
                b["key"] = min(o["y"] for o in near) if near and not b["names"] else b["y"]
            if mode == "snake":
                blocks.sort(key=lambda b: (b["band"], b["right"], b["y"]))
            else:
                blocks.sort(key=lambda b: (b["band"], round(b["key"] / 6), b["x0"]))
            for b in blocks:
                up = [c for c in courts if c["y"] < b["top"] and (not c["right"] or b["right"])]
                if up:
                    c = max(up, key=lambda c: (c["right"], c["y"]))
                    if c["court"] != court:
                        district = ""
                    court, court_text = c["court"], c["t"]
                ds = [d for d in districts if d["y"] < b["top"] and band(d["y"]) == b["band"]]
                if mode == "snake":  # headings of its own column; if it has none, the last one in the left column
                    ds = [d for d in ds if (d["cx"] > mid) == b["right"]] or (
                        [d for d in districts if band(d["y"]) == b["band"] and d["cx"] < mid] if b["right"] else [])
                if ds:
                    y = max(d["y"] for d in ds)
                    district = min((d for d in ds if y - d["y"] < 4), key=lambda d: abs(d["cx"] - b["cx"]))["t"]
                if b["names"]:
                    name = " ".join(l["t"] for l in sorted(b["names"], key=lambda l: l["y"]))
                    tables.append({"year": year, "page": p, "court": court, "court_as_printed": court_text,
                                   "district": district, "printed": name, "rows": []})
                tables[-1]["rows"] += [(r["name"],) + r["votes"] for r in b["rows"]]
    return tables


def read_scan(year):
    """The same, from the transcription of a scanned book."""
    tables = {}
    with open(ROOT / "corrections" / f"retention_{year}.csv", newline="") as f:
        for r in csv.DictReader(f):
            d = r["district_as_printed"]
            m = DISTRICT.match(d)
            t = tables.setdefault((r["court_as_printed"], d, r["judge_as_printed"]), {
                "year": year, "page": int(r["pdf_page"]), "court": court_of(r["court_as_printed"]),
                "court_as_printed": r["court_as_printed"], "district": district_of(m.group(1)) if m else d,
                "printed": r["judge_as_printed"], "rows": []})
            t["rows"].append((r["jurisdiction"], int(r["yes"]), int(r["no"])))
    return list(tables.values())


def ballots_cast():
    with open(ROOT / "data" / "voting_by_method.csv", newline="") as f:
        return {(r["election_date"], r["jurisdiction"]): int(r["count"]) for r in csv.DictReader(f)
                if r["method"] == "Total" and r["election_type"] == "general"}


def clean_name(printed):
    printed = re.sub(r"[\u00ad\ufffd\s]+", " ", printed).strip()
    name = re.sub(r"\s*6 yr term$|^(Chief Justice|Justice|Judge)\s+", "", printed).replace("’", "'")
    return printed, re.sub(r"\s+", " ", name).strip()


def finish(t, dates, ballots):
    """Names, totals and the checks on one table. Returns the problems found."""
    year, bad = t["year"], []
    t["printed"], t["judge"] = clean_name(t["printed"])
    t["date"] = dates[year]
    who = f"{year} p{t['page']} {t['court']} {t['district']} {t['judge']}"
    fix = DISTRICT_FIXES.get((year, t["judge"]))
    if fix:
        if t["district"] != fix[0]:
            bad.append(f"{who}: district fix no longer applies")
        t["district"] = fix[1]
    if not re.match(r"^[A-Z][A-Za-z.]*( [A-Z][A-Za-z.'-]*,?)+( III| IV)?$", t["judge"]):
        bad.append(f"{who}: odd name")
    totals = {r[1:] for r in t["rows"] if r[0] == "Total"}
    t["counties"] = {r[0]: r[1:] for r in t["rows"] if r[0] != "Total"}
    n = sum(r[0] != "Total" for r in t["rows"])
    if n != len(t["counties"]):
        bad.append(f"{who}: a county appears twice")
    s = tuple(sum(v[k] for v in t["counties"].values()) for k in (0, 1))
    t["derived"] = not totals
    off = KNOWN_SUMS.get((year, t["judge"]), (0, 0))
    if len(totals) > 1 or (totals and totals != {(s[0] - off[0], s[1] - off[1])}) or (not totals and n != 1):
        bad.append(f"{who}: counties sum to {s}, printed total {totals or 'missing'}")
    t["total"] = s if t["derived"] else next(iter(totals), s)
    for c, v in t["counties"].items():
        if (sum(v) > ballots[t["date"], c]) != ((year, t["judge"], c) in KNOWN_OVER_BALLOTS):
            bad.append(f"{who}: {c} has {sum(v)} votes, {ballots[t['date'], c]} ballots cast")
        if (v == (0, 0)) != ((year, t["judge"], c) in NOT_ON_BALLOT):
            bad.append(f"{who}: {c} is {v}, not as in the list of counties that left the judge off the ballot")
    return bad


def check_districts(tables):
    """The trial courts' districts are whole counties, so a judge under the wrong heading shows up here."""
    bad = []
    seen = defaultdict(lambda: defaultdict(list))
    for t in tables:
        if t["court"] in ("District Court", "County Court", "Separate Juvenile Court"):
            seen[t["year"], t["court"], t["district"]][frozenset(t["counties"])].append(t["judge"])
        elif t["court"] == "Workers' Compensation Court" and (t["district"] or len(t["counties"]) != 93):
            bad.append(f"{t['year']} {t['judge']}: statewide court with district {t['district']!r}, {len(t['counties'])} counties")
    for k, v in seen.items():
        if len(v) > 1 or not k[2]:
            bad.append(f"{k}: judges with different counties {[(sorted(c)[:3], len(c), j) for c, j in v.items()]}")
    where = defaultdict(set)
    for (y, court, d), v in seen.items():
        for cs in v:
            for c in cs:
                where[y, court, c].add(d)
    bad += [f"{k}: in two districts {sorted(v)}" for k, v in where.items() if len(v) > 1]
    return bad


def main():
    ballots = ballots_cast()
    dates = {d[:4]: d for d, _ in ballots}
    with Pool(min(8, len(BOOKS))) as pool:
        got = dict(zip(BOOKS, pool.map(read_book, BOOKS, chunksize=1)))
    got.update({y: read_scan(y) for y in SCANS if (ROOT / "corrections" / f"retention_{y}.csv").exists()})
    tables = [t for y in sorted(got) for t in got[y]]
    problems = [b for t in tables for b in finish(t, dates, ballots)] + check_districts(tables)
    out, ids = [], set()
    for t in tables:
        rid = "-".join([t["date"]] + [re.sub(r"[^a-z0-9]+", "-", x.lower().replace("'", "")).strip("-")
                                      for x in (t["court"], t["district"], t["judge"]) if x])
        if rid in ids:
            problems.append(f"{rid}: appears twice")
        ids.add(rid)
        base = [t["date"], "general", rid, t["court"], t["court_as_printed"], t["district"], t["judge"], t["printed"]]
        for j, v in [("Total", t["total"])] + sorted(t["counties"].items()):
            off = (t["year"], t["judge"], j) in NOT_ON_BALLOT
            for k, choice in enumerate(("Yes", "No")):
                out.append(base + [j, "race_total" if j == "Total" else "county", choice, v[k],
                                   j == "Total" and t["derived"], off])
        if "--list" in sys.argv:
            print(t["year"], t["page"], t["court"], t["district"] or "statewide", t["judge"], len(t["counties"]), *t["total"], sep=" | ")
    if problems:
        sys.exit("not written:\n  " + "\n  ".join(problems))
    with open(ROOT / "data" / "judicial_retention.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(out)
    print(f"wrote data/judicial_retention.csv {len(out)} rows, {len(tables)} retention votes in {len(got)} elections")


if __name__ == "__main__":
    main()
