"""Build data/candidates.csv: one row per candidate name in race_results.csv, with a person_id that groups
spellings of the same person across elections ("Dave Copple" and "David Copple").

    python3 build_candidates.py

Do not edit the CSV by hand: this script rewrites it. Record decisions in DISTINCT, SPLIT_NAME and CONFIRMED.
A name in SPLIT_NAME gets one row for each person who used it. Grouping rules, most certain first:
  1. Same name after dropping punctuation, middle initials and suffixes (Jr., Sr., II, III).
  2. Same last name, first names that are the same or a common nickname pair (Dave/David, Bob/Robert),
     and at least one office in common.
  3. Presidential and governor tickets ("A & B", "A and B") are grouped by the first person on the ticket.
Groups made by rule 2, groups where only some spellings carry a suffix, and groups whose spellings share no
office get needs_review = yes until they are listed in CONFIRMED. Write-in rows are not people and are left out.
"""
import csv
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NICK = [("dave", "david"), ("bob", "robert"), ("rob", "robert"), ("bill", "william"), ("will", "william"),
        ("jim", "james"), ("jimmy", "james"), ("mike", "michael"), ("tom", "thomas"), ("tim", "timothy"),
        ("ray", "raymond"), ("dan", "daniel"), ("danny", "daniel"), ("chuck", "charles"), ("charlie", "charles"),
        ("joe", "joseph"), ("ed", "edward"), ("rick", "richard"), ("dick", "richard"), ("rich", "richard"),
        ("steve", "steven"), ("steve", "stephen"), ("ron", "ronald"), ("don", "donald"), ("doug", "douglas"),
        ("greg", "gregory"), ("jerry", "gerald"), ("jeff", "jeffrey"), ("ken", "kenneth"), ("kathy", "kathleen"),
        ("pat", "patrick"), ("pat", "patricia"), ("sue", "susan"), ("deb", "deborah"), ("debbie", "deborah"),
        ("jon", "jonathan"), ("matt", "matthew"), ("andy", "andrew"), ("tony", "anthony"), ("larry", "lawrence"),
        ("al", "albert"), ("al", "alan"), ("ben", "benjamin"), ("sam", "samuel"), ("fred", "frederick"),
        ("ted", "theodore"), ("terry", "terrence"), ("vince", "vincent"), ("liz", "elizabeth"), ("beth", "elizabeth"),
        ("chris", "christopher"), ("nick", "nicholas"), ("jack", "john"), ("jake", "jacob"), ("pete", "peter"),
        ("phil", "phillip"), ("phil", "philip"), ("gene", "eugene"), ("les", "lester"), ("lou", "louis"),
        ("ernie", "ernest")]
CANON = {}
for a, b in NICK:
    CANON.setdefault(a, b)
SUFFIX = re.compile(r",?\s+(jr|sr|ii|iii|iv)\.?$", re.I)


# people the name rules would wrongly match with someone else
DISTINCT = {"George Bush": ["george-h-w", "bush"],  # president 1989-1993, not George W. Bush
            "John W. Davis": ["john-w", "davis"],  # nominee in 1924, not John T. Davis (State Board of Education, 2000)
            "John L. Kennedy": ["john-l", "kennedy"],  # U.S. Senate 1916, not John F. Kennedy
            "John Y. McCollister": ["john-y", "mccollister"],  # Congress 1970-1976, not John S. McCollister (2008-2018)
            "Thomas C. Osborne": ["thomas-c", "osborne"],  # U.S. House 1926, not Tom Osborne (2000-2006)
            "Daniel Hill": ["daniel-1932", "hill"],  # U.S. House 1932, not Dan Hill (2010)
            "John J. Cavanaugh": ["john-j", "cavanaugh"],  # U.S. House 1976-1978, not John Cavanaugh (2020-2026)
            "Tony Raimondo Jr.": ["tony-jr", "raimondo"]}  # Regents 2012, not Tony Raimondo (U.S. Senate 2008)
