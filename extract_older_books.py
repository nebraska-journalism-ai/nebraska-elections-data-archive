"""Read general elections before 2000 (President 1916-1996, Governor 1916-1998, U.S. Senate 1916-1996) from hand transcriptions of the scanned books.

    python3 extract_older_books.py    # check the transcriptions and print what they hold; writes nothing

extract_races.py adds these rows to data/race_results.csv. The books are images with no usable text, so the numbers in
corrections/<office>_<contest>.txt (the contest is the year, or "1934_vacancy" for a second one that day) were typed from the page images:

    @election 1976-11-02
    @office For President                 the heading as printed
    @term Full Term                       only where the book prints a term
    @page 3
    @group                                blank, or the voters a separate table covers ("New residents")
    @col candidate | as printed | party   one per column; "*" after the party = the book marks this candidate as winner
    Adams 4949 7612 62 35 160
    TOTAL 233287 359219 3378 1476 9383    the printed totals

Every column must add up to its printed total, except the known differences below. Any other failure stops the run.
Columns with the same candidate (the three unnamed write-in columns of 1994) are added together after that check.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SENATE = [1916, 1918, 1922, 1924, 1928, 1930, 1934, "1934_vacancy", 1936, 1940, 1942, 1946, 1948, 1952, "1952_vacancy",
          1954, "1954_vacancy_1955", "1954_vacancy_1959", 1958, 1960, 1964, 1966, 1970, 1972, 1976, 1978, 1982, 1984, 1988,
          1990, 1994, 1996]  # "vacancy": elected to finish a term, on the same day as a regular race
OFFICES = {  # file name in corrections/: office, office level, contests (the year, or the year and a suffix)
    "president": ("President", "federal", range(1916, 2000, 4)),
    "governor": ("Governor", "state", [*range(1916, 1966, 2), *range(1966, 2000, 4)]),  # four-year terms from 1966
    "senate": ("U.S. Senate", "federal", SENATE),
}
# (office, contest, candidate): what the counties add up to, where the book prints a different total. Printed totals are kept.
KNOWN_SOURCE_ISSUES = {
    ("president", 1936, "Franklin D. Roosevelt"): 347445,  # printed 347,454
    ("president", 1936, "Alfred M. Landon"): 247731,  # printed 248,731
    ("president", 1976, "Jimmy Carter"): 233293,  # printed 233,287, corrected by hand on the page to 233,293
    ("governor", 1918, "Samuel R. McKelvie"): 121188,  # printed 120,888
    ("governor", 1920, "John H. Morehead"): 130380,  # printed 130,433
    ("governor", 1920, "Arthur G. Wray"): 88900,  # printed 88,905
    ("governor", 1936, "Dwight Griswold"): 257279,  # printed 257,267
    ("governor", 1948, "Frank Sorrell"): 190223,  # printed 190,214
    ("governor", 1950, "Val Peterson"): 247089,  # printed 247,081
    ("governor", 1962, "Frank B. Morrison"): 242664,  # printed 242,669; broken type, a county may be misread
    ("governor", 1962, "Fred A. Seaton"): 221869,  # printed 221,885; broken type, a county may be misread
    ("governor", 1964, "Frank B. Morrison"): 347006,  # printed 347,026; Dixon could be 1,987 instead of 1,967
    ("governor", 1986, "Helen Boosalis & Donald F. McGinley"): 265151,  # printed 265,156; worn type
    ("senate", 1918, "John H. Morehead"): 99696,  # printed 99,690
    ("senate", 1918, "George W. Norris"): 119486,  # printed 120,086
    ("senate", 1922, "R. B. Howell"): 220355,  # printed 220,350
    ("senate", 1928, "Richard L. Metcalfe"): 204707,  # printed 204,737; broken type, a county may be misread
    ("senate", 1936, "Terry Carpenter"): 108390,  # printed 108,391
    ("senate", 1936, "George W. Norris"): 258773,  # printed 258,700; blotted column, some counties may be misread
    ("senate", 1942, "George W. Norris"): 108901,  # printed 108,851
    ("senate", "1952_vacancy", "Dwight Griswold"): 369843,  # printed 369,841
    ("senate", 1960, "Robert B. Conrad"): 245837,  # printed 245,807, corrected by hand on the page to 245,837
    ("senate", 1976, "Write-in"): 168,  # printed 163; Gage's 5 is printed in this column but fits the next one
    ("senate", 1976, "Lenore Etchison"): 53,  # printed 58
    ("senate", 1988, "Bob Kerrey"): 378698,  # printed 378,717; smudged type, some counties may be misread
    ("senate", 1988, "Ernie Chambers"): 10381,  # printed 10,372; smudged type, some counties may be misread
}
COUNTIES = 93


def check(ok, message):
    if not ok:
        sys.exit(f"older books: {message}")


def read(key, contest):
    """(election date, office as printed, term, tables); a table is {"page", "group", "cols", "rows"}."""
    f = ROOT / "corrections" / f"{key}_{contest}.txt"
    date = office = None
    term = ""
    tables = []
    for line in f.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, rest = line.partition(" ")
        rest = rest.strip()
        if key == "@election":
            date = rest
        elif key == "@office":
            office = rest
        elif key == "@term":
            term = rest
        elif key == "@page":
            tables.append({"page": rest, "group": "", "cols": [], "rows": {}})
        elif key == "@group":
            tables[-1]["group"] = rest
        elif key == "@col":
            parts = [p.strip() for p in rest.split("|")]
            check(len(parts) == 3, f"{f.name}: cannot read {line!r}")
            tables[-1]["cols"].append(parts)
        else:
            m = re.fullmatch(r"([A-Za-z][A-Za-z ]*?)((?: \d+)+)", line)
            check(m, f"{f.name}: cannot read {line!r}")
            check(m[1] not in tables[-1]["rows"], f"{f.name}: {m[1]} appears twice")
            tables[-1]["rows"][m[1]] = [int(v) for v in m[2].split()]
    check(date and date.startswith(str(contest)[:4]) and office and tables, f"{f.name}: incomplete")
    return date, office, term, tables


def race_rows():
    out, names, used = [], None, set()
    for key, (office_name, level, contests) in OFFICES.items():
        for contest in contests:
            date, office, term, tables = read(key, contest)
            label = f"{key} {contest}"
            race = {"senate": "u-s-senate"}.get(key, key) + ("-" + term.lower().replace(" ", "-") if term else "")
            allowed = ([""], ["", "New residents"]) if key == "president" else ([""],)
            check([t["group"] for t in tables] in allowed, f"{label}: unexpected tables")
            for t in tables:
                counties = [c for c in t["rows"] if c != "TOTAL"]
                check("TOTAL" in t["rows"], f"{label}: no TOTAL row")
                if not t["group"]:
                    names = names or set(counties)
                    check(len(counties) == COUNTIES and set(counties) == names, f"{label}: not the same {COUNTIES} counties")
                check(set(counties) <= names, f"{label}: unknown county in {t['group']}")
                check(all(len(v) == len(t["cols"]) for v in t["rows"].values()), f"{label}: a row has the wrong width")
                marked = [c for c in t["cols"] if c[2].endswith("*")]
                check(len(marked) <= (0 if t["group"] else 1), f"{label}: more than one winner")
                columns = {}  # candidate -> [as printed, party, votes by jurisdiction]
                for k, (candidate, printed, party) in enumerate(t["cols"]):
                    total = t["rows"]["TOTAL"][k]
                    s = sum(t["rows"][c][k] for c in counties)
                    if s != total:
                        check(not t["group"] and KNOWN_SOURCE_ISSUES.get((key, contest, candidate)) == s,
                              f"{label} {t['group']} {candidate}: counties sum to {s}, printed total {total}")
                        used.add((key, contest, candidate))
                    if party.endswith("*"):
                        check(total == max(t["rows"]["TOTAL"]), f"{label}: winner mark is not on the top vote-getter")
                    votes = {n: t["rows"][n][k] for n in ["TOTAL", *counties]}
                    if candidate in columns:
                        check(columns[candidate][:2] == [printed, party], f"{label}: {candidate} has two headings")
                        columns[candidate][2] = {n: v + votes[n] for n, v in columns[candidate][2].items()}
                    else:
                        columns[candidate] = [printed, party, votes]
                for candidate, (printed, party, votes) in columns.items():
                    for name, v in votes.items():
                        out.append({
                            "election_date": date, "election_type": "general",
                            "race_id": f"{date}-{race}" + ("-new-residents" if t["group"] else ""),
                            "office": office_name, "office_level": level, "office_as_printed": office, "district": "",
                            "district_inferred": False, "term": term, "primary_ballot": "", "voter_group": t["group"],
                            "is_recount": False, "jurisdiction": "Total" if name == "TOTAL" else name,
                            "jurisdiction_type": "race_total" if name == "TOTAL" else "county",
                            "partial_county_precincts": "", "candidate": candidate, "party": party.rstrip("*"),
                            "candidate_as_printed": printed, "is_write_in": candidate == "Write-in",
                            "winner": party.endswith("*") if marked else "", "votes": v,
                            "total_derived": False, "ocr_derived": False})
    check(used == set(KNOWN_SOURCE_ISSUES), "a known source issue no longer occurs")
    return out


if __name__ == "__main__":
    rows = race_rows()
    for r in rows:
        if r["jurisdiction_type"] == "race_total":
            print(r["race_id"], r["candidate"], r["party"], f"{r['votes']:,}", "winner" if r["winner"] is True else "")
    print(len(rows), "rows")
