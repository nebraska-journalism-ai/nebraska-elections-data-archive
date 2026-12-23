"""Read general elections before 2000 (President 1916-1996, Governor 1916-1998, U.S. Senate 1916-1996,
U.S. House 1916-1998) from hand transcriptions of the scanned books.

    python3 extract_older_books.py    # check the transcriptions and print what they hold; writes nothing

extract_races.py adds these rows to data/race_results.csv. The books are images with no usable text, so the numbers in
corrections/<office>_<contest>.txt (the contest is the year, or "1934_vacancy" for a second one that day) were typed from the page images:

    @election 1976-11-02
    @office For President                 the heading as printed
    @term Full Term                       only where the book prints a term
    @page 3                               starts a table
    @district 1                           U.S. House only; one table per district
    @group                                blank, or the voters a separate table covers ("New residents")
    @col candidate | as printed | party   one per column; "*" after the party = the book marks this candidate as winner
    Adams 4949 7612 62 35 160
    TOTAL 233287 359219 3378 1476 9383    the printed totals

Every column must add up to its printed total, except the known differences below. Any other failure stops the run.
The U.S. House districts of a year must cover the 93 counties once (Cass is in two districts in 1982-1998).
Columns with the same candidate (the three unnamed write-in columns of 1994) are added together after that check.
"""
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SENATE = [1916, 1918, 1922, 1924, 1928, 1930, 1934, "1934_vacancy", 1936, 1940, 1942, 1946, 1948, 1952, "1952_vacancy",
          1954, "1954_vacancy_1955", "1954_vacancy_1959", 1958, 1960, 1964, 1966, 1970, 1972, 1976, 1978, 1982, 1984, 1988,
          1990, 1994, 1996]  # "vacancy": elected to finish a term, on the same day as a regular race
OFFICES = {  # file name in corrections/: office, office level, contests (the year, or the year and a suffix)
    "president": ("President", "federal", range(1916, 2000, 4)),
    "governor": ("Governor", "state", [*range(1916, 1966, 2), *range(1966, 2000, 4)]),  # four-year terms from 1966
    "senate": ("U.S. Senate", "federal", SENATE),
    "house": ("U.S. House", "federal", [*range(1916, 2000, 2), "1922_vacancy"]),
}
SPLIT = {"Cass": range(1982, 2000)}  # years a county is in two U.S. House districts; each table has only its part
# (office, contest, candidate): what the counties add up to, where the book prints a different total. Printed totals are kept.
# For U.S. House the contest includes the district.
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
    ("house", "1920 District 6", "Thomas C. Grimes"): 20790,  # printed 2,790; the printed total lost a digit
    ("house", "1922 District 2", "Roy M. Harrop"): 3078,  # printed 3,048
    ("house", "1922 District 4", "M. O. McLaughlin"): 29942,  # printed 29,743
    ("house", "1922 District 6", "John A. Smith"): 3672,  # printed 8,672; the first digit of the printed total is probably wrong
    ("house", "1922_vacancy District 6", "A. R. Humphrey"): 40116,  # printed 40,079
    ("house", "1922_vacancy District 6", "Will M. Maupin"): 32326,  # printed 32,348
    ("house", "1922_vacancy District 6", "B. J. Minort"): 6920,  # printed 6,916
    ("house", "1924 District 5", "Ashton C. Shallenberger"): 34766,  # printed 37,766
    ("house", "1940 District 4", "R. O. Canady"): 29291,  # printed 29,311
    ("house", "1942 District 3", "George Hally"): 27708,  # printed 27,208
    ("house", "1944 District 4", "Tom Lanigan"): 34484,  # printed 34,394
    ("house", "1952 District 3", "R. D. Harrison"): 89879,  # printed 89,379
    ("house", "1960 District 1", "Phil Weaver"): 89276,  # printed 89,376
    ("house", "1960 District 3", "Ralph F. Beermann"): 68129,  # printed 67,129; Burt is probably 1,000 too high
    ("house", "1976 District 3", "Virginia Smith"): 150740,  # printed 150,720; Platte could be 8,060 instead of 8,080
    ("house", "1980 District 3", "Stan Ditus"): 34947,  # printed 34,967; worn type, a county may be misread
    ("house", "1986 District 3", "Scott E. Sidwell"): 58870,  # printed 59,182; worn type, some counties may be misread
    ("house", "1988 District 3", "Virginia Smith"): 170129,  # printed 170,302; smudged type, some counties may be misread
    ("house", "1988 District 3", "John D. Racek"): 45233,  # printed 45,183; smudged type, some counties may be misread
}
COUNTIES = 93


def check(ok, message):
    if not ok:
        sys.exit(f"older books: {message}")


def read(key, contest):
    """(election date, office as printed, term, tables); a table is {"page", "district", "group", "cols", "rows"}."""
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
            tables.append({"page": rest, "district": "", "group": "", "cols": [], "rows": {}})
        elif key == "@district":
            tables[-1]["district"] = f"District {rest}"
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
    house = {}  # (year, district) -> counties of the regular U.S. House race
    for key, (office_name, level, contests) in OFFICES.items():
        for contest in contests:
            date, office, term, tables = read(key, contest)
            term_slug = "-" + term.lower().replace(" ", "-") if term else ""
            if key == "house":
                districts = [t["district"] for t in tables]
                check("" not in districts and len(set(districts)) == len(tables) and not any(t["group"] for t in tables),
                      f"{key} {contest}: unexpected tables")
                if isinstance(contest, int):
                    for t in tables:
                        house[contest, t["district"]] = {c for c in t["rows"] if c != "TOTAL"}
                    times = Counter(c for t in tables for c in t["rows"] if c != "TOTAL")
                    check(times == {c: 2 if contest in SPLIT.get(c, ()) else 1 for c in names},
                          f"{key} {contest}: the districts do not cover every county once")
            else:
                allowed = ([""], ["", "New residents"]) if key == "president" else ([""],)
                check([t["group"] for t in tables] in allowed and not any(t["district"] for t in tables),
                      f"{key} {contest}: unexpected tables")
            for t in tables:
                district = t["district"]
                contest_name = f"{contest} {district}" if district else contest
                label = f"{key} {contest_name}"
                race = {"senate": "u-s-senate", "house": "u-s-house"}.get(key, key)
                race += "-" + district.lower().replace(" ", "-") if district else ""
                race += term_slug
                counties = [c for c in t["rows"] if c != "TOTAL"]
                check("TOTAL" in t["rows"], f"{label}: no TOTAL row")
                if district:
                    check(set(counties) == house[int(str(contest)[:4]), district], f"{label}: not the district's counties")
                elif not t["group"]:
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
                        check(not t["group"] and KNOWN_SOURCE_ISSUES.get((key, contest_name, candidate)) == s,
                              f"{label} {t['group']} {candidate}: counties sum to {s}, printed total {total}")
                        used.add((key, contest_name, candidate))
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
                            "office": office_name, "office_level": level, "office_as_printed": office, "district": district,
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
