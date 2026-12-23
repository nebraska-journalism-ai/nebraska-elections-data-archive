# ERRATA: `judicial_retention.csv`

Read this before using the dataset. It records the schema, what is covered, every judgment call and every known
problem in the source.

## What the dataset is

Votes by county on whether to keep each Nebraska judge in office ("Shall Judge ... be retained in office?"): 624
retention votes in the 14 general elections from 2000 to 2026. No primary book has any.

| court | retention votes |
|---|---|
| Supreme Court | 28 |
| Court of Appeals | 25 |
| Workers' Compensation Court | 31 |
| District Court | 244 |
| County Court | 249 |
| Separate Juvenile Court | 47 |

One row per judge × jurisdiction × choice, 15,352 rows.

| column | meaning |
|---|---|
| `election_date`, `election_type` | as in the other datasets; always `general` |
| `retention_id` | one judge in one election, for example `2008-11-04-district-court-district-12-kristine-r-cecava` |
| `court` | one of the six names above |
| `court_as_printed` | the book's heading, which varies from year to year |
| `district` | `District 1` to `District 12`, or the county for a Separate Juvenile Court. Blank for the Chief Justice and the Workers' Compensation Court, which are voted on statewide |
| `judge`, `judge_as_printed` | the name without and with titles such as "Judge" |
| `jurisdiction`, `jurisdiction_type` | county name (`county`), or `Total` (`race_total`) |
| `choice` | `Yes` (keep the judge) or `No` |
| `votes` | votes for that choice |
| `total_derived` | `True` on a `Total` row the book does not print. All are judges voted on in a single county, so the total is that county's number |
| `not_on_ballot` | `True` where a county left the judge off its ballot by mistake (below). `votes` is 0 |

**Do not sum across `jurisdiction` without excluding `Total`.**

A judge stays in office if more than half of the votes on the question are Yes. The 35 percent rule for ballot measures
does not apply. In this file one judge got more No than Yes votes: District Judge Kristine R. Cecava, District 12, in 2008
(16,003 to 16,945).

## Judgment calls

* **Names are not merged across years.** The same judge can be spelled differently from book to book: "Matt Samuelson" and
  "Charles M. Samuelson", "J. Michael Fitzgerald" and "James Michael Fitzgerald", "Laureen Van Norman" and "Laureen K. Van
  Norman". Check spellings before you follow a judge over time.
* **Judges change courts.** William B. Cassel, for example, is on the District Court in 2002, the Court of Appeals in 2008
  and the Supreme Court from 2016.
* **The Chief Justice** is filed under `Supreme Court` with a blank `district`.
* **Districts change.** Counties have moved between judicial districts over the years, so `District 1` in 2000 is not the
  same area as `District 1` in 2026.
* **Supreme Court and Court of Appeals districts can split a county.** Cass is in Districts 1 and 4 in
  2000. Douglas is in Districts 2 and 4 in every map from 2002, and also partly in District 3 in 2016 and 2022. Sarpy is in
  Districts 3 and 4 in 2016 and 2022. There, a judge's votes in a county are from part of the county, so do not divide them by
  the county's ballots cast. The other courts' districts are whole counties.
* **2004, Judge Kurt T. Rager (County Court)** is printed under "District Five". The seven counties in the table are
  District 6's, and the 2010 book lists Rager in District 6, so the row is stored as `District 6`. This is the only
  value in the file that differs from the book.

## Counties that left a judge off the ballot

The books print 0 and 0 for these, and they are in the file with `not_on_ballot = True`. The explanations are on the
books' "Reported Problems" pages.

| election | judge | counties |
|---|---|---|
| 2004 | Daniel J. Beckwith, County Court District 6 | Cedar and Thurston |
| 2004 | August F. Schuman, County Court District 8 | Wheeler |
| 2006 | Kent E. Florom, County Court District 11 | Dawson and Furnas |

Two related problems did not leave a gap in the numbers:

* **2012, Keya Paha County:** Judge Alan Brodbeck was left off the first early-voting ballots. Supplemental ballots were
  mailed to early voters and used at the polls. Brodbeck's 289 votes there are fewer than other judges got.
