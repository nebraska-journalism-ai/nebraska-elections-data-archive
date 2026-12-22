#!/usr/bin/env python3
"""Compare data/race_results.csv with OpenElections' separately collected Nebraska results.

    python3 check_openelections.py                 # every election both sides have
    python3 check_openelections.py 2008-11-04      # just these
    python3 check_openelections.py --csv FILE      # check another copy of race_results.csv

The build's own checks add up columns, so they cannot see a candidate column that was never read, two names swapped,
or a misspelled county. OpenElections built its files from precinct and county data files, not from the canvass books,
so agreement here is independent evidence.

County votes are matched on election, county, office, district and surname (the two sources write first names,
tickets and suffixes differently). Exit code 0 = nothing unexplained, 1 = something to look at, 2 = could not run.

Files are downloaded once, at the pinned versions below, into .openelections/ (not committed: OpenElections states no
license for them). Standard library only. The method follows the oe-reconcile-totals skill in
github.com/openelections/claude-skills.
"""
import argparse
import csv
import re
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".openelections"
DATA = "openelections/openelections-data-ne/93780198e06ed291f58fa6eab7b2d458ca3487cc/"
SOURCES = "openelections/openelections-sources-ne/f8a1459f661ea2534adaa304251bff7290aba7ac/"

# election -> (file, fewest county votes that must agree). The floor is the number that agreed when the election was
# added, so a change that quietly stops races from matching fails instead of passing with less compared.
# The 2016 general precinct file is not used: it holds many votes twice. The county file for that year is.
FILES = {
    "2006-11-07": (SOURCES + "2006/2006 Nebraska General Election AbstractVoteCount.csv", 2072),
    "2008-11-04": (DATA + "2008/20081104__ne__general__precinct.csv", 1286),
    "2010-11-02": (DATA + "2010/20101102__ne__general__precinct.csv", 1182),
    "2012-11-06": (DATA + "2012/20121106__ne__general__precinct.csv", 869),
    "2014-11-04": (DATA + "2014/20141104__ne__general__precinct.csv", 1792),
    "2016-05-10": (DATA + "2016/20160510__ne__primary.csv", 1387),
    "2016-11-08": (DATA + "2016/20161108__ne__general.csv", 599),
    "2018-11-06": (DATA + "2018/20181106__ne__general__precinct.csv", 1141),
    "2020-11-03": (DATA + "2020/20201103__ne__general__precinct.csv", 608),
}

# Differences already looked up in the canvass book, where race_results.csv has what the book prints.
# (election, county, office, surname): (OpenElections, canvass book)
KNOWN = {
    ("2008-11-04", "Douglas", "U.S. House", "esch"): (11276, 111276),
    ("2008-11-04", "Lancaster", "Legislature", "jeffers"): (6376, 6377),
    ("2010-11-02", "Deuel", "Attorney General", "bruning"): (690, 687),
    ("2010-11-02", "Furnas", "Attorney General", "bruning"): (1652, 1664),
    ("2010-11-02", "Furnas", "Auditor of Public Accounts", "foley"): (1449, 1461),
    ("2010-11-02", "Furnas", "Legislature", "baker"): (576, 580),
    ("2010-11-02", "Furnas", "Legislature", "christensen"): (1235, 1243),
    ("2010-11-02", "Furnas", "Governor", "heineman"): (1535, 1546),
    ("2010-11-02", "Furnas", "Governor", "meister"): (299, 300),
    ("2010-11-02", "Furnas", "Secretary of State", "gale"): (1472, 1482),
    ("2010-11-02", "Furnas", "Secretary of State", "stewart"): (284, 285),
    ("2010-11-02", "Furnas", "State Treasurer", "stenberg"): (1518, 1529),
    ("2010-11-02", "Furnas", "State Treasurer", "stoj"): (265, 266),
    ("2010-11-02", "Furnas", "U.S. House", "davis"): (262, 263),
    ("2010-11-02", "Furnas", "U.S. House", "smith"): (1428, 1439),
    ("2016-11-08", "Dixon", "President", "stein"): (18, 17),
    # OpenElections has "NON" (the party code) where the candidate's name belongs
    ("2014-11-04", "Scotts Bluff", "Legislature", "non"): (6484, None),
}

OFFICES = {
    "president": "President", "president/vice president": "President",
    "u.s. senate": "U.S. Senate", "senator": "U.S. Senate", "senate": "U.S. Senate", "u.s. senator": "U.S. Senate",
    "u.s. house": "U.S. House", "representative": "U.S. House", "house": "U.S. House",
    "congress, district": "U.S. House", "united states representative": "U.S. House",
    "legislature": "Legislature", "state legislature": "Legislature", "state house": "Legislature",
    "legislative district": "Legislature",
    "governor": "Governor", "secretary of state": "Secretary of State", "state treasurer": "State Treasurer",
    "auditor": "Auditor of Public Accounts", "auditor of public accounts": "Auditor of Public Accounts",
    "attorney general": "Attorney General", "public service commissioner": "Public Service Commissioner",
    "state board of education": "State Board of Education", "board of regents": "University Regents",
}
BY_DISTRICT = {"U.S. House", "Legislature", "Public Service Commissioner", "State Board of Education",
               "University Regents"}
SUFFIXES = {"jr", "sr", "ii", "iii", "iv"}


