# Nebraska Elections Data Archive

Nebraska's Secretary of State publishes past election results as canvass-book PDFs: page after page of
display-formatted tables, some of them scans of paper. This project archives those PDFs and converts the
tables into **tidy, analysis-ready long CSVs**, one file per topic, with every election from 2000 to 2026
combined into each file. The county votes for President, Governor, U.S. Senate and U.S. House go back to 1916.

The archive covers who was registered, how people voted, which party's primary they voted in, and who
got how many votes in each county for statewide, federal and legislative races. It also has the county vote on
every statewide ballot measure, on whether to keep each judge in office, and for local boards such as community colleges and
natural resources districts.

## The datasets

| file | what it holds | elections | rows |
|---|---|---|---|
| [`data/voter_registration.csv`](data/voter_registration.csv) | Registered voters by county and party, plus number of precincts | 28 (14 primary, 14 general) + 1 special | 15,865 |
| [`data/voting_by_method.csv`](data/voting_by_method.csv) | Ballots cast by county and method (polling place, early/absentee, mail, provisional, military/overseas, new/former resident) | 28 + 1 special | 13,990 |
| [`data/voting_by_party.csv`](data/voting_by_party.csv) | Ballots cast in each primary, by county and party category | 14 (primaries only) | 8,366 |
| [`data/race_results.csv`](data/race_results.csv) | Votes by county and candidate for President, U.S. Senate and House, statewide offices, the Legislature, Regents and the State Board of Education. Before 2000, President, Governor, U.S. Senate and U.S. House only | 28 + 1 special + general elections back to 1916 (21 for President, 34 for Governor, 28 for U.S. Senate, 42 for U.S. House) | 114,242 |
| [`data/ballot_measures.csv`](data/ballot_measures.csv) | Votes by county on every statewide constitutional amendment, initiative and referendum: 62 measures | 18 (the other 10 had none) | 11,656 |
| [`data/judicial_retention.csv`](data/judicial_retention.csv) | Yes and No votes by county on keeping each judge in office: 624 retention votes, from the Supreme Court to county courts | 14 (generals only) | 15,352 |
| [`data/local_results.csv`](data/local_results.csv) | Votes by county and candidate for local boards: community colleges, natural resources districts, public power districts, Educational Service Units and others. 4,962 races | 28 | 32,477 |

Three lookup files sit beside them:

| file | what it holds |
|---|---|
| [`data/elections.csv`](data/elections.csv) | One row per canvass book: date, type, the PDF, its page count and how many pages have a text layer, how many rows each dataset holds for it, and the source URL and checksum. `election_date` is blank for the 42 older books that are archived but not converted. Built by `build_elections.py` |
| [`data/candidates.csv`](data/candidates.csv) | One row per candidate name in `race_results.csv`, with a `person_id` that groups spellings of the same person ("Dave Copple", "David Copple"). Three names were each used by two people, so join on the name and the year. Rows marked `needs_review` are guesses (none at present). Built by `build_candidates.py` |
| [`data/measures.csv`](data/measures.csv) | One row per ballot measure: type, number, the wording the book prints and its PDF pages. Join on `measure_id`. Maintained by hand |

Each dataset has an **ERRATA file next to it** (`data/<name>.ERRATA.md`). Read it before you analyze the
data. It records the schema, the method, every judgment call, every inconsistency in the source, and every
hand correction.

**Four things to know first.** School board, city and county races are not in the state's books, so they are not here. The
June 2022 special election (`election_type` `special`) covers one congressional district, not the state. And some votes appear to be doubled in the books themselves: every Dixon County vote in the 2000 primary, and Boyd
County's votes for the Lower Niobrara Natural Resources District in the 2002 general. The ERRATA files explain how to
correct for it. For President from 1968 to 1992, new residents' votes are a separate race (`voter_group` `New residents`), so sum both races to get a candidate's official vote.

### Shape of the data

The data is long: one row per election × jurisdiction × category. `Total` and `Statewide` are ordinary
values, so a filter is all it takes to pull them.

```
election_date,election_type,jurisdiction,jurisdiction_type,precincts,party,count
2000-05-09,primary,Statewide,state,1777,Republican,517347
2000-05-09,primary,Statewide,state,1777,Democratic,381155
```

Common columns:

| column | meaning |
|---|---|
| `election_date` | ISO date of the election |
| `election_type` | `primary`, `general` or `special` |
| `jurisdiction` | county name (93 counties), `Statewide`, or the district in the special election |
| `jurisdiction_type` | `county`, `state` or `district` |
| `party` / `method` | the category; the value `Total` is the printed total |
| `*_as_printed` | the heading the book used, so you can undo or refine my standardization |
| `count` | the number |

Race results add `race_id`, `office`, `district`, `candidate`, `party` and `votes`, with the race total as a
`Total` row (`jurisdiction_type == "race_total"`). Ballot measures use `measure_id`, `choice` (`For`/`Against`,
`Yes`/`No` or `Retain`/`Repeal`, as printed) and `votes`. Judicial retention uses `retention_id`, `court`, `district`, `judge`,
`choice` (`Yes`/`No`) and `votes`, with a `Total` row like race results. Local results follow race results and add `board`,
`vote_for` and `seats`. Per-dataset columns and caveats are in the ERRATA
files. The two rules that apply everywhere:

* **Don't sum across `party` or `method` without excluding `Total`.**
* **Don't sum across `jurisdiction` without excluding `Statewide` (or `Total`).**

