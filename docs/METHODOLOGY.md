# Methodology

How the canvass-book PDFs became tidy CSVs. For the specifics and caveats of each dataset, see its
`data/*.ERRATA.md`.

## Principles

* **Tidy, not display.** The books are laid out for printing: wide tables, parties or methods as columns,
  totals as the last column or row. The CSVs have one row per election × jurisdiction × category, and
  `Total` / `Statewide` are ordinary values.
* **Topic by topic, not year by year.** The layout of a table changes from year to year, but what it
  measures does not. Each topic is extracted across all years into one file.
* **Keep what was printed.** Category names are standardized (for example "Absentee" and "Early Voting"
  become `Early/Absentee`), but the original heading is kept in a `*_as_printed` column. Where the source
  contradicts itself, the printed value is kept and the contradiction is documented.
* **Every dataset ships with an ERRATA file.**

## Text-layer PDFs

The extractors use `pdfplumber` word positions rather than table detection:

1. Group words into lines by vertical center.
2. Treat a line as a data row if it starts with a county name followed by numbers.
3. Locate columns from header-word x-positions.
4. Assign each row's numbers to columns. Blank cells (such as "All Mail Precincts" for counties without
   any) are resolved by an order-preserving assignment, constrained so the row sums to its printed total.
   Continuation pages without headers reuse the positions from pages that have them.
5. Merge digits the PDF splits apart ("1", "4" → 14) and fix the letter O printed for zero.

## Race results

Races are the hardest topic: a page holds up to a dozen small tables, laid out in two columns, with candidate
names wrapped over several lines above each. The extractor (`extract_races.py`) works in layers:

1. **Tables from grid lines** (`race_blocks.py`). In 2010 and later each table is drawn with thin rectangles.
   Connected groups of them are the tables and their vertical lines are the column edges. Header words and
   numbers are assigned to columns by those edges, which is more reliable than text position (names are
   centred over a column, numbers right-aligned).
2. **Tables from text positions** (`race_text_tables.py`) for pages with no grid. Header names are cut into
   one group per column by a small dynamic program that matches each group to the column's centre or right
   edge.
3. **Races from tables.** A table without candidate headings continues the previous table; so does one with the
   same candidates and no new district label; a table with the same counties but different candidates adds
   columns to the same race.
4. **Office, district, term** come from the title lines above each table (first the table's half of the page,
   then the full-width lines).
5. **Validation:** county rows must sum to the race Total for every candidate, with one Total per candidate and
   no duplicate counties. The CSV is only written for elections that pass.

**Scanned books** (race results) add an OCR layer: `ocr_race_pages.py` turns each page into word boxes,
`ocr_pages.py` cleans digits and county names and hands them to the same parser, further OCR readings of the same
pages (`make_variants.sh`) and per-cell high-resolution re-reads (`cell_ocr.py`) repair cells until each column adds
up to its printed Total, and pages the parser cannot structure are transcribed by hand
(`corrections/races_<book>.txt`) and checked the same way. `review_races.py` lists what still fails. The 2006 primary
was transcribed whole, then every number was compared with eight OCR readings: two independent readings that agree are
better evidence than column sums alone, which miss errors that cancel out.

The 2002 general was done the same way. Its shaded rows defeat OCR, so the shading and rule lines were removed first, both
for reading by eye and for the OCR comparison.

The 2000 primary and general were done the same way. Comparing the primary's votes with ballots cast showed that Dixon County is doubled in the
book, an error that column sums cannot show because the printed totals include it.

**Independent check.** `check_openelections.py` compares the finished file with OpenElections' Nebraska results.

Because some layouts need page-specific handling, the CSV is written only if every election passes. All 28
do, apart from the source errors listed in the ERRATA.

## Ballot measures

`extract_ballot_measures.py` works from a hand-maintained list of measures (`data/measures.csv`), built by searching
every page of all 28 books. A missing initiative or referendum would also show as a gap in the numbering. Every table has
the same two columns, so it only needs to find the 93 county names, each followed by two numbers. Measures in the scanned
books were transcribed by hand and compared with OCR. The CSV is written only if every column adds up to its printed total
and no county has more votes than ballots cast, apart from the three errors in the books listed in the ERRATA.

## Judicial retention

