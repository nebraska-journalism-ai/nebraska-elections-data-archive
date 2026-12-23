"""Read the presidential general elections of 1916-1996 from hand transcriptions of the scanned books.

    python3 extract_president.py      # check the transcriptions and print what they hold; writes nothing

extract_races.py adds these rows to data/race_results.csv. The books are images with no usable text, so the numbers in
corrections/president_<year>.txt were typed from the page images:

    @election 1976-11-02
    @office For President                 the heading as printed
    @page 3
    @group                                blank, or the voters a separate table covers ("New residents")
    @col candidate | as printed | party   one per column; "*" after the party = the book marks this candidate as winner
    Adams 4949 7612 62 35 160
    TOTAL 233287 359219 3378 1476 9383    the printed totals

Every column must add up to its printed total, except the known book errors below. Any other failure stops the run.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
YEARS = range(1916, 2000, 4)
# (year, candidate): what the counties add up to, where the book prints a different total. Printed totals are kept.
KNOWN_SOURCE_ISSUES = {
    (1936, "Franklin D. Roosevelt"): 347445,  # printed 347,454
    (1936, "Alfred M. Landon"): 247731,  # printed 248,731
    (1976, "Jimmy Carter"): 233293,  # printed 233,287, corrected by hand on the page to 233,293
}
COUNTIES = 93


def check(ok, message):
    if not ok:
        sys.exit(f"president: {message}")


def read(year):
    """(election date, office as printed, tables); a table is {"page", "group", "cols", "rows"}."""
    f = ROOT / "corrections" / f"president_{year}.txt"
    date = office = None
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
    check(date and date.startswith(str(year)) and office and tables, f"{f.name}: incomplete")
    return date, office, tables


def race_rows():
    out, names = [], None
    used = set()
    for year in YEARS:
        date, office, tables = read(year)
        check([t["group"] for t in tables] in ([""], ["", "New residents"]), f"{year}: unexpected tables")
        for t in tables:
            counties = [c for c in t["rows"] if c != "TOTAL"]
            check("TOTAL" in t["rows"], f"{year}: no TOTAL row")
            if not t["group"]:
                names = names or set(counties)
                check(len(counties) == COUNTIES and set(counties) == names, f"{year}: not the same {COUNTIES} counties")
            check(set(counties) <= names, f"{year}: unknown county in {t['group']}")
            check(all(len(v) == len(t["cols"]) for v in t["rows"].values()), f"{year}: a row has the wrong width")
            marked = [c for c in t["cols"] if c[2].endswith("*")]
            check(len(marked) <= (0 if t["group"] else 1), f"{year}: more than one winner")
            for k, (candidate, printed, party) in enumerate(t["cols"]):
                total = t["rows"]["TOTAL"][k]
                s = sum(t["rows"][c][k] for c in counties)
                if s != total:
                    check(not t["group"] and KNOWN_SOURCE_ISSUES.get((year, candidate)) == s,
                          f"{year} {t['group']} {candidate}: counties sum to {s}, printed total {total}")
                    used.add((year, candidate))
                if party.endswith("*"):
                    check(total == max(t["rows"]["TOTAL"]), f"{year}: winner mark is not on the top vote-getter")
                for name in ["TOTAL", *counties]:
                    out.append({
                        "election_date": date, "election_type": "general",
                        "race_id": f"{date}-president" + ("-new-residents" if t["group"] else ""),
                        "office": "President", "office_level": "federal", "office_as_printed": office, "district": "",
                        "district_inferred": False, "term": "", "primary_ballot": "", "voter_group": t["group"],
                        "is_recount": False, "jurisdiction": "Total" if name == "TOTAL" else name,
                        "jurisdiction_type": "race_total" if name == "TOTAL" else "county",
                        "partial_county_precincts": "", "candidate": candidate, "party": party.rstrip("*"),
                        "candidate_as_printed": printed, "is_write_in": candidate == "Write-in",
                        "winner": party.endswith("*") if marked else "", "votes": t["rows"][name][k],
                        "total_derived": False, "ocr_derived": False})
    check(used == set(KNOWN_SOURCE_ISSUES), "a known source issue no longer occurs")
    return out


if __name__ == "__main__":
    rows = race_rows()
    for r in rows:
        if r["jurisdiction_type"] == "race_total":
            print(r["race_id"], r["candidate"], r["party"], f"{r['votes']:,}", "winner" if r["winner"] is True else "")
    print(len(rows), "rows")