# one printed name that covers two people: {name: [(first year, last year, person_id), ...]}, one row for each person
SPLIT_NAME = {"Lee Terry": [(1976, 1976, "lee-terry-1976"), (1998, 2014, "lee-terry")],
              "Paul Burke": [(1940, 1946, "paul-burke-1940"), (1988, 1988, "paul-burke")],
              # District 49 in 2008; the one in District 43 in 2012 is Mike Jacobson of District 42
              "Michael Jacobson": [(2008, 2008, "michael-jacobson"), (2012, 2012, "mike-jacobson")]}
# groups the archive's maintainer confirmed are one person (December 2026). A new spelling that joins one of these
# groups later is not covered, so the group goes back to needs_review
CONFIRMED = [
    {"Michael Jacobson", "Mike Jacobson"},  # the Michael of 2012 only: see SPLIT_NAME
    {"Adrian Petrescu", "Adrian S. Petrescu"},
    {"Amanda M. McGill", "Amanda McGill"},
    {"Ben Nelson", "Ben Nelson & Kim Robak", "Ben Nelson & Maxine Moul"},
    {"Bob Kerrey", "Bob Kerrey & Don McGinley"},
    {"Bob Tiemann", "Robert Tiemann"},
    {"C. David Hergert", "Dave Hergert", "David Hergert"},
    {"Charles Thone", "Charles Thone & Roland A. Luedtke"},
    {"Charlie A. Matulka", "Charlie Matulka"},
    {"Chase Oliver & Mike ter Maat", "Chase Russell Oliver"},
    {"Clarice Jackson", "Clarice L. Jackson"},
    {"Dave Copple", "David Copple"},
    {"Don Bacon", "Donald Bacon"},
    {"Duane Dufek", "Duane E F Dufek"},
    {"Ernest W. Chambers", "Ernie Chambers"},
    {"George C. Dungan III", "George Dungan"},
    {"Gerald T. Whelan", "Gerald T. Whelan & Orval Keyes"},
    {"Jack Graziano", "John J. Graziano"},
    {"Jessica L. Turek", "Jessica Lynn Turek"},
    {"John Cavanaugh", "John Cavanaugh Jr."},
    {"Jack Pokorny", "John Jack Pokorny"},
    {"John P. Stinner", "John P. Stinner Sr."},
    {"Joe Higgins", "Joseph Higgins"},
    {"Joe Biden", "Joseph R. Biden & Kamala D. Harris", "Joseph R. Biden Jr."},
    {"Larry Brock", "Lawrence Brock"},
    {"Larry Bolinger", "Larry L.S. Bolinger"},
    {"Lynne M. Walz", "Lynne Walz", "Lynne Walz and Ben Steffen"},
    {"Mark Elworth Jr.", "Mark G. Elworth Jr.", "Mark G. Elworth Jr. and Scott Zimmerman"},
    {"Marsha E. Fangmeyer", "Marsha Fangmeyer"},
    {"Michael Groene", "Mike Groene"},
    {"Pat McPherson", "Patrick J. McPherson"},
    {"Ray Aguilar", "Raymond M. Aguilar"},
    {"Richard Carter", "Richard N. Carter"},
    {"Tim Gragert", "Timothy J. Gragert"},
    {"Tony J. Ojeda", "Tony Ojeda"},
    {"Tyson Larson", "Tyson Rope Larson"},
]


def tokens(name):
    if name in DISTINCT:
        return DISTINCT[name]
    n = SUFFIX.sub("", name.strip().replace("’", "'"))  # some books print curly apostrophes
    n = re.sub(r"\"[^\"]*\"|\([^)]*\)", " ", n)  # nicknames in quotes or parentheses
    parts = [p for p in re.split(r"[\s.]+", n.lower().replace(",", " ")) if p]
    return [p for p in parts if len(p) > 1]  # drops middle initials


def strict_key(name):
    t = tokens(name)
    return " ".join(t) if t else name.lower()


def loose_key(name):
    t = tokens(name)
    if len(t) < 2:
        return None
    return (CANON.get(t[0], t[0]), t[-1])


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def empty():
    return {"offices": set(), "years": set(), "parties": set(), "races": set()}


def split_id(name, year):
    ids = [pid for first, last, pid in SPLIT_NAME[name] if first <= int(year) <= last]
    if len(ids) != 1:
        raise SystemExit(f"{name} in {year}: add the year to SPLIT_NAME")
    return ids[0]