def surname(name):
    """Last name of the candidate, or of the first person on a ticket; empty for write-in and over/undervote lines."""
    n = name.lower().replace("\u2019", "'")
    if re.search(r"write|scatter|\bover\b|\bunder", n):
        return ""
    # "A and B", "A & B", "A/B", "A, Governor"; the comma in "A, Jr." is not a separator
    n = re.split(r"\s+(?:and|&)\s+|/|,(?!\s*(?:jr|sr)\b)", re.sub(r"\([^)]*\)", "", n))[0]
    parts = [p for p in re.sub(r"[^a-z ]", "", n.replace("-", " ")).split() if p not in SUFFIXES]
    return parts[-1] if parts else ""


def district(office, text):
    m = re.search(r"\d+", text or "")
    return str(int(m.group())) if office in BY_DISTRICT and m else ""


def fetch(path):
    dest = CACHE / path
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        print("downloading", path.split("/")[-1], file=sys.stderr)
        with urllib.request.urlopen("https://raw.githubusercontent.com/" + urllib.parse.quote(path), timeout=120) as r:
            body = r.read()
        part = dest.with_suffix(".part")
        part.write_bytes(body)
        part.rename(dest)
    return dest


def load_theirs(path):
    votes = defaultdict(int)
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        for r in csv.DictReader(f):
            office = OFFICES.get((r.get("office") or r.get("Description") or "").strip().lower())
            who = surname(r.get("candidate") or r.get("Name") or "")
            if not office or not who:
                continue
            try:
                n = int(float((r.get("votes") or r.get("Votes") or "").replace(",", "")))
            except ValueError:
                continue
            county = (r.get("county") or r.get("County")).strip()
            votes[(county.lower(), office, district(office, r.get("district") or r.get("District.")), who)] += n
    return votes


def load_ours(path):
    """{election: {(county, office, district, surname): votes}}; also returns surnames shared within one race."""
    votes, people = defaultdict(lambda: defaultdict(int)), defaultdict(set)
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["jurisdiction_type"] != "county" or r["is_recount"] == "True":
                continue
            if r["office"] == "President" and r["district"]:
                continue  # the by-congressional-district tables repeat the statewide ones
            who = surname(r["candidate"])
            if not who:
                continue
            key = (r["jurisdiction"].lower(), r["office"], district(r["office"], r["district"]), who)
            votes[r["election_date"]][key] += int(r["votes"])
            people[(r["election_date"], r["primary_ballot"]) + key].add(r["candidate"])
    return votes, {k[0]: sorted(v) for k, v in people.items() if len(v) > 1}


def compare(date, theirs, ours):
    """(number of ours confirmed, [unexplained differences], number of known differences)."""
    # OpenElections sometimes files a county under the wrong district (Dixon and Sarpy, House 2012 and 2014; most of the
    # Legislature in 2010), so votes that differ by district are compared again with the districts added together.
    def no_district(v):
        out = defaultdict(int)
        for (county, office, _, who), n in v.items():
            out[(county, office, who)] += n
        return out
    theirs_all, ours_all = no_district(theirs), no_district(ours)
    agree, known, problems, reported = 0, 0, [], set()
    for (when, name, office, who), (_, book) in KNOWN.items():  # these stay as the book prints them
        have = ours_all.get((name.lower(), office, who))
        if when == date and book is not None and have != book:
            problems.append(f"{name}, {office}, {who.title()}: the canvass book prints {book:,}, race_results.csv has "
                            + (f"{have:,}" if have is not None else "no such candidate"))
            reported.add((name.lower(), office, who))
    for key in sorted(set(theirs) | set(ours)):
        county, office, dist, who = key
        short = (county, office, who)
        if key in ours and key in theirs and ours[key] == theirs[key]:
            agree += 1
            continue
        if short not in theirs_all:
            continue  # an office or race OpenElections does not carry
        if ours_all.get(short, 0) == theirs_all[short]:
            agree += key in ours
            continue
        if short in reported:
            continue
        reported.add(short)
        have = ours_all.get(short)
        name = county.title().replace("Mcpherson", "McPherson")
        if KNOWN.get((date, name, office, who)) == (theirs_all[short], have):
            known += 1
            continue
        where = f"{name}, {office}{' District ' + dist if dist else ''}, {who.title()}"
        problems.append(f"{where}: OpenElections has {theirs_all[short]:,}, race_results.csv "
                        + (f"has {have:,}" if have is not None else "has no such candidate"))
    return agree, problems, known


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("elections", nargs="*", help="election dates (default: all)")
    ap.add_argument("--csv", type=Path, default=ROOT / "data" / "race_results.csv")
    args = ap.parse_args()
    unknown = set(args.elections) - set(FILES)
    if unknown:
        print("no OpenElections file for", ", ".join(sorted(unknown)), file=sys.stderr)
        return 2
    ours, clashes = load_ours(args.csv)
    total_agree = total_known = 0
    failed = False
    for date in args.elections or FILES:
        path, floor = FILES[date]
        try:
            theirs = load_theirs(fetch(path))
        except OSError as err:
            print(f"{date}: could not get the OpenElections file: {err}", file=sys.stderr)
            return 2
        agree, problems, known = compare(date, theirs, ours.get(date, {}))
        if date in clashes:
            problems.append(f"two candidates in one race share a surname, so they cannot be told apart: {clashes[date]}")
        if agree < floor:
            problems.append(f"only {agree:,} county votes agree; it was {floor:,} when this election was added")
        total_agree += agree
        total_known += known
        failed |= bool(problems)
        print(f"{date}: {agree:,} county votes agree, {known} known differences, {len(problems)} to look at")
        for p in problems[:20]:
            print("   ", p)
        if len(problems) > 20:
            print(f"    ... and {len(problems) - 20} more")
    print(f"\n{total_agree:,} county votes agree. {total_known} known differences, where the canvass book has our number.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
