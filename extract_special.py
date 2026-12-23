"""Read the one special-election book, Congressional District 1 on June 28, 2022.

    python3 extract_special.py      # check the book and print what it holds; writes nothing

extract_races.py, extract_voter_registration.py and extract_voting_by_method.py add these rows to their files. The book
has three small tables covering 12 counties, so it is read here and not by the statewide table readers. Any failed check
stops the run. Needs pdftotext (poppler).
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PDF = ROOT / "pdfs" / "2022_special.pdf"
ELECTION = {"election_date": "2022-06-28", "election_type": "special"}
DISTRICT = "Congressional District 1"  # the book prints "Statewide Total" on this row, but it covers only the district
PARTIES = ["Republican", "Democratic", "Libertarian", "Legal Marijuana NOW", "Nonpartisan", "Total"]
METHODS = [("Polling Place", "At Polls"), ("All Mail Precincts", "All Mail Precincts"), ("Provisional", "Provisional"),
           ("Early/Absentee", "Early Voting"), ("Military & Overseas", "Military & Overseas"), ("Total", "Total Voting")]
CANDIDATES = [("Mike Flood", "Republican"), ("Patty Pansing Brooks", "Democratic")]  # parties: 2022 general book
COUNTIES = ["Butler", "Cass", "Colfax", "Cuming", "Dodge", "Lancaster", "Madison", "Platte", "Polk", "Sarpy", "Seward",
            "Stanton"]


def check(ok, message):
    if not ok:
        sys.exit(f"2022_special: {message}")


def table(page, start, headings, columns):
    """{county or "Total": numbers} and {split county: its precincts in the district} for the table after `start`."""
    text = subprocess.run(["pdftotext", "-layout", "-f", str(page), "-l", str(page), str(PDF), "-"],
                          capture_output=True, text=True, check=True).stdout
    check(start in text, f"p. {page}: no heading {start!r}")
    lines = text[text.index(start) + len(start):].splitlines()
    first = next((ln for ln in lines if ln.split() and ln.split()[0] == "County"), "")
    found = [first.find(h) for h in headings]
    check(-1 not in found and found == sorted(found), f"p. {page}: column headings are not as expected in {first!r}")
    rows, split = {}, {}
    for line in lines:
        m = re.fullmatch(r"\s*(Statewide Total|Total|[A-Z][a-z]+)(?: \((\d+) precincts\))?((?:\s+\d[\d,]*)+)\s*", line)
        if not m:
            if rows and re.search(r"[A-Za-z]", line):
                break  # the next heading
            continue
        name = "Total" if "Total" in m[1] else m[1]
        check(name not in rows, f"p. {page}: {name} appears twice")
        rows[name] = [int(n.replace(",", "")) for n in m[3].split()]
        if m[2]:
            split[name] = m[2]
    check(list(rows) == ["Total", *COUNTIES], f"p. {page}: unexpected rows {list(rows)}")
    check(all(len(v) == columns for v in rows.values()), f"p. {page}: a row has the wrong number of columns")
    for k in range(columns):
        check(sum(rows[c][k] for c in COUNTIES) == rows["Total"][k], f"p. {page}: column {k + 1} does not add up")
    return rows, split


def read():
    registered, split = table(5, "Number of Registered Voters in 1st Congressional District",
                              ["Precincts", "Republican", "Democratic", "Libertarian", "NOW", "Nonpartisan", "Total"], 7)
    voting, split2 = table(5, "Total Voting by Method",
                           ["At Polls", "Precincts", "Provisional", "Early Voting", "Overseas", "Total Voting"], 6)
    votes, split3 = table(6, "Remainder of Term", [c for c, _ in CANDIDATES], 2)
    check(split == split2 == split3, "the tables do not agree on which counties are split")
    check(all(int(n) == registered[c][0] for c, n in split.items()), "precinct counts do not agree")
    for name in ["Total", *COUNTIES]:
        check(sum(registered[name][1:-1]) == registered[name][-1], f"{name}: parties do not add up")
        check(sum(voting[name][:-1]) == voting[name][-1], f"{name}: methods do not add up")
        check(sum(votes[name]) <= voting[name][-1] <= registered[name][-1], f"{name}: more votes than voters")
    return registered, voting, votes, split


def place(name):
    if name == "Total":
        return {"jurisdiction": DISTRICT, "jurisdiction_type": "district"}
    return {"jurisdiction": name, "jurisdiction_type": "county"}


def registration_rows():
    return [{**ELECTION, **place(name), "precincts": v[0], "party": p, "count": n}
            for name, v in read()[0].items() for p, n in zip(PARTIES, v[1:])]


def method_rows():
    return [{**ELECTION, **place(name), "method": m, "method_as_printed": printed, "in_total": "TRUE", "count": n}
            for name, v in read()[1].items() for (m, printed), n in zip(METHODS, v)]


def race_rows():
    _, _, votes, split = read()
    return [{**ELECTION, "race_id": "2022-06-28-u-s-house-district-1-remainder-of-term", "office": "U.S. House",
             "office_level": "federal", "office_as_printed": "Member of the U.S. House of Representatives",
             "district": "District 1", "district_inferred": False, "term": "Remainder of Term", "primary_ballot": "",
             "voter_group": "", "is_recount": False, "jurisdiction": name,
             "jurisdiction_type": "race_total" if name == "Total" else "county",
             "partial_county_precincts": split.get(name, ""), "candidate": c, "party": party, "candidate_as_printed": c,
             "is_write_in": False, "winner": "", "votes": n, "total_derived": False, "ocr_derived": False}
            for name, v in votes.items() for (c, party), n in zip(CANDIDATES, v)]


if __name__ == "__main__":
    print(f"2022_special: {len(race_rows())} race rows, {len(registration_rows())} registration rows, "
          f"{len(method_rows())} voting rows, all checks pass")
