"""Write data/elections.csv: one row per canvass book, with what the archive holds for it.

    python3 build_elections.py

Reads manifest.csv, the PDFs in pdfs/ and the seven datasets in data/. Needs pdfinfo and pdftotext (poppler).
"""
import csv
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATES = {}  # (year, type) -> election date, taken from the datasets themselves
IDS = {"race_results": "race_id", "ballot_measures": "measure_id",
       "judicial_retention": "retention_id", "local_results": "race_id"}  # datasets where contests are counted too


def pdf_pages(path):
    out = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True, check=True).stdout
    return int(next(ln.split()[-1] for ln in out.splitlines() if ln.startswith("Pages:")))


def text_pages(path, pages):
    """How many pages have a text layer (more than a few characters of extractable text)."""
    n = 0
    for p in range(1, pages + 1):
        t = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), "-q", str(path), "-"],
                           capture_output=True, text=True).stdout
        n += len(t.strip()) > 20
    return n


def main():
    counts = {}
    for name in ["race_results", "ballot_measures", "judicial_retention", "local_results", "voter_registration", "voting_by_method",
                 "voting_by_party"]:
        c = Counter()
        races = {}
        with open(ROOT / "data" / f"{name}.csv", newline="") as f:
            for r in csv.DictReader(f):
                key = (r["election_date"][:4], r["election_type"])
                DATES[key] = r["election_date"]
                c[key] += 1
                if name in IDS:
                    races.setdefault(key, set()).add(r[IDS[name]])
        counts[name] = c
        if name in IDS:
            counts[name + "_contests"] = {k: len(v) for k, v in races.items()}
    rows = []
    with open(ROOT / "manifest.csv", newline="") as f:
        for m in csv.DictReader(f):
            key = (m["year"], m["election"])
            pdf = ROOT / "pdfs" / m["file"]
            pages = pdf_pages(pdf)
            tp = text_pages(pdf, pages)
            rows.append({
                "election_date": DATES.get(key, ""),
                "election_type": m["election"],
                "year": m["year"],
                "book": m["file"],
                "book_title": m["link_text"],
                "pages": pages,
                "text_pages": tp,  # pages with a text layer; 0 means a scanned book (blank and divider pages also count as no text)
                "race_results_races": counts["race_results_contests"].get(key, 0),
                "race_results_rows": counts["race_results"].get(key, 0),
                "ballot_measures": counts["ballot_measures_contests"].get(key, 0),
                "ballot_measures_rows": counts["ballot_measures"].get(key, 0),
                "judicial_retention_votes": counts["judicial_retention_contests"].get(key, 0),
                "judicial_retention_rows": counts["judicial_retention"].get(key, 0),
                "local_results_races": counts["local_results_contests"].get(key, 0),
                "local_results_rows": counts["local_results"].get(key, 0),
                "voter_registration_rows": counts["voter_registration"].get(key, 0),
                "voting_by_method_rows": counts["voting_by_method"].get(key, 0),
                "voting_by_party_rows": counts["voting_by_party"].get(key, 0),
                "source_url": m["source_url"],
                "sha256": m["sha256"],
            })
    # books that are archived but not converted have no election_date, so sort by year and type
    rows.sort(key=lambda r: (r["year"], ["primary", "special", "general"].index(r["election_type"])))
    with open(ROOT / "data" / "elections.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("wrote data/elections.csv", len(rows), "rows")


if __name__ == "__main__":
    main()
