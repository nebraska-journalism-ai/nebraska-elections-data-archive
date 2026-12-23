# ERRATA: `ballot_measures.csv` and `measures.csv`

Read this before using the dataset. It records the schema, what is covered, every judgment call and every known
problem in the source.

## What the dataset is

Votes by county on every **statewide ballot measure** in the Nebraska canvass books, 2000-2026: 62 measures
(34 constitutional amendments proposed by the Legislature, 25 initiatives, 3 referendums) in 18 of the 28 elections.
The other 10 books, all primaries (2002, 2004 and 2012 to 2026), have none.

`ballot_measures.csv` has one row per measure × jurisdiction × choice, 11,656 rows.

| column | meaning |
|---|---|
| `election_date`, `election_type` | as in the other datasets |
| `measure_id` | joins to `measures.csv`; for example `2024-11-05-initiative-434` |
| `measure_type` | `amendment`, `initiative` or `referendum` |
| `measure_number` | as printed: `1`, `3 Part A`, `434`. Text, not a number. Amendment numbers start again at 1 each election |
| `jurisdiction`, `jurisdiction_type` | county name (`county`), or `Statewide` (`state`), the printed total |
| `choice` | the column heading the book used (below) |
| `votes` | votes for that choice |

**Do not sum across `jurisdiction` without excluding `Statewide`.** There is no `Total` choice, because the books print none.

`measures.csv` has one row per measure: its name as printed, the wording, and where to find it.

| column | meaning |
|---|---|
| `measure_as_printed` | the title in the book |
| `wording` | the description the book prints, typos included |
| `wording_kind` | `full` (a sentence or question) or `short label` (a few words, all of 2006 and 2010). Blank where the book prints nothing: the 2000 primary amendment and Referendum 426 (2016) |
| `book`, `pdf_pages` | the file in `pdfs/` and the PDF page numbers |
| `read_from` | `text layer`, or `page image` for the five scanned books |

## Judgment calls

* **Choices are kept as printed**, not standardized. Most measures are `For` / `Against`. The two 2002 amendments are
  `Yes` / `No`. The three referendums are `Retain` / `Repeal`, where the question is whether to keep a law the
  Legislature already passed, so `Retain` does not mean the same as `For`.
* **There is no "passed" column.** A majority is not enough by itself: the Nebraska Constitution also requires the winning
  votes to be at least 35 percent of all votes cast in the election (Article III, section 4 for initiatives; Article XVI,
  section 1 for amendments). The books usually mark the choice with more votes (bold, or a check mark in later books) and do not say
  what took effect. In this file every choice that got more votes also cleared 35 percent of ballots cast.
* **The wording is the book's**, which may not be the exact text voters saw. In 2002 it is not: the state's
  [legal notice](https://sos.nebraska.gov/sites/default/files/doc/elections/2002/constitutional_amd_02.pdf) gives the
  ballot language for Amendment 1 as "A constitutional amendment to clarify English language requirements in schools."
* **The 2000 primary amendment** is headed "Special Election, May 9, 2000". It was held with the primary and is in the
  primary's book, so it is filed under the primary.
* **2006 Referendum 422:** the right half of the printed table is headed "For / Against", but the left half and the title
  say "Retain / Repeal". All counties are stored as `Retain` / `Repeal`.

## Problems in the source

Everything here is **kept as printed**. The printed statewide totals include these numbers.

| measure | county | problem |
|---|---|---|
| 2000 primary, Amendment 1 | Dixon | 418 For and 2,402 Against is 2,820 votes, but 1,529 ballots were cast. Dixon's votes in this book appear to be doubled (see `race_results.ERRATA.md`). Halved, they would be 209 and 1,201, and the statewide totals 68,025 and 225,561 |
| 2002 general, Amendment 2 | Hamilton | 2,995 Yes and 1,595 No is 4,590 votes, but 3,526 ballots were cast. The Yes number is probably wrong. 1,295 would fit the county's turnout, but that is a guess |
| 2016 general, Referendum 426 | Nuckolls | 860 Retain and 1,594 Repeal is 2,454 votes, but 2,236 ballots were cast. Which number is wrong is not known |
| 2000 primary, Amendment 1 | Fillmore | 245 For and 355 Against is 42 percent of ballots cast; statewide it was 91 percent. The Against number may be missing votes |
| 2000 general, Amendment 5 | Thayer | 1,082 For and 1,011 Against is 52 percent For. Statewide it was 78 percent, and the next lowest county was 68. The number of votes is normal for the county, and the row is close to Thayer's Amendment 4 row (1,069 and 1,017), so it may be an error in the book. The cause is not known |
| 2000 general, Amendments 2, 3 Part A and 3 Part C | Lincoln | exactly 7,928 Against on all three, with different For votes. It may be a copying error in the book |

Notes the books themselves make:

* **2002 general, Thurston County:** one precinct did not hand out the ballot with the amendments until about 3:30 p.m.,
  after about 142 people had voted.
* **2008 general, Sarpy County:** the ballot for Initiative 424 said "Yes" and "No" instead of "For" and "Against".

## How it was built

* **40 measures from text-layer books** were read by `extract_ballot_measures.py`, which finds each of the 93 county names
  followed by two numbers.
* **22 measures from scanned books** (2000 primary and general, 2002 general, 2006 primary and general) were transcribed
  by hand from the page images into `corrections/measures_<book>.csv`.
* The list of measures and its wording (`measures.csv`) is maintained by hand. The script reads it.

## Checks

The script writes nothing unless all of these pass:

1. Initiatives and referendums run from 415 to 442 with no gap. Amendments run from 1 in each election, but numbering
   cannot show a missing last amendment (see below).
2. Every measure has 93 counties and one printed total, and both columns add up to it. All 62 do.
3. No county has more votes than ballots cast (`voting_by_method.csv`), except the three listed above.

Also done once:

* **Completeness.** Every page of all 28 books, contents pages included, was searched for amendments, initiatives,
  referendums and For / Against tables (the scanned books through OCR). That search, not the numbering, is the evidence
  that no amendment is missing.
* **Odd splits.** Each county's share on each measure was compared with the other 92 counties. Fillmore, Thayer and
  Hamilton, listed above, were the clear outliers.

For the 22 transcribed measures (4,092 county numbers): the pages were read by OCR in 6 to 14 settings. 3,972
numbers were found on the right county's row in at least two. The other 120 were checked on enlarged images, and none
needed correcting.

**Outside sources** were checked for only a few statewide results, and all agree: 2000 Amendments 1 and 2, 2002
Amendment 1 and 2012 Amendment 4 (Ballotpedia); the margin and total votes on 2000 Initiative 415 and 2002 Amendment 2
(MultiState); and 2004 Initiative 417 (the Legislature's 2017 report on initiatives and referendums). No independent
county-level source has been checked.

## Not included

Local ballot measures (city, county, school district): the state's books do not report them. Judicial retention votes
are in the books but not yet in the archive.