Every retention table is a judge's name over county, Yes and No columns, but the tables are packed several to a page in
one or two columns and run on from page to page. `extract_judicial_retention.py` reads each page by word position in the
order that book uses, and carries the court, district and judge forward until a new heading appears. Column sums cannot
show that a judge was filed under the wrong heading, so the script also checks that all judges in one trial-court district
have the same counties. The scanned books were transcribed by hand. As with ballot measures, nothing is written if a total
or the ballots-cast check fails, apart from the errors in the 2012 book listed in the ERRATA.

## Local boards

`extract_local.py` reads the 23 books with a text layer. A county name followed by numbers is a row, and rows stacked in one
place are a table. The box above the rows gives the candidates, the label above it gives the seat, and the heading above that
gives the board. The 2016 and 2018 generals run down the left column of a page and then the right; the other books are read
across. In the 2022 general the winners' check marks are drawn shapes, not characters, and are read from their position.

The five scanned books are transcribed in `corrections/local_<book>.txt`, table by table, and go through the same checks. Many
of their races are in one county and have no printed total, so every number was also compared with several OCR readings of the
page, and the 2006 general with OpenElections.

Totals cannot catch a table filed under the wrong seat, so seats are also compared across years, with the primary, and with
the number of check marks. The ERRATA lists every check.

## The special election

The June 2022 special election in Congressional District 1 has a book of its own with three small tables. `extract_special.py` reads
them with `pdftotext`, checks them, and hands the rows to the registration, voting-by-method and race extractors.

## President, Governor, U.S. Senate and U.S. House before 2000

The books before 2000 are images, many with worn or blotted type, and OCR misread too much of them. The tables for President, Governor, U.S. Senate and U.S. House were typed by eye from
enlarged page images into `corrections/president_<year>.txt`, `corrections/governor_<year>.txt`, `corrections/senate_<contest>.txt` and `corrections/house_<contest>.txt`. `extract_older_books.py` checks that all 93 counties are there (for U.S. House, once across the districts of a year) and that every column adds up to its printed
total, then hands the rows to `extract_races.py`. The presidential county votes were also compared with the tables in Wikipedia's articles, which led to 31 cells
being re-read. For Governor, Wikipedia has a usable county table only for 1978 (and seven counties in 1970), for U.S. Senate only for 1970, and for U.S. House none was found, so columns that did not add up were read a second time at 600 dpi, and
counties were compared with other races in the same book (for Governor, also with neighboring elections) and with the printed total vote where there is one. Digits on the smudged 1988 Senate and House pages were also compared by shape with a clearer page of the same book. The ERRATA lists every cell that changed and every column that still does not add up.

## Scanned PDFs

The 2000 primary and general, 2002 general, and 2006 primary and general books are images. For each:

1. Render the page at several resolutions (120, 150, 200 and 300 dpi) and OCR it with `tesseract`, as whole
   pages and as individual row bands.
2. Keep every distinct reading as a candidate row (`data/ocr_raw*/`).
3. Accept a candidate only if its columns sum exactly to the printed total *and* the county has one
   consistent candidate.
4. Transcribe every remaining county by hand from the page image into `corrections/`. A correction always
   overrides OCR.

OCR sometimes attaches one county's numbers to a neighboring county's name. The duplicate-row check below
exists because that happened and was caught.

## Validation

Run on every election, and failing any of them fails the build:

* 93 counties.
* Each row's categories sum to its printed `Total`.
* County rows sum to the `Statewide` row for each category.
* No two counties (with a total over 500) have identical numbers.

Precinct counts are also summed against the statewide figure, but a mismatch there is a warning, because
the source itself disagrees in places.

Known source inconsistencies are listed in the extractor (`KNOWN_SOURCE_ISSUES`) and in the ERRATA. They are
reported as warnings, not failures, and the values are kept as printed.

## Limits

* A scanned-book row accepted from OCR could in principle hold an error that is offset elsewhere in the
  row. The county-to-statewide check makes this unlikely, but accepted rows were not each re-read against
  the image. Hand-transcribed rows were each checked against their printed total.
* Blank cells on headerless continuation pages (2014 and 2016, voting by method) are placed by inference.
  The total check cannot distinguish placements.
* Category standardization is a judgment. The books do not define their terms.
