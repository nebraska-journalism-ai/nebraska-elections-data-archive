#!/usr/bin/env python3
"""Extract statewide ballot measure results (amendments, initiatives, referendums) into a long/tidy CSV.

    python3 extract_ballot_measures.py

Reads data/measures.csv, the hand-maintained list of measures (wording, book and PDF pages), and writes
data/ballot_measures.csv: one row per measure x jurisdiction x choice. Text-layer books are read with pdftotext
(poppler); the scanned books come from corrections/measures_<book>.csv, transcribed from the page images.
Nothing is written unless every check passes. See data/ballot_measures.ERRATA.md.
"""
import csv
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIELDS = ["election_date", "election_type", "measure_id", "measure_type", "measure_number",
          "jurisdiction", "jurisdiction_type", "choice", "votes"]
CHOICES = [("For", "Against"), ("Yes", "No"), ("Retain", "Repeal")]

# More votes than ballots cast in the book itself. Kept as printed; see the ERRATA.
KNOWN_OVER_BALLOTS = {("2000-05-09-amendment-1", "Dixon"), ("2002-11-05-amendment-2", "Hamilton"),
                      ("2016-11-08-referendum-426", "Nuckolls")}


def read(name):
    with open(ROOT / name, newline="") as f:
        return list(csv.DictReader(f))


def pages_of(m):
    a, _, b = m["pdf_pages"].partition("-")
    return range(int(a), int(b or a) + 1)


def from_text(m, counties):
    text = "\n".join(subprocess.run(
        ["pdftotext", "-layout", "-f", str(p), "-l", str(p), str(ROOT / "pdfs" / m["book"]), "-"],
        capture_output=True, text=True, check=True).stdout for p in pages_of(m))
    # The choices are the column headings ("County  For  Against", some with a check mark on the winning side).
    choices = {c for c in CHOICES if re.search(rf"\b{c[0]}\s*[✓✔]?\s+{c[1]}\b", text)}
    if len(choices) != 1:
        raise RuntimeError(f"{m['measure_id']}: column headings not recognised {choices}")
    # Rows are matched by county name anywhere on a line, because most pages print two or more blocks side by side.
    names = "|".join(sorted(map(re.escape, counties), key=len, reverse=True))
    row = re.compile(rf"(?<![A-Za-z])({names}|Statewide Total|TOTAL|Total)\s+(\d[\d,]*)\s+(\d[\d,]*)(?![\d,%])")
    votes = {}
    for name, a, b in row.findall(text):
        name = "Statewide" if "total" in name.lower() else name
        v = (int(a.replace(",", "")), int(b.replace(",", "")))
        if votes.setdefault(name, v) != v:
            raise RuntimeError(f"{m['measure_id']}: two different rows for {name}")
    return choices.pop(), votes


def from_transcription(m):
    rows = [r for r in read(f"corrections/measures_{m['book'][:-4]}.csv") if r["measure_number"] == m["measure_number"]]
    if len({r["jurisdiction"] for r in rows}) != len(rows):
        raise RuntimeError(f"{m['measure_id']}: repeated county")
    return ((rows[0]["first_choice"], rows[0]["second_choice"]),
            {r["jurisdiction"]: (int(r["first_votes"]), int(r["second_votes"])) for r in rows})


def check_list(measures):
    """The list itself is complete: initiatives and referendums are numbered in one sequence, and amendments from 1."""
    problems = []
    nums = [int(m["measure_number"]) for m in measures if m["measure_type"] != "amendment"]
    if nums != list(range(nums[0], nums[-1] + 1)):
        problems.append(f"gap in initiative/referendum numbers: {nums}")
    for d in sorted({m["election_date"] for m in measures}):
        a = sorted({int(m["measure_number"].split()[0]) for m in measures
                    if m["election_date"] == d and m["measure_type"] == "amendment"})
        if a != list(range(1, len(a) + 1)):
            problems.append(f"gap in amendment numbers {d}: {a}")
    return problems


def main():
    measures = read("data/measures.csv")
    ballots = {(r["election_date"], r["jurisdiction"]): int(r["count"]) for r in read("data/voting_by_method.csv")
               if r["method"] == "Total" and r["election_type"] != "special"}  # the special covered one district
    counties = sorted({j for _, j in ballots if j != "Statewide"})
    problems, over, out = check_list(measures), set(), []
    for m in measures:
        choices, votes = from_text(m, counties) if m["read_from"] == "text layer" else from_transcription(m)
        mid = m["measure_id"]
        if set(votes) != set(counties) | {"Statewide"}:
            problems.append(f"{mid}: jurisdictions {sorted(set(votes) ^ (set(counties) | {'Statewide'}))}")
            continue
        for k in (0, 1):
            s = sum(votes[c][k] for c in counties)
            if s != votes["Statewide"][k]:
                problems.append(f"{mid} {choices[k]}: counties sum to {s}, printed total {votes['Statewide'][k]}")
        for j in ["Statewide"] + counties:
            if sum(votes[j]) > ballots[m["election_date"], j]:
                over.add((mid, j))
            for k in (0, 1):
                out.append([m["election_date"], m["election_type"], mid, m["measure_type"], m["measure_number"], j,
                            "state" if j == "Statewide" else "county", choices[k], votes[j][k]])
        print(f"{mid}: {choices[0]} {votes['Statewide'][0]:,}, {choices[1]} {votes['Statewide'][1]:,}")
    if over != KNOWN_OVER_BALLOTS:
        problems.append(f"more votes than ballots cast, different from the known list: {sorted(over ^ KNOWN_OVER_BALLOTS)}")
    if problems:
        sys.exit("not written:\n  " + "\n  ".join(problems))
    with open(ROOT / "data" / "ballot_measures.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(out)
    print(f"wrote data/ballot_measures.csv {len(out)} rows, {len(measures)} measures; "
          f"{len(over)} known cases of more votes than ballots")


if __name__ == "__main__":
    main()