* **2002, Thurston County:** one precinct did not hand out the ballot with the judges until about 3:30 p.m., after about
  142 people had voted.

## Problems in the source

Everything here is **kept as printed**.

| election | judge | problem |
|---|---|---|
| 2012 | Kenneth C. Stephan, Supreme Court District 1 | The counties add up to 77,330 Yes (Lancaster 73,075 and Seward 4,255). The printed total is 77,290. Which number is wrong is not known. The `Total` row has the printed number |
| 2012 | James Michael Fitzgerald, Workers' Compensation Court | McPherson County is printed as 1,118 Yes and 83 No, but only 295 ballots were cast there. The Yes number should almost certainly be **118**: with it, the counties add up to the printed total of 441,200 exactly |
| 2006 | James Michael Fitzgerald and Alan L. Brodbeck | Keya Paha County shows 277 to 9 and 293 to 10, about 97 percent Yes. In every other election the typical judge got between 61 and 78 percent there. The printed totals include these numbers |
| 2008 | Mary C. Gilbride, District Court District 5 | Nance County shows 593 Yes and 593 No. Other judges there got about 660 and 460, so one number may be a copying error. The printed total includes both |
| 2004 | Michael P. Cavel, Workers' Compensation Court | Deuel County shows 409 Yes and 377 No, 52 percent. The typical judge got 72 percent there. The cause is not known |

## How it was built

* **503 judges in the 11 text-layer books** were read by `extract_judicial_retention.py` from the position of each word on
  the page. It stops if a number on a retention page is not used.
* **121 judges in the three scanned books** (2000, 2002, 2006) were transcribed by hand from the page images into
  `corrections/retention_<year>.csv`.

## Checks

The script writes nothing unless all of these pass:

1. Every multi-county table adds up to its printed total in both columns, except the two 2012 tables above.
2. No county has more votes on a judge than ballots cast (`voting_by_method.csv`), except McPherson in 2012.
3. A county has no votes only where the list above says the judge was left off the ballot.
4. In each election, all judges in the same District, County or Juvenile Court district have the same counties, and no
   county is in two districts. Workers' Compensation judges have all 93 counties. This catches a judge read under the
   wrong heading.

Single-county tables have no printed total to check against, so all 132 depend on reading the right number for the right
name. Also done once:

* **Completeness.** The pages to read came from each book's table of contents and the start of the next section. The
  script stops on any number on those pages it cannot assign to a judge. No judge's six-year cycle skips an election (see
  "Across years"). A judge who appears only once and was missed would not show up in that check.
* **Text-layer books:** 455 of the 503 judges were matched to their own numbers by a second reading of the PDF text in a
  different order. The other 48, all in 2008, 2010 and 2012, were not matched, because on those pages the text order
  separates names from numbers. Pages with these judges were looked at as images.
* **Scanned books:** OCR in six settings found 1,714 of the 2,438 transcribed numbers on the right page at least twice.
  It reads the 2000 book poorly. The other 724 rest on the column totals, or for single-county tables on a second look at
  the page image.
* **Across years:** every judge whose name is spelled the same way in more than one election is on the same court and in the same
  district each time, apart from six who changed courts. This was checked again by
  surname, court and district, to allow for spelling changes: repeat votes are always six years apart, with no gap that would
  suggest a missing table. One pair does not fit, George Thompson (2004) and George A. Thompson (2020 and 2026), both District
  Court District 2. They may be two people.
* **Odd splits:** each county's Yes share for each judge was compared with other judges on the same ballot. The oddest
  results are in the table above, or were large local swings for or against one judge.
* **Outside sources:** Cecava's defeat is reported elsewhere with the same result, 52 percent No
  ([Wikipedia](https://en.wikipedia.org/wiki/Kristine_Cecava)), and the 48 judges here for 2026 match the number in
  [news coverage](https://www.wowt.com/2026/09/16/48-nebraska-judges-face-an-up-or-down-vote-stay-office-after-2026/).
  No independent county-level source has been checked.