def main():
    seen = defaultdict(empty)
    split = defaultdict(empty)  # (name, person_id) for the names in SPLIT_NAME
    with open(ROOT / "data" / "race_results.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["is_write_in"] == "True" or r["jurisdiction_type"] != "race_total":
                continue
            c, year = r["candidate"], r["election_date"][:4]
            for d in [seen[c]] + ([split[c, split_id(c, year)]] if c in SPLIT_NAME else []):
                d["offices"].add(r["office"])
                d["years"].add(year)
                if r["party"]:
                    d["parties"].add(r["party"])
                d["races"].add(r["race_id"])
    ticket = re.compile(r"\s+(?:&|and)\s+")
    lead = {c: (ticket.split(c)[0].strip() if seen[c]["offices"] & {"President", "Governor"} else c) for c in seen}
    # rule 1 and 3
    groups = defaultdict(set)
    for c in seen:
        groups[strict_key(lead[c])].add(c)
    # rule 2: merge strict groups with the same loose key and a shared office
    by_loose = defaultdict(list)
    for k, cs in groups.items():
        lk = loose_key(lead[next(iter(cs))])
        if lk:
            by_loose[lk].append(k)
    parent = {k: k for k in groups}
    review = set()

    def find(k):
        while parent[k] != k:
            k = parent[k]
        return k
    for lk, ks in by_loose.items():
        for i in range(1, len(ks)):
            a, b = ks[0], ks[i]
            oa = set().union(*(seen[c]["offices"] for c in groups[a]))
            ob = set().union(*(seen[c]["offices"] for c in groups[b]))
            if oa & ob:
                parent[find(b)] = find(a)
                review.add(find(a))
    merged = defaultdict(set)
    for k, cs in groups.items():
        merged[find(k)] |= cs
    for root, cs in merged.items():
        sufs = {(SUFFIX.search(lead[c]) or [None, ""])[1].lower() for c in cs}
        offs = [set().union(seen[c]["offices"]) for c in cs]
        if len(cs) > 1 and (len(sufs) > 1 or not set.intersection(*offs)):
            review.add(root)  # "Jr." on one spelling only, or no office in common: may be two people
    for names in CONFIRMED:
        if not any(names <= cs for cs in merged.values()):
            raise SystemExit(f"CONFIRMED names are not in one group: {sorted(names)}")
    rows = []
    for root, cs in merged.items():
        # display name: the spelling used most recently, then the longest
        display = lead[max(cs, key=lambda c: (max(seen[c]["years"]), c == lead[c], len(c)))]
        pid = slug(display)
        needs = root in review and len(cs) > 1 and not any(cs <= names for names in CONFIRMED)
        for c in sorted(cs):
            people = [(p, split[c, p]) for _, _, p in SPLIT_NAME[c]] if c in SPLIT_NAME else [(pid, seen[c])]
            for p, d in people:
                rows.append({"candidate": c, "person_id": p, "display_name": display if p == pid else c,
                             "offices": "; ".join(sorted(d["offices"])), "parties": "; ".join(sorted(d["parties"])),
                             "first_year": min(d["years"]), "last_year": max(d["years"]), "races": len(d["races"]),
                             "spellings": len(cs), "needs_review": "yes" if needs else ""})
    names_of = defaultdict(set)
    for r in rows:
        names_of[r["person_id"]].add(r["candidate"])
    for r in rows:  # a split name can leave its group, so count again for each person
        r["spellings"] = len(names_of[r["person_id"]])
    ids = defaultdict(set)
    for r in rows:
        ids[r["person_id"]].add(r["display_name"])
    for r in rows:  # two different people with one slug
        if len(ids[r["person_id"]]) > 1:
            r["person_id"] += "-" + slug(r["display_name"])[:12]
    rows.sort(key=lambda r: (r["person_id"], r["candidate"]))
    with open(ROOT / "data" / "candidates.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("wrote data/candidates.csv:", len(rows), "rows,", len({r["person_id"] for r in rows}), "people,",
          sum(1 for r in rows if r["spellings"] > 1), "names in multi-spelling groups,",
          sum(1 for r in rows if r["needs_review"]), "to review")


if __name__ == "__main__":
    main()