### Examples

Statewide U.S. Senate results, 2026 general:

```python
import pandas as pd
rr = pd.read_csv("data/race_results.csv")
q = rr[(rr.election_date == "2026-11-03") & (rr.office == "U.S. Senate") & (rr.jurisdiction_type == "race_total")]
print(q[["term", "candidate", "party", "votes"]])
```

Total registered voters in Lancaster County, every general election:

```python
import pandas as pd
df = pd.read_csv("data/voter_registration.csv")
q = df[(df.jurisdiction == "Lancaster") & (df.party == "Total") & (df.election_type == "general")]
print(q[["election_date", "count"]])
```

## How reliable is it?

Every election is validated, and the checks are the reason to trust the data:

* All 93 counties are present.
* Each row's categories sum to its printed `Total`.
* County rows sum to the `Statewide` row for every category.
* No two counties have identical numbers (this catches OCR attaching one county's numbers to its neighbor).

Race results are additionally checked so that each candidate's county rows sum to the race total. Text-based
PDFs were parsed from their text layer. The **scanned books (2000 primary and general, 2002 general, 2006 primary and general)** were read with OCR.
A row was accepted from OCR only if its columns summed to the printed total and the county had a single
consistent reading. Every other row was **transcribed by hand from the page image** (the files in
[`corrections/`](corrections/) always override OCR).

Race results are also compared with [OpenElections](https://github.com/openelections/openelections-data-ne), which
collected Nebraska results separately from precinct and county data files. For the general elections from 2006 to 2020 and
the 2016 primary, 10,936 county votes agree. Seventeen don't, and in each the canvass book has our number. Run
`python3 check_openelections.py` after any change to the race results; it fails if anything new disagrees. The other
elections from 2000 on have no independent source to check against yet. The votes before 2000 were typed from page images. The presidential
votes were compared with Wikipedia's county tables, a weaker check that the ERRATA describes. The votes for Governor have almost no outside check by county, because
Wikipedia has a usable table only for 1978 and seven counties in 1970. For U.S. Senate it has one only for 1970, and all 93 counties agree. For U.S. House no county table was found.

Where the state's own tables disagree with themselves, the value is **kept as printed** and the
discrepancy is documented. There are three deliberate exceptions. A printed −258 early-voting count in Kimball
County (2006 general) is stored as 258 because the printed total and the statewide column both require it (see
[`data/voting_by_method.ERRATA.md`](data/voting_by_method.ERRATA.md)). A printed 39,978 for Jim Esch in Sarpy County
(2006 primary, U.S. House) is stored as 2,726, the sum of the two parts printed beside it. And John Y. McCollister's
554 in Platte County (1976, U.S. Senate) is stored as 5,554, with the statewide total raised to match, because a certification typed on the same page corrects both (see
[`data/race_results.ERRATA.md`](data/race_results.ERRATA.md)).

See [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) for the full approach.

## Repository layout

```
pdfs/                      the 113 source canvass books (general and primary, 1916-2026, and the 2022 special)
manifest.csv               source URL, file size and SHA-256 of every PDF
data/                      the tidy CSVs and their ERRATA files
  ocr_raw*/                cached OCR candidates for the scanned books
corrections/               hand transcriptions that override OCR
download_pdfs.py           fetches the PDFs from sos.nebraska.gov
extract_*.py               one extractor per topic; each rebuilds its CSV and prints validation
extract_special.py         reads the 2022 special election for three of the extractors
extract_older_books.py     reads the President, Governor, U.S. Senate and U.S. House transcriptions (before 2000) for extract_races.py
check_openelections.py     compares race_results.csv with OpenElections' Nebraska files
race_blocks.py, race_text_tables.py   table finders used by extract_races.py (grid lines; text positions)
ocr_*.py, build_scanned_* OCR passes and assembly for the scanned books
docs/METHODOLOGY.md        how extraction and validation work
```

## Reproducing

```bash
pip install -r requirements.txt
python3 download_pdfs.py                # only if you want to re-fetch the PDFs
python3 extract_voter_registration.py
python3 extract_voting_by_method.py
python3 extract_voting_by_party.py
python3 extract_races.py --write
python3 extract_ballot_measures.py      # needs pdftotext (poppler) and voting_by_method.csv
python3 extract_judicial_retention.py   # needs voting_by_method.csv
python3 extract_local.py                # needs voting_by_method.csv and elections.csv
python3 check_openelections.py          # compare race results with an independent source
```

Each extractor prints the validation results and rewrites its CSV. Re-running the OCR scripts also needs
`tesseract` and `pdftoppm` (poppler). It regenerates OCR candidates but not the hand corrections.

## Source

All PDFs come from the Nebraska Secretary of State's
[Previous Elections](https://sos.nebraska.gov/previous-elections) page. `manifest.csv` lists the exact URL
and checksum of each file. The 84 books from 1916 to 1998 come from two zip files on that page, so their URL is the zip's and `link_text`
says which file inside it. `download_pdfs.py` does not fetch them. Only their general-election tables for President, Governor, U.S. Senate and U.S. House have been converted. The Secretary of State's office is the authority on these numbers; this project
only restructures them. If you find an error, please open an issue with the election, county and page.

## License

* Code: [MIT](LICENSE).
* Data (`data/`, `corrections/`): [CC0](LICENSE-DATA.md), public domain.
* The source PDFs in `pdfs/` are public records published by the State of Nebraska and are not covered by
  either license.
