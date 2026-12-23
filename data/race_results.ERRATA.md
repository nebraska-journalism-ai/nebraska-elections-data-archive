# ERRATA: `race_results.csv`

Read this before using the dataset. It records the schema, what is and is not covered, every judgment call
and every known limitation. **All 28 regular elections from 2000 to 2026, and the 2022 special election, are included, but only for statewide,
federal and legislative offices. Before 2000, only the general-election votes for President (1916-1996), Governor (1916-1998), U.S. Senate (1916-1996) and U.S. House (1916-1998) are included.** The coverage section says exactly which, and why.

## What the dataset is

County-level results for each race, from the "Federal Offices" and "State Offices" sections of the Secretary
of State canvass books (archived in `pdfs/`). The books print each race as a wide table with candidates as
column headings; this file has one row per election × race × jurisdiction × candidate. 114,242 rows,
1,624 races.

| column | meaning |
|---|---|
| `election_date`, `election_type` | as in the other datasets (`primary`, `general` or `special`) |
| `race_id` | stable identifier for one race: date, office, district, term, party ballot, voter group, recount flag |
| `office` | standardized office (list below) |
| `office_level` | `federal`, `state` or `legislative` |
| `office_as_printed` | the title line the book used |
| `district` | `District 3`, or empty for statewide offices. Words and leading zeros are normalized ("District Three", "District 03" → `District 3`). For `President`, a district value means the by-congressional-district tabulation |
| `district_inferred` | `True` where the book prints no district label for a U.S. House race and I assigned the one congressional district whose counties (taken from the labelled House races in the same book) contain all of the race's counties. This affects the 2002 and 2004 primaries and some Democratic and Libertarian House primaries in 2018-2024. Treat these districts as inferred, not printed |
| `term` | Before 2000, empty except in some U.S. Senate and U.S. House contests (see those sections). `Two Year Term`, `Four Year Term`, `Six Year Term`, `Remainder of Term` (the 2022 special), or empty when the book doesn't say |
| `primary_ballot` | for primaries, the party whose nomination the race decides (`Republican`, `Democratic`, `Libertarian`, `Nonpartisan`); empty in general elections |
| `voter_group` | `New residents` for President in 1968-1992 (see "President, 1916-1996"). Otherwise only in the 2000, 2002, 2004, 2008 and 2012 primaries, which print each partisan race once for registered party voters and again for nonpartisans who took that party's ballot (in 2000, 2002 and 2008 only U.S. Senate and U.S. House are printed this way; the state offices print one table per party ballot and have no `voter_group`): `Republican voters`, `Democratic voters`, `Libertarian voters`, `Green voters`, `Nebraska Party voters`, `Natural Law voters`, `Nonpartisan voters (Republican ballot)`, and so on. **These are separate tables of the same race; a candidate's full vote is the sum of the two groups** (the book prints no combined county table). Empty everywhere else |
| `is_recount` | `True` for the separate recount table some books print (2022 primary Legislative District 18). Recounts are separate races in this file; don't add them to the original |
| `jurisdiction` | county name, or `Total` for the race total |
| `jurisdiction_type` | `county` or `race_total` |
| `partial_county_precincts` | when a county is split between districts the book writes "Sarpy (57 precincts)"; this is that number |
| `candidate` | candidate name as printed, with the party label and the winner mark removed. Presidential tickets are one candidate ("Donald J. Trump & JD Vance"). For 1916-1996 it is the presidential nominee alone |
| `party` | the candidate's party as printed (`Republican`, `Democratic`, `Libertarian`, `By Petition`, ...); empty for nonpartisan offices (Legislature, Regents, State Board of Education) and write-ins. **In primaries, where the book prints no per-candidate party, it is set to the `primary_ballot`**. Filled in by me for some elections before 2000 |
| `candidate_as_printed` | the heading text for that column, kept so you can re-derive the above |
| `is_write_in` | `True` for "Write-In Scatterings" rows. These are the sum of all write-in votes, not a person |
| `winner` | `True`/`False` only in the 2022, 2024 and 2026 generals, the 2026 primary, President in 1972-1992, Governor in 1974-1994, U.S. Senate in 1972-1994 and U.S. House in 1972-1994, the books that mark winners (a check mark; in a primary it marks every candidate who advances). **Empty in every other election; empty means unknown, not "lost"**. The 2022 general was empty in this file until December 2026, because that book draws its marks as shapes instead of typing them |
| `votes` | votes |
| `ocr_derived` | `True` for a cell in a scanned book whose value was not the main OCR reading: it was repaired from another OCR reading or a high-resolution re-read of that one cell, or solved as the one unknown in a column whose Total is known. In every case the column then adds up to the printed Total. 17 cells in the 2006 general |
| `total_derived` | `True` for 434 rows where the book prints no Total row (see below) |

**`Total` is a row, not a column.** To get a race result, filter `jurisdiction_type == "race_total"`. Never
sum across `jurisdiction` without excluding `Total`, and never sum across `candidate` rows of different
`race_id`.

## Offices included

`President`, `U.S. Senate`, `U.S. House`, `Governor`, `Lieutenant Governor`, `Secretary of State`, `Auditor of
Public Accounts`, `State Treasurer`, `Attorney General`, `Public Service Commissioner`, `Legislature`,
`State Board of Education`, `University Regents`. (Governor and Lieutenant Governor are one ticket in the
books, so there are no `Lieutenant Governor` rows.)

**Not included:** local boards such as community colleges, Educational Service Units, natural resources districts and public
power districts (in `local_results.csv`), school boards (not in the books), judicial retention (in `judicial_retention.csv`) and
ballot measures (statewide measures are in `ballot_measures.csv`). Races for the
rest of a term that were held with a regular election, such as the 2024 U.S. Senate race with `term` `Two Year Term`, are
under that election.

## Coverage

Included (every check passes, apart from the source issues listed below):

The primary and general election of every even year from 2000 to 2026: 28 elections. Also one special election, and from the older books only four offices:
President in the 21 presidential general elections from 1916 to 1996, Governor in the 34 elections for that office from 1916 to 1998, U.S. Senate in 32 contests
at 28 general elections from 1916 to 1996, and U.S. House in 172 contests at the 42 general elections from 1916 to 1998.

### The special election of June 28, 2022

Congressional District 1 elected someone to finish Jeff Fortenberry's term. It is the only special election with its own results
on the Secretary of State's Previous Elections page, which was checked in December 2026. The rows have `election_type` `special`.

* **Don't mix it up with November.** Mike Flood and Patty Pansing Brooks ran against each other twice in 2022, in June and in November.
* **`party` is not printed in this book.** It is filled in from the 2022 general book, which lists the same two candidates.
* **`winner` is empty.** The book shows Flood's column in bold type, which this dataset does not capture.
* **Lines.** The race used the district lines drawn in 2021, not the ones Fortenberry was elected under. Polk and Sarpy counties are split,
  and only 3 and 57 of their precincts are in the district (`partial_county_precincts`).
* **Checks.** All columns add up to the printed totals, and no county has more votes than ballots. The 268 ballots with no vote for
  either candidate (116,068 cast, 115,800 votes) are not explained in the book, which reports no write-ins. OpenElections has no file for this
  election, so there is no independent check.
* **Not included:** the book's list of special congressional elections since 1889, which has only total votes.

## President, 1916-1996

The county vote for President in the 21 presidential general elections from 1916 to 1996. **President, Governor, U.S. Senate and U.S. House (next three sections) are the only offices converted
from the books before 2000.** All 84 older books (every primary and general from 1916 to 1998) are in `pdfs/`, but their other
races, their primaries and their other tables are not in any dataset yet.

**From 1968 to 1992, add two races together.** Those books count people who had just moved to Nebraska and could vote only for
President apart from everyone else. Their votes are a separate race here, with `voter_group` `New residents` and a `race_id` ending in
`-new-residents`. A candidate's official vote is the sum of the two. In 1980 Ronald Reagan has 419,214 + 723 = 419,937. To get
full totals, filter on `office == "President"` and the date and sum by candidate, not on one `race_id`. The books for 1980, 1984 and 1988 list only the
counties that had such voters, so a county missing from that race had none. Books before 1968 and the 1996 book have no such table.

**How the numbers were read.** The books are images, and OCR was not reliable on them. Every county figure was typed by eye from
enlarged page images into `corrections/president_<year>.txt`, which `extract_older_books.py` checks and adds to this file. `ocr_derived` is `False`.

**Checks.**

* All 93 counties are present in every election, and every column adds up to its printed total except three that the book itself has
  wrong (1936 Roosevelt and Landon, 1976 Carter; see "Source inconsistencies"). For 1976 someone wrote the correct sum on the page by hand.
* The county votes were compared with the county tables in Wikipedia's articles on each election in Nebraska. Of 6,212 county votes that could
  be compared, 6,135 agree. Another 391 could not be compared, because the script could not read those rows. The 77 differences are in
  1924, 1928, 1948, 1960, 1968, 1976, 1984, 1988, 1992 and 1996. Most are minor candidates whose votes sit in each other's columns there. In 1976 the article puts
  the new residents of Gage County (6 for Carter, 7 for Ford) in Furnas and Adams County's 10 for Carter in Garden; the book page has them in Gage and Adams. In every
  case the column here adds up to the book's total (or, for Carter in 1976, to the handwritten one). The larger ones: Coolidge in Perkins 1924 (836 here, 896 there), Hoover in Gosper 1928 (975, 875), Truman in
  Sheridan 1948 (1,181, 1,811), Nixon in Cheyenne 1960 (3,814, 2,814), Wallace in Morrill 1968 (285, 212).
* This is weaker evidence than the OpenElections check on later elections. Some of those articles cite the same canvass books, and a public table helped settle the cells below.

**Cells settled with outside help.** I first misread these 31 cells. The column total showed that something was off, the public table showed where to look,
and I then re-read the cell on an enlarged image. For these cells the agreement above is not independent. Many are faint, broken or blotted in print:

| election | cells |
|---|---|
| 1916 | Hanly: Wheeler 2 |
| 1920 | Harding: Greeley 1,345, Johnson 2,416, Thayer 3,456. Cox: Fillmore 1,549, Gage 2,477 |
| 1928 | Hoover: Richardson 5,833, Valley 2,768, Webster 2,924. Thomas: Chase 23, Valley 23 |
| 1936 | Roosevelt: Hayes 818 |
| 1960 | Kennedy: Cuming 1,879. Nixon: Dawes 3,106, Gosper 854, Pierce 2,963 |
| 1972 | McGovern: Knox 1,289. Nixon: Rock 937 |
| 1976 | Carter: Stanton 763. Ford: Cuming 3,298. Maddox: Madison 50, Morrill 16 |
| 1988 | Bush: Cass 4,658, Nuckolls 1,750. Dukakis: Burt 1,458, Cedar 1,759, Nemaha 1,457, Rock 198, Scotts Bluff 4,454. Fulani: Lancaster 250, Webster 8 |

The least certain are Nixon in Rock County in 1972 (most of the number is worn away; 937 is what the total requires), Cox in Fillmore County in 1920 (the last
digit is nearly gone) and Harding in Gage County in 1920
(6,059; the digits could pass for 6,079, and the total requires 6,059). The printed new-resident total for Fulani in 1988 is a blot that I read as 3, the sum of the counties.

**1916 is a vote for electors.** The book does not name the presidential candidates. It prints a vote for each elector, and electors of one party
differ by a few votes. The figure used is the elector with the most votes statewide on each ticket, named in `candidate_as_printed` (Otto J. Baumann for Wilson).
`candidate` is the nominee, which I filled in. The Progressive ticket lists one elector, Florence Armstrong, and no nominee, so the elector is
the `candidate`. Don't read those 624 votes as votes for a person running for President. The book heads the two main tickets
"Democrat and Peoples Independent" and "Republican and Progressive"; `party` has the first party of each.

**Names and parties.**

* `candidate` is the presidential nominee's usual name. The books shorten some (1920 prints only surnames). The ticket is in `candidate_as_printed` for most years. For 1948, 1952 and
  1956, which print a second column for the running mate with the same numbers, and for 1996, it has only the nominee.
* `party` is not printed for 1920, 1944, 1948, 1972, 1976 and 1996. I filled it in from the party that nominated each candidate. Elsewhere it is the book's label, spelled out ("Dem." is `Democratic`).
  La Follette (1924) is printed "LaF. Ind." and is `Independent` here.
* George Bush (1988, 1992) and George W. Bush are different people, and both names are as printed.

**Winner.** The 1972, 1976, 1980, 1984, 1988 and 1992 books mark the winner with asterisks, so `winner` is filled in for those. It is
empty for the others and for all new-resident races.

**Scattering.** 1920 prints write-ins as a county column (90 votes, `is_write_in` `True`). Four books only mention a statewide number, which is not in the data: 4 in 1924,
6 in 1928, 2 in 1932 and 1 in 1948. The 1916 book has scattered votes for individual electors, also left out.

## Governor, 1916-1998

The county vote for Governor in all 34 general elections from 1916 to 1998, typed by eye from enlarged page images into
`corrections/governor_<year>.txt`. The election was every two years through 1964. The 1966 election was the first for a four-year term.
The tables print no term, so `term` is empty. `ocr_derived` is `False` for all of these rows.

**Checks.**

* All 93 counties are present in every election. Every column adds up to its printed total in 26 of the 34 elections. In the other
  eight, ten candidates' columns do not (see "Source inconsistencies"). Those columns were read a second time at higher magnification.
* The columns that do not add up fall into two groups. In 1918, 1936, 1948 and 1950 the type is legible, and I cannot say whether the book's total or one of its
  county figures is wrong. In 1918 McKelvie's counties add up to exactly 300 more than his total. Butler (1,552) and Lancaster (6,767) are the likely spots: both are clear in print, but both
  counties show more votes than their printed total vote, and either would fit it with 300 fewer. In 1920, 1962, 1964 and 1986 some digits in the column are broken or worn, so **a county figure here may be a misreading**. The gaps are 53 and 5
  votes in 1920, 5 and 16 in 1962, 20 in 1964 and 5 in 1986.
* **There is almost no independent check by county.** Wikipedia's articles have a usable county table for only two of these elections. For 1978, 79 counties
  could be compared and all 158 votes agree. For 1970 only seven counties are filled in, and they agree. No other county figures were checked against an outside source.
* Every candidate's statewide total and party agrees with those articles, which call most petition candidates independents. That excludes J. N. Norton's one vote in 1922, which they fold into other write-ins. That shows the
  totals were read correctly, but little more, because at least some of the articles cite these same canvass books.
* A total cannot reveal two counties' rows being swapped, or two errors that cancel out. To look for those, each county was compared with the elections before and after,
  and, for 1916-1964, with its vote for President in the same book. Rows that stood out in the comparison with President were checked on the page. Most of those that stood out from neighboring elections were
  checked against the county's printed total vote or explained by a candidate's home county, and the rest on the page.
* In 21 elections the book also prints a total vote for each county, which is not in the data. In 45 county rows the votes for Governor are higher than that number, as printed. The largest gaps are Custer in 1958
  (6,223 votes, 4,826 printed), Polk in 1942 (3,164, 2,229), Merrick in 1956 (4,504, 4,028) and Nemaha in 1932 (5,656, 5,306). Eleven of the 45 are in 1918. The book does not explain them.

**Cells changed after the first reading.** In the "solved" group a digit is broken or overprinted, and it was chosen with
help from another number, so those are the weakest cells here.

| group | cells |
|---|---|
| read again on an enlarged image | 1918 McKelvie: Antelope 1,636, Boone 1,663. 1922 Randall: Platte 1,608. 1926 McMullen: Holt 2,855. 1928 Haffner: Nuckolls 19. 1938 Warner: Garfield 724. 1958 Brooks: Dixon 1,618. 1962 Seaton: Dundy 758, Pierce 1,580, Richardson 2,793. 1986 Orr: Kimball 1,213 |
| solved with help from another number | 1946 Sorrell: Richardson 1,898 (column total). 1958 Brooks: Red Willow 1,866 (column total). 1960 Cooper: Thurston 1,268 (column total). 1920 Wray: Boyd 457 (only the right edge of the 4 is left; 157 would leave the county 375 votes short of the 2,217 ballots listed in the 1922 book). 1986 Boosalis: Pawnee 859 (first read as 659, but that would give Pawnee fewer votes for Governor than for Secretary of State, while most counties have about 6% more). 1964 scattering: Douglas 8 (an 8 and a 9 are printed over each other; column total) |
| pointed out by Wikipedia's county table, then confirmed on the page | 1978 Thone: Boyd 834 |

**Cells that remain doubtful.**

* 1962 Seaton, Phelps 1,866: the third digit is broken. It was first read as 1,836, and 1,866 leaves only 2 of the county's 3,912 voters without a vote for Governor.
* 1962 Seaton, Banner 232: most of the last digit is missing. It could be 231 or 233.
* 1964 Morrison, Dixon 1,967: it could be 1,987, which would make the column add up. It was left as read, because the digit does not clearly show an 8.
* 1986 Boosalis, Sheridan 609: it could be 605.
* 1918 McKelvie, Stanton 829: the first digit is worn and could pass for a 6, but 629 would leave the county 229 votes short of its printed total vote of 1,490.

**Names and parties.**

* `party` is not printed for 1920, 1944, 1946, 1948, 1950, 1952, 1954, 1958, 1960, 1962, 1964, 1966 and 1998, or for the two major-party candidates in 1956. I filled it in from
  the party that nominated each candidate. Arthur G. Wray (1920) is `Independent`, following Wikipedia.
* The 1916 book heads the two main candidates "D. & P. I." and "Rep. & Prog."; `party` has the first of each.
* From 1974 on, Governor and Lieutenant Governor were elected together, and `candidate` has both names ("Kay A. Orr & Bill Nichol"). Before that the lieutenant governor was a separate race, which is not in this file.
* Charles W. Bryan ran as a Democrat in 1922, 1926, 1928, 1930, 1932 and 1942 and by petition in 1938. Ernest W. Chambers (1974) and Ernie Chambers (1994) are the same person. The 1974 book lists
  him as "By Petition"; Wikipedia calls him a write-in candidate.

**Winner.** The 1974, 1978, 1982, 1986, 1990 and 1994 books mark the winner with asterisks, so `winner` is filled in for those. It is empty for the others. In 1998 the winner's total is in bold type, which this dataset does not capture.

**Write-ins.**

* A "Scattering" or "Write in" column is a `Write-in` row (`is_write_in` `True`).
* People named in a write-in column have a row of their own with `is_write_in` `False`, as elsewhere in this file: J. N. Norton in 1922 (one vote, in Box Butte County, with no party printed), Mort and Jacqueline Sullivan in 1990 and Ernie Chambers in 1994.
* The 1994 book has three write-in columns with no names, under one heading. They are added together here. Their totals are 2,262, 2,976 and 313. The county figures for each are in
  `corrections/governor_1994.txt`.
* Votes printed only as a statewide number are not in the data: 3 scattered votes in 1916, 1 for James Dahlman in 1922, 3 scattered in 1930, 7 in 1934 and 19 in 1948.

## U.S. Senate, 1916-1996

The county vote for U.S. Senate in all 32 contests held at the general elections from 1916 to 1996, typed by eye from enlarged page images into
`corrections/senate_<contest>.txt`. Twenty-eight are regular contests and four filled the rest of someone's term, on the same day as a regular one:
one in 1934, one in 1952 and two in 1954. `ocr_derived` is `False` for all of these rows. The 1998 book has no Senate race.

**Several contests on one day.** In 1934, 1952 and 1954, filter on `race_id` or `term`, not only on the date.

| election | `term` | as printed |
|---|---|---|
| 1934, 1952, 1954 | `Full Term` | (Full Term) |
| 1934 | `To Fill Vacancy` | To Fill Vacancy |
| 1952 | `Two Year Term` | (Two-Year Term) To Fill Vacancy |
| 1954 | `Short Term Expiring January 1955` | (Short Term, To Fill Vacancy Expiring January, 1955) |
| 1954 | `Short Term Expiring January 1959` | (Short Term, To Fill Vacancy Expiring January, 1959) |
| 1990, 1994 | `Six Year Term` | (6 YR), (6 YR TERM) |

`term` is empty for the others, because the book prints none.

**Checks.**

* All 93 counties are present in every contest. Every column adds up to its printed total in 23 of the 32 contests. In the other nine, 13 columns do not (see
  "Source inconsistencies"). Those columns were read a second time at higher magnification, except 1960 Conrad: there the counties add up to a corrected total written on the page by hand.
* In 1918, 1922, 1942, 1952 (two-year term) and 1960 the type is legible, and the difference seems to be in the book. In 1928, 1936 and 1988 the type is broken, blotted or smudged,
  so **a county figure in those columns may be a misreading** (details below). 1976 is a special case (also below).
* **There is almost no independent check by county.** Of Wikipedia's articles on these elections, only the one for 1970 has a full county table. All 93 counties agree with it.
* Statewide totals were compared with the same articles, candidate by candidate: 93 of 103 agree. Of the other ten, 1924 John J. Thomas is 165,370 in the book and 164,370 there;
  1942 Foster May is 83,763 in the book and 108,391 there (that is Terry Carpenter's total from 1936); 1960 Robert B. Conrad has the corrected total there (245,837); 1976 John Y. McCollister has the table's total there (279,284).
  The remaining six are write-in votes that the articles leave out, or combine into one number. This says little about the county figures, and most of the articles cite these same books.
* A total cannot reveal two counties' rows being swapped, or two errors that cancel out. To look for those, each county's votes were compared with its votes for Governor or President in the same
  book. The largest gaps were checked on the page and are as printed: Garfield in 1924 (672 votes for Senate, 1,225 for Governor), McPherson in the 1952 two-year race (198, 406),
  Hooker in 1960 (311, 498), Sioux in the 1954 race for the term to 1959 (721, 932), and Lancaster and Thomas in 1984 (68,921 for Senate and 81,975 for President; 478 and 374).
* In 14 contests the county votes were also compared with the total vote the book prints for each county. In 17 county rows the Senate votes are higher, as printed: Adams, Boone, Kimball, Nemaha and Pierce in 1918;
  Dawes, Deuel, Fillmore, Gage, Hamilton, Nuckolls and Polk in 1942; Harlan in 1946; Custer in 1958 and 1966; and Greeley and Keith in 1970. The largest gaps are
  Custer in 1958 (6,129 votes, 4,826 printed) and Polk in 1942 (3,181, 2,229). The book does not explain them.

**1988: smudged type.** The digits on this page have run together, and 5, 6 and 8 are often hard to tell apart. I compared them by shape with the clearer digits of the same printer on the
presidential page of that book. That method got 94 percent of the digits on the presidential page right.

| group | cells |
|---|---|
| changed because the shapes clearly fit another digit better | Karnes: Deuel 661, Garden 859, Greeley 589. Kerrey: Adams 6,841. Chambers: Box Butte 49, Brown 18, Deuel 14, Kearney 28, Richardson 44 |
| too close to call by shape; chosen with help from the column total | Karnes: Antelope 2,056, Dodge 5,268 |

Karnes's column therefore adds up partly because two cells were chosen that way, so its total is not proof that every county is right. Kerrey's column is 19 votes under its total and Chambers's is 9 over. Some
cells in each are probably misread. In these cells the shapes slightly favored another digit, but too weakly to change what I had read (a margin under 15, against 25 or more for the first group above):

| candidate | stored, and what the shapes slightly favored |
|---|---|
| Karnes | Dixon 1,503 (1,502), Pawnee 623 (622), Red Willow 2,536 (2,636), Rock 658 (656), Thomas 325 (326) |
| Kerrey | Cass 5,473 (5,472), Custer 2,268 (2,266), Franklin 1,176 (1,175) |
| Chambers | Burt 35 (36), Butler 48 (46), Logan 5 (6), Pierce 19 (18), Sheridan 26 (28), Stanton 28 (25) |

Kerrey's vote in Furnas County (1,369) could also be 1,389, which would close most of that gap. Do not rely on small differences between counties for Chambers, whose county votes are often under 50.

**1936: blotted type.** Norris's column adds up to 73 more than its printed total. The least certain cells are Nance 1,360, Pawnee 1,845, Sioux 397, Stanton 1,205, Thayer 2,829, Thomas 246,
Thurston 1,787, Valley 1,542 and Wheeler 320. Sioux may be 307 and Thurston 1,707. They were left as read.

**1928: broken type.** The last digits of Metcalfe's votes in Banner (75), Logan (203), Perkins (665), Saunders (3,815) and Sioux (388) counties are broken. These are the best readings, but the column is 30 votes under its total.

**1976: the table and the certification disagree.**

* The table prints 554 votes for John Y. McCollister in Platte County and a total of 279,284. A certification typed in the margin of the same page says the "official canvass sheets" show 5,554 and that the total is therefore 284,284. This file uses the certified figures.
  Either pair adds up. If you use the table's figures, change both. This is the one place in these contests where a legible number in the table was not kept.
* Gage County's 5 votes are printed under Scattering, and are stored there. They probably belong to Lenore Etchison, in the next column: moving them would make both columns add up.

**Other cells changed after the first reading.**

| group | cells |
|---|---|
| read again on an enlarged image | 1918 Norris: Stanton 783. 1958 Hruska: Sheridan 1,755. 1958 Morrison: Nuckolls 1,408. 1964 Arndt: Dakota 2,036. 1976 McCollister: Lancaster 30,482, York 3,809. 1996 Nelson: Frontier 464. 1996 Hagel: Scotts Bluff 8,161 |
| broken digit, solved from the column total | 1928 Howell: Custer 7,825. 1972 Carpenter: Douglas 78,158 |

**Names and parties.**

* `party` is not printed for 1946, 1948, 1954, 1958, 1960, 1964, 1966, 1976 and 1996, or in 1952 except for Dwight Dell. I filled it in from the party that nominated each candidate.
* The 1916 and 1924 books give some candidates two parties ("D. & P. I.", "Rep. & Prog.", "Dem. and Prog."); `party` has the first.
* James L. Beebe (1922) is `Prohibition`. The book prints "Pro." after this name but "Prog." for the Progressives running for other offices, and Wikipedia also gives the Prohibition Party.
* George W. Norris ran as a Republican in 1918, 1924 and 1930, by petition in 1936 and as an independent in 1942.
* `candidate` is Hazel Abel where the 1954 book prints "Mrs. George P. Abel".

**Winner.** The 1972, 1976, 1978, 1982, 1984, 1988, 1990 and 1994 books mark the winner with asterisks, so `winner` is filled in for those. It is empty for the others. No total is clearly marked in the 1996 book.

**Write-ins.**

* A "Scattering" or "Write in" column is a `Write-in` row (`is_write_in` `True`).
* People named in a column of their own have a row with `is_write_in` `False`. The book marks E. D. O'Sullivan (1934) "Write In". It prints no label for Robert Simmons (1922, one vote),
  Philip C. Sorensen (1966, one vote), Tom Rehorn (1966, 830 votes) and Lenore Etchison (1976, 58 votes), so their `party` is empty; they were probably write-ins too.
* Votes printed only as a statewide number are not in the data: 14 scattered votes in 1924, 1 in 1928, 7 in 1930, 44 and 24 in 1934 (full term and vacancy) and 261 in 1948.

## U.S. House, 1916-1998

The county vote for U.S. House in every district at the general elections from 1916 to 1998, typed by eye from enlarged page images into `corrections/house_<year>.txt`:
172 contests, 170 of them regular and two in 1922 (Districts 1 and 6) to finish a term. `ocr_derived` is `False` for all of these rows.

**Districts change.** Nebraska had six districts through 1930, five in 1932-1940, four in 1942-1960 and three from 1962. The lines also moved in 1968, 1982 and 1992, so "District 3" is not the same place in different years.
The counties listed for a race are the district. In 1982-1998 Cass County is split between Districts 1 and 2 and has a row in each, holding only that part's votes. The tables do not say how many precincts are in each part, so `partial_county_precincts` is empty.

**Terms.** The two 1922 contests to finish a term have `term` `To Fill Vacancy` and were held on the same day as the regular ones, so filter on `race_id` or `term`. In 1990 and 1994 `term` is `Two Year Term` (printed "2 YR", "2 YR TERM"). It is empty for the others.

**Checks.**

* In every year the districts together hold all 93 counties once, except Cass in 1982-1998.
* Every column adds up to its printed total in 156 of the 172 contests. In the other 16, 19 columns do not (see "Source inconsistencies"). Those columns were read again at higher magnification.
  In the ones from 1980, 1986 and 1988 the type is worn or smudged, so **a county figure there may be a misreading** (details below).
* **There is no independent check by county.** I found no other source with county tables for these races.
* District totals were compared with Wikipedia's articles, which probably rely on these same books or reports based on them. For the regular contests in the years where the articles give votes, 325 of 334 totals agree. The other nine:
  1920 Thomas C. Grimes (2,790 in the book, 20,790 there) and 1922 John A. Smith (8,672, 3,672), where the articles have what the counties add up to; and 1922 James H. Hanley (25,251 in the book, 25,257 there), 1924 Jesse Gandy (5,467; 5,362), 1962 Ralph F. Beermann (85,559; 83,559),
  1966 Clair A. Callan (89,373; 89,363), 1966 John Homan (43,520; 42,920), 1994 Gil Chapin (41,943; 41,983) and 1998 Jerry Hickman (27,278; 22,278). For those last seven, the counties add up to the book's total.
  For 1932 and 1974-1988 the articles used give only percentages, and those agree. The two 1922 vacancy contests and a few people with very few votes are not in the articles.
* A total cannot reveal two counties' rows being swapped, or two errors that cancel out. To look for those, each county's votes were compared with its votes for President or Governor in the same book. These gaps were
  checked on the page and are as printed: Banner in 1930 (826 votes for House, 626 for Governor), Dodge in 1940 (6,904 for House, 11,423 for President), Saunders in 1944 (8,230, 10,814), Clay in 1966 (3,581, 3,035), Harlan in 1966 (1,800, 2,204),
  Perkins in 1978 (1,320, 1,586), Madison in 1980 (10,012, 12,320), Thomas in 1980 (504, 402), and Dundy (249, 932), Thomas (402, 359) and Garfield (781, 720) in 1998. Treat those counties with care: the book may be wrong. In Dundy, Bill Barrett has only 162 votes.
  Smaller gaps, and gaps in some small counties (Thomas in 1916, Logan in 1944, Deuel in 1946), were not looked at again.
* In the years when the book prints a total vote for each county, the House votes are higher than that in 12 county rows: Boone, Keith and Nemaha in 1918; Banner in 1930; Nemaha in 1932; Boone in 1934; Polk in 1942; Buffalo, Custer and Deuel in 1958;
  Burt in 1960; and Clay in 1966. The largest gaps are Custer in 1958 (6,139 votes, 4,826 printed) and Polk in 1942 (2,979, 2,229).

**1988: smudged type.** 5, 6 and 8 are often hard to tell apart on these pages. I compared the digits by shape with clearer ones from the same printer on the presidential page of that book, a method that got 94 percent of the digits on that page right.

| group | cells |
|---|---|
| changed because the shapes clearly fit another digit better | Corky Jones: Thurston 888. John D. Racek: Hitchcock 316, Thomas 84 |
| weaker evidence from shape; chosen with help from the column total | Doug Bereuter: Wayne 2,840 |

Districts 1 and 2 add up. In District 3, Virginia Smith's column is 173 votes under its total and Racek's is 50 over, so some cells are probably misread. In these cells the shapes favored another digit, but too weakly to change what I had read:

| candidate | stored, and what the shapes favored |
|---|---|
| Smith | Blaine 378 (278), Frontier 1,259 (1,269), Scotts Bluff 10,698 (10,898), Thayer 2,583 (2,553), Thomas 321 (221), Valley 1,915 (1,916) |
| Racek | Arthur 35 (26), Box Butte 1,433 (1,423), Dawes 686 (666), Frontier 225 (228), Garfield 145 (146), Gosper 275 (276), Kearney 683 (662), Keith 643 (642), Red Willow 813 (613) |

Smith's vote in Custer County (4,642) could also be 4,842. That, or 10,898 in Scotts Bluff, would close most of the gap in Smith's column.

**1986: worn type.** Scott E. Sidwell's column in District 3 is 312 votes under its total. The least certain cells are Antelope 987, Frontier 362, Garden 286, Hayes 205, Keith 307, Platte 3,316, Thayer 1,140 and Webster 968.
Keith is the most doubtful: 807 would bring the county's House vote close to its vote for Governor, but the digit looks more like a 3. Comparing shapes, as for 1988, did not settle any of them.

**Other doubtful cells.**

* 1960 District 3: Ralph F. Beermann's vote in Burt County is crossed by pen lines and reads 3,647. The printed total and the county's total vote (5,028) both point to 2,647, but it is stored as it reads.
* 1976 District 3: Virginia Smith's vote in Platte County reads 8,080. The first digit is broken. 8,060 would make the column add up, but the third digit looks like an 8.
* 1980 District 3: the type is worn. Stan Ditus's vote in Hayes County (86) has a broken first digit; 20 more votes somewhere in the column are needed to reach the total.
* 1974 District 2: Washington County is stored as printed, 2,701 for Daniel C. Lynch and 1,867 for John Y. McCollister. The two may be reversed.

**Cells changed after the first reading.**

| group | cells |
|---|---|
| read again on an enlarged image | 1916 Kinkaid: Kimball 448. 1918 Kinkaid: Banner 238. 1922 Simmons: Garfield 455. 1960 Whelan: Furnas 1,206. 1974 Smith: Keith 1,595 |
| broken digit, settled with the column total | 1922 Havekost: Colfax 134. 1954 Harrison: Polk 1,838. 1958 Miller: Howard 1,116. 1972 Thone: Dodge 8,894. 1972 Fitzgerald: Platte 3,207 (the two from 1972 also fit those counties' votes for President) |

**Rows out of line with their labels.** These were assigned by order:

* 1922 District 2 prints its second row beside "Richardson" and leaves out Sarpy. It is stored as Sarpy; Richardson is in District 1.
* In 1966, from Sherman down, District 3's figures are printed one line low, and District 2's figures for Washington are on Wayne's line.
* In the lower half of the 1974 table the figures sit about one line above the county names.

**Names and parties.**

* `party` is not printed for 1920, 1944-1966, 1976, 1996 and 1998, except where the book says "By Petition". I filled it in from the party that nominated each candidate.
* `party` is empty for candidates with no printed label whom no party is known to have nominated: Marie Weekes and Lucien Stebbins (1920), Andy Gump and H. B. Cummings (1922), three people in the 1922 District 6 vacancy contest, Paul Burke and Charles G. Binderup (1940),
  W. E. Chili Brazda and Willis B. Furman (1944), William W. Steen (1976; Wikipedia says American Party) and George P. Remmenga (1998).
* Some books give a candidate two parties ("D. & P. I.", "Rep. & Prog.", "Dem. and Prog.", "Dem. LaF. Ind.", "By petition and Union"); `party` has the first.
* 1922 District 1: the book labels E. Luella Barton "Prog" and Abraham Lincoln Tidd "Pro.". The labels look reversed. Wikipedia has them the other way round, and the 1924 book calls Barton "Proh." and Tidd, running for another office, "Rep. and Prog.". They are stored as printed.
* 1918 District 6: "Lincoln Steffins" is as printed. It is probably Lucien Stebbins, who ran in that district in 1916 and 1920.
* Obvious misprints are corrected in `candidate` and kept in `candidate_as_printed`: Albert W. Jefferis (1918, printed "Jefferies"), C. F. Reavis (1920, "C. A. Reavis") and Marilyn Fowler (1978, handwritten, looks like "Fouller"). Victor J. McConigle (1940) is as printed; Wikipedia has McGonigle.
* `candidate` is Virginia Smith where the 1974 book prints "Mrs. Haven Smith", Maxine Morrison where the 1968 book prints "Mrs. Frank B. Morrison" (name from the University of Minnesota's Smart Politics site), and Marie Weekes for "Mrs. Marie Weekes" (1920).
* The Lee Terry of 1976 and the one of 1998-2014 are two people. So are the Paul Burke of 1940-1946 and the one of 1988. The Michael Jacobson of 2008 (Legislature District 49) is not the one of 2012 (District 43), who is Mike Jacobson (District 42, 2022-2026). `candidates.csv` gives each person a `person_id`.
* The 1936 book lists Roy M. Harrop (Union) in District 2 with no votes for any county or in the total. Harrop is not in the data.

**Winner.** The books for 1972-1994 mark the winner with asterisks, so `winner` is filled in for those. It is empty for the others.

**Write-ins.**

* A "Scattering" or "Write in" column is a `Write-in` row (`is_write_in` `True`).
* People named in a column of their own have a row with `is_write_in` `False`. The books mark Paul Burke (1988, 9 votes) and Jess Pritchett (1990, 1 vote) as write-ins. Several with very few votes in 1922 were probably write-ins too.
* 1960 District 2 has 4,382 scattered votes, all in Douglas County, as printed.
* Votes printed only as a district total are not in the data: scattered votes in 1916 (Districts 1, 2, 4 and 5: 1, 33, 1 and 1), 1924 (Districts 1 and 3: 4 and 1), 1926 (Districts 3, 5 and 6: 2, 1 and 1), 1934 (District 3: 1) and 1948 (District 1: 3),
  and 1 for B. J. Minort in 1922 (District 6). The 1930 page also has "Scattering—Third District, 1", which may be for Congress.

## How it was built

1. **Find tables from the grid lines.** In 2010 and later (and the 2002 primary) every result table is drawn
   with thin rectangles. Connected groups of them are the tables, and their vertical lines are the column
   edges, so a candidate's header words and a county's numbers land in the same column by position.
   (Candidate names are centred over their columns and numbers are right-aligned, so matching by text
   position alone is unreliable.) A page can hold up to a dozen tables side by side and stacked.
2. **Group tables into races.** A table without a candidate header continues the previous one; so does one
   with the same candidates and no new district label. A table that prints the same county list with different
   candidates (2010 primary) is more candidate columns of the same race. The office comes from the title
   above, the district and term from the labels above or inside the table.
3. **Parse candidates.** Names, parties in parentheses or on a following line, the winner mark, and
   write-in columns; summary sub-columns ("Dem / NP / Total", "Republican Votes ...") are dropped and the
   Total sub-column is the candidate's vote.
4. **Validate** (`extract_races.py`; the CSV is not written unless everything passes): each candidate's
   county rows sum to the race Total; exactly one Total per candidate; no county appears twice in a race.
5. 2004 and 2008 (and the occasional half page elsewhere) have no grid; their tables are found from the word
   "County" in each header and the names are matched to columns by a small dynamic program.
6. Where one grid holds several different tables (2010 general State Board of Education and Regents pages),
   the tables are read from text positions instead.
7. Where a page has result rows outside any grid (2016 general, half-page tables), `race_text_tables.py` reads
   them from text positions instead.

## Corrections to earlier releases

Defects in the first published versions of this file were found and fixed:

* **2010 general:** a ballot measure (For / Against) was filed under `State Treasurer`; those 188 rows are removed.
* **Voter groups:** a label fragment such as "Democratic Party" in 2014-2024 primaries was mistaken for a voter-group
  heading, giving those races a spurious `voter_group` (and a different `race_id`). `voter_group` is now empty
  outside the 2002, 2004 and 2012 primaries.
* **2002 primary ballots (Dec 2026):** the state offices print one table per party ballot, headed only "Republican Party",
  "Democratic Party" or "Nebraska Party". They were given a voter group they don't have, the Nebraska Party races had an
  empty `primary_ballot`, and the nonpartisan Legislature, State Board of Education and Regents races were filed under
  the Democratic ballot with `party` Democratic. Now: state offices carry the ballot and no `voter_group`; Nebraska Party
  races carry `Nebraska Party`; nonpartisan offices have empty `primary_ballot` and `party`. In U.S. House District 2 the
  party-voter tables for Jim Simon and Dave Stock had been filed under another party's nonpartisan-voter race; each is now
  its own race. These change `race_id` for the affected races (two more races than before).
* **Candidate names split across header lines (Dec 2026):** in the 2004 primary (President Democratic; Legislative
  Districts 1, 17, 43 and 45; Regents District 6) the table reader joined pieces of neighbouring names, giving
  "F. Kerry", "Mike Lavon Powers" and the like. The votes were right; the names are now corrected
  (`corrections/races_2004_primary.json`). The 2016 general President District 3 tickets lost the presidential names
  ("& Tim Kaine"); they are now the full tickets. In the 2008 general statewide President table, "Ralph Nader By
  Petition Write" is now Ralph Nader (By Petition) and "_____ In" is the write-in row.
* **2004 primary Regents District 7 (Dec 2026):** only Don Blank's column was kept, under the name "Don Blank Frank B.
  Svoboda". The race is now transcribed from the PDF's text layer with all four candidates (Frank B. Svoboda, Clark
  Anderson and C. David Hergert added); every column adds up to its printed Total.
* **Two lost Public Service Commission columns (Dec 2026):** where a page mixes one wide table with pairs of narrow ones,
  the reader cut the page down the middle and dropped the wide table's right-hand columns. The 2008 general District 2
  race was missing Doug Paterson (Green, 6,367 votes), and the 2004 primary District 4 Republican race (Mary Delka 7,852,
  Rod Johnson 17,374) was missing entirely. Both are added.
* **Misspelled counties (Dec 2026):** 24 rows had a garbled county name: 20 in the 2006 general ("Fumas" and "TFumas" for
  Furnas, "Momnill" for Morrill, "Devel" for Deuel, "Garden." for Garden) and 4 in the 2012 general President District 1
  table ("Dixon /" for Dixon). The votes were right; the names are corrected.
* **District labels:** side-by-side tables share one line of labels ("District Fifteen   District Seventeen"), and some
  were given their neighbour's district (2016 and 2010 legislative and Regents races, 2024 House primaries). Labels
  are now matched to tables by position, and I checked that no two different races share a `race_id`.

## The 2008 primary

This book has a text layer, but its county lists fill the left half of a page and continue at the top of the right half,
beside other tables. The reader now moves the continuation under the left half first. Page 33 (Public Service Commission
and State Board of Education) is transcribed by hand in `corrections/races_2008_primary.txt`; three labels the reader got
wrong are fixed in `corrections/races_2008_primary.json`. Checks beyond the column totals: every number was compared with
a second text extractor. All but nine matched; it splits those nine from their county names, and they were confirmed on
the page images. The U.S. Senate and House totals agree with the book's own summary pages (27 and 32).
OpenElections does not have this election.

* **Party voters and nonpartisans.** U.S. Senate and House are printed once for party voters and once for nonpartisans,
  so each is two races here, told apart by `voter_group`. Add them for the combined vote. For President and Public Service
  Commissioner the book prints one table per party ballot, so `voter_group` is empty.
* **Legislature District 49** is headed "Recount conducted on 6-11-08". The book prints only the recounted votes, so they
  are the race's result and `is_recount` is `False`.
* **More votes than ballots.** In 7 of 1,499 comparisons with `voting_by_party.csv` the book prints slightly more votes
  than that party's ballots: Wheeler County Democrats (45 ballots; 50 votes for President, 46 for U.S. Senate), Hayes
  County Democrats (38 ballots, 39 votes for U.S. Senate), and Dawson County's Nebraska Party and Green ballots (0
  ballots, 1 vote each for President and U.S. Senate). Both numbers are as printed.

## The 2000 primary

**Dixon County's votes are almost certainly doubled in the book. They are kept as printed.** All 44 of Dixon's non-zero
numbers in this file are even; no other county, in this or any other election in the file, has only even numbers. Its Republican presidential vote (1,746) is 195%
of its Republican ballots (895 in `voting_by_party.csv`); every other county is between 88% and 99%. Halved, every Dixon
race fits its ballots. Two pages of the book that are not in this file show the same thing: Dixon's 15 votes for First
District Republican convention delegates are all even, and it has 2,820 votes (418 and 2,402) on Amendment 1 against
1,529 ballots. The printed Totals include the doubled votes, with one exception below.

* To correct for it, divide Dixon's votes by two and take the same amount off the race Total. The exception is the
  Democratic presidential write-ins, whose printed Total (557) never included Dixon: start from the county sum (1,431)
  and take off 6. Across all races in this
  file that removes 9,017 votes. It does not change the order of the candidates in any race.
* Races affected: President, U.S. Senate, U.S. House District 1, Public Service Commissioner District 3, State Board of
  Education District 3, University Regents District 3, and Legislative Districts 17 and 18.
* This is an inference from the numbers. The book does not mention it, and I have not found a second source.

**Four printed Totals do not match their counties** (listed under "Source inconsistencies"). In the two presidential
write-in columns the printed Total adds only the right-hand half of the page. **For these four, use the sum of the
county rows, not the `Total` row.** The two in U.S. House District 3 are unexplained; the counties match the page.

How the book was read: it is a scan, and the PDF holds the same 65-page book three times. All 78 in-scope races were
**transcribed by hand from the page images** (`corrections/races_2000_primary.txt`, 5,725 numbers) from the first copy.
Checks:

1. Every other column with a printed Total adds up to it.
2. The rule lines were erased and the pages read by OCR in ten settings. 5,457 of the 5,725 numbers were found on the
   right county's row in at least two settings. The other 268 were checked on enlarged images, and none needed correcting.
3. County votes were compared with ballots cast in `voting_by_party.csv`. 1,506 of 1,528 fit. Eleven of the other 22
   are Dixon County. In the remaining eleven the book prints one to four more votes than ballots: U.S. Senate, Republican
   voters, in Saline; U.S. House District 3, Republican voters, in Thomas; U.S. Senate, Democratic voters, in Dodge and
   Thomas; six Libertarian races (Dodge, Douglas, Gage, Sheridan, and Scotts Bluff twice); and President, Natural Law,
   in Lancaster.
4. Candidate names were compared with the OCR text and with other years. OCR did not confirm Dan Lynch, Phil Odom or the
   first name DiAnna (Schimek); those were read from enlarged images.

There is no independent source for this election; OpenElections does not have it.

* **Summary pages disagree with the county pages.** The book also prints one-page summaries by voter group (not in this
  file). They differ from the county pages for U.S. House District 3, Republican (Kathy Wilmot 8,998 against 9,018 and,
  for nonpartisans, Gale 156 against 136 and Wilmot 129 against 109); District 3, Democratic (write-ins 274 against 217);
  and District 2, Democratic, nonpartisans (Allen C. Johnson 28 against 660). The county pages are used.
* **Buffalo County is missing** from the two Natural Law tables for U.S. House District 3. The book leaves it out and
  prints Hitchcock twice, both times with 0. No Buffalo row is stored there.
* **Write-in-only races.** The book prints tables for party ballots with no candidate, so some Libertarian and Natural Law
  races, and Public Service Commissioner District 1 (Democratic), have only a `Write In` row. Some are all zeros.
* **Problems the state reported** (PDF page 4): in Lancaster County's Garfield 2 precinct, 15 voters got the ballot for
  Legislative District 21 instead of 27; in Douglas County's precinct 9-7, 78 voters were not given a nonpartisan ballot.

## Scanned books (2000 general)

The 2000 general is a scan, and the PDF holds the same 113-page book three times. All 44 in-scope races were
**transcribed by hand from the page images** (`corrections/races_2000_general.txt`, 2,529 numbers) from the first copy.
One shortcut: the presidential tables by congressional district repeat the statewide table's county rows, so those rows
(644 numbers) were filled in from the statewide transcription, not typed again. Only the district Totals and Cass
County, which is split between Districts 1 and 2, were typed from the district pages. Checks:

1. Every column with a printed Total adds up to it, except the two U.S. Senate candidates (listed under "Source
   inconsistencies"). Don Stenberg's counties sum to 337,967 against a printed 337,977, and Ben Nelson's to 353,097
   against 353,093. Both columns were read again on enlarged images and match the page.
2. The rule lines were erased and the pages read by OCR in ten settings. 2,432 of the 2,529 numbers were found on the
   right county's row in at least two settings. The other 97 were checked on enlarged images, and none needed correcting.
3. The filled-in district rows went through the same OCR comparison against the district pages, and every column adds up
   to its printed district Total. The three printed district Totals add up to the printed statewide Total for all seven
   candidates, and Cass County's two parts add up to its statewide row.
4. County votes were compared with ballots cast in `voting_by_method.csv`. 539 of 544 fit. In the other five the book
   prints slightly more votes than ballots: President in Morrill (2,138 votes, 2,135 ballots) and Perkins (1,452 and
   1,442), each counted twice because the district table repeats them, and U.S. House District 3 in Perkins (1,443).
5. No county shows the doubling found in the 2000 primary.
6. Candidate names were compared with the OCR text and with other years.

There is no independent source for this election; OpenElections does not have it.

* **Presidential tickets.** The book prints only the presidential candidate, so there is no running mate in `candidate`.
* The book's "Reported Problems" page (PDF page 2) concerns only a public power district race in Deuel County, which is
  not in this file.

## Scanned books (2002 general)

The 2002 general is a scan with every other row shaded, and OCR of the raw pages is unusable. All 44 in-scope races were
**transcribed by hand from cleaned page images** (`corrections/races_2002_general.txt`, 2,205 numbers). Checks:

1. Every column with a printed Total adds up to it, except one that the book itself has wrong by 1 (Kathy Wilmot, below).
2. The pages were read again by OCR after the shading and rule lines were removed, in 16 readings (eight settings, with
   two ways of removing the lines). Under at least two of the eight settings, 2,196 of the 2,205 numbers were read on
   the right page, and 2,085 on the right county's row. The 29 numbers found under fewer than four settings were checked
   on enlarged images, and none needed correcting. All single-county races, which have no Total, were read under at
   least five settings.
3. County votes were compared with ballots cast in `voting_by_method.csv`. 813 of 815 fit. In the other two the book
   prints more votes than ballots: Governor in Dodge County (9,770 votes, 9,671 ballots) and U.S. Senate in Deuel County
   (897 votes, 867 ballots). Both are as printed.

4. Candidate names were compared with the 2002 primary, which has a text layer. All but eight match it exactly, and OCR
   reads those eight as transcribed.

There is no independent source for this election; OpenElections does not have it.

* **Doubtful numbers, kept as printed.** Governor, Antelope County, Paul A. Rosberg: the book prints 1 vote, and the
  statewide Total depends on it. The Nebraska Party candidates for Secretary of State and Auditor got 246 and 231 there.
  Secretary of State, Hamilton County: the book prints 141 for Tudor Lewis (Libertarian) and 69 for Joseph A. Rosberg
  (Nebraska Party). It is the only county where Lewis leads Rosberg, so the two may be swapped, but both columns add up
  as printed.
* **State Board of Education District 7** is headed "Recount conducted on 12/4/02". The book prints only the recounted
  votes, so they are the race's result and `is_recount` is `False`.
* **Problems the state reported** (book page 14): Adams County's count was delayed to November 7 by equipment problems;
  in one Thurston County precinct about 142 voters were not given the ballot with judges and constitutional amendments
  (not in this file); and Furnas County reported ballots taken home overnight by a precinct worker, missing provisional
  voting materials, and a tally error of 18 votes in a local race.

## Scanned books (2006 general)

The 2006 general book is a scan with no text layer. How it was read:

1. Every page was OCR'd with tesseract (`ocr_race_pages.py`) into word boxes, and read by the same table parser as the
   text books (`ocr_pages.py` presents OCR words as a page). Digit look-alikes inside numbers are repaired and
   near-miss county names are snapped to the real county; a cell that is not a number is marked unreadable.
2. Seven more OCR readings of every page (other resolutions and a version with the ruling lines erased) are used to
   repair cells: a column that does not add up to its Total is fixed only by replacing one to three cells with values
   other readings gave, if exactly one choice makes the column add up. A high-resolution re-read of the individual cells
   is a further source. A county row lost under a heavy underline is restored only if the column then adds up.
3. Pages the parser could not structure (stacked small tables: the Legislature, State Board of Education and
   Regents pages, and U.S. House District 3) were **transcribed by hand from the page images**
   (`corrections/races_2006_general.txt`). Each transcribed column was checked against its printed Total, and all of
   them matched. A few candidate names the OCR garbled were corrected by hand (`corrections/races_2006_general.json`).

Residual risk: a mis-read digit that the sum check cannot see (two offsetting errors in one column) would survive;
and candidate names read by OCR on the non-transcribed pages (statewide races, Senate, House Districts 1 and 2,
Governor) were checked by eye against the images but not exhaustively.

## 2026

* **Write-ins.** The general book prints no write-in columns, so there are no `is_write_in` rows for the 2026
  general and vote shares exclude any write-ins. The primary prints them only where they were counted (Legislative
  District 12).
* **University Regents District 4** is headed "Six Year Term" in the primary book and "Four Year Term" in the general
  book. Both are kept as printed, so the two `race_id` values differ in the term.
* Local boards are in `local_results.csv`. The ballot measures (Amendment 1, Initiatives 440-442) are in `ballot_measures.csv`,
  and judicial retention is in `judicial_retention.csv`.
* New party labels in the general: `Nebraska Working People` and `America First`.
* Each book's "Reported Problems" page describes ballot-style errors in local contests (general: ESU 7 District 7 in
  Butler County and the Upper Republican NRD At Large seat in Dundy County; primary: Learning Community Subcouncil 1
  in Washington County). They are listed in `local_results.ERRATA.md`.

* **Legal Marijuana NOW primaries:** that party's nomination heading was not recognized, so its 2022 and 2024 primary
  races had an empty `primary_ballot` and `party`. Both are now filled, which changes those rows' `race_id`.

## Scanned books (2006 primary)

The 2006 primary is also a scan. All 54 in-scope races were **transcribed by hand from the page images**
(`corrections/races_2006_primary.txt`, 2,837 numbers), because its dense tables defeated the table parser. How the
transcription was checked:

1. Every column with a printed Total adds up to it.
2. Every number was compared with eight separate OCR readings of the page. 2,772 of the 2,837 appear in at least two
   readings. The other 65 were checked again on enlarged images, and so was every single-county race, which has no
   Total to check against. None needed correcting.
3. Candidate names and column order were checked against the OCR text.
4. Each race's county votes were compared with that party's ballots in `voting_by_party.csv` (with nonpartisan ballots
   added for U.S. Senate and House). 1,323 of 1,338 fit. In the other 15 the book itself prints slightly more votes than
   ballots: Governor, Republican, in Banner, Box Butte, Douglas (53,282 votes, 53,136 ballots), Furnas, Gosper, Hall,
   Perkins, Saline, Sioux and Thayer; and Nebraska Party races in Dodge, Hall (twice), Pierce and Thayer. Both numbers
   are as printed. The book does not explain it.

There is no independent source for this election; OpenElections does not have it.

* **One number is not as printed.** U.S. House District 2, Democratic, Jim Esch, Sarpy County: the Total column prints
  39,978. The same row prints 2,695 Democratic and 31 nonpartisan voters, and the printed race Total (21,352) needs
  2,726, so 2,726 is stored.
* **Party voters and nonpartisans.** U.S. Senate and House tables split each vote into party voters and nonpartisans.
  Only the combined vote is kept, as for 2010 and 2014, and there is no `voter_group`.
* **Douglas County** did not count nonpartisan votes for Congress separately, so the book prints its nonpartisan column
  as 0. Its combined votes are as printed.

## Judgment calls

* **Single-county races print no Total.** When a district lies within one county the book omits the Total
  row. The county row is copied as the Total with `total_derived = True` (434 rows).
* **`Total` for a district means the district.** A race that spans parts of several counties is the sum of
  those county parts (`partial_county_precincts` shows when a county is split; the books write it as "(31 precincts)" or "/31 prec").
* **2012 and 2014 primaries** print each candidate with Rep/Dem/NP/Total sub-columns or by voter group. For
  2014 the `Total` sub-column is the candidate's vote and the breakdown by registration is not kept; for 2012
  the voter groups are kept as `voter_group`.
* **Summary tables** ("Totals" by voter group) are skipped; they hold no county rows.
* **Primary `party`** is filled from the ballot, not from the book (the book prints it only in the section
  title).
* **Winner:** see above. In the 2022, 2024 and 2026 generals, the build fails unless every race has exactly one mark, on the candidate with
  the most votes. I did not compute winners from the votes, because ranked and multi-seat rules differ.
* **District and term labels are normalized**; `office_as_printed` keeps the title.
* **Write-in rows** are kept as ordinary rows with `is_write_in = True`.

## Source inconsistencies (kept as printed)

| election | race | what the book prints |
|---|---|---|
| 1936 general | President, Franklin D. Roosevelt | county rows sum to 347,445, printed Total is 347,454 (two digits swapped) |
| 1936 general | President, Alfred M. Landon | county rows sum to 247,731, printed Total is 248,731 |
| 1918 general | Governor, Samuel R. McKelvie | county rows sum to 121,188, printed Total is 120,888 |
| 1920 general | Governor, John H. Morehead | county rows sum to 130,380, printed Total is 130,433 |
| 1920 general | Governor, Arthur G. Wray | county rows sum to 88,900, printed Total is 88,905 |
| 1936 general | Governor, Dwight Griswold | county rows sum to 257,279, printed Total is 257,267 |
| 1948 general | Governor, Frank Sorrell | county rows sum to 190,223, printed Total is 190,214 |
| 1950 general | Governor, Val Peterson | county rows sum to 247,089, printed Total is 247,081 |
| 1962 general | Governor, Frank B. Morrison | county rows sum to 242,664, printed Total is 242,669 (broken type; a county may be misread) |
| 1962 general | Governor, Fred A. Seaton | county rows sum to 221,869, printed Total is 221,885 (broken type; a county may be misread) |
| 1964 general | Governor, Frank B. Morrison | county rows sum to 347,006, printed Total is 347,026 (Dixon may be 1,987, not 1,967) |
| 1986 general | Governor, Helen Boosalis | county rows sum to 265,151, printed Total is 265,156 (worn type) |
| 1918 general | U.S. Senate, John H. Morehead | county rows sum to 99,696, printed Total is 99,690 |
| 1918 general | U.S. Senate, George W. Norris | county rows sum to 119,486, printed Total is 120,086 |
| 1922 general | U.S. Senate, R. B. Howell | county rows sum to 220,355, printed Total is 220,350 |
| 1928 general | U.S. Senate, Richard L. Metcalfe | county rows sum to 204,707, printed Total is 204,737 (broken type; a county may be misread) |
| 1936 general | U.S. Senate, Terry Carpenter | county rows sum to 108,390, printed Total is 108,391 |
| 1936 general | U.S. Senate, George W. Norris | county rows sum to 258,773, printed Total is 258,700 (blotted type; some counties may be misread) |
| 1942 general | U.S. Senate, George W. Norris | county rows sum to 108,901, printed Total is 108,851 |
| 1952 general | U.S. Senate, two-year term, Dwight Griswold | county rows sum to 369,843, printed Total is 369,841 |
| 1960 general | U.S. Senate, Robert B. Conrad | county rows sum to 245,837, printed Total is 245,807; a handwritten note on the page corrects it to 245,837 |
| 1976 general | U.S. Senate, John Y. McCollister | the table prints 554 for Platte County and a Total of 279,284; stored as 5,554 and 284,284, as certified in the margin of the same page |
| 1976 general | U.S. Senate, Write-in | county rows sum to 168, printed Total is 163 (Gage County's 5 probably belong to Etchison) |
| 1976 general | U.S. Senate, Lenore Etchison | county rows sum to 53, printed Total is 58 |
| 1988 general | U.S. Senate, Bob Kerrey | county rows sum to 378,698, printed Total is 378,717 (smudged type; some counties may be misread) |
| 1988 general | U.S. Senate, Ernie Chambers | county rows sum to 10,381, printed Total is 10,372 (smudged type; some counties may be misread) |
| 1920 general | U.S. House District 6, Thomas C. Grimes | county rows sum to 20,790, printed Total is 2,790 (the printed total lost a digit) |
| 1922 general | U.S. House District 2, Roy M. Harrop | county rows sum to 3,078, printed Total is 3,048 |
| 1922 general | U.S. House District 4, M. O. McLaughlin | county rows sum to 29,942, printed Total is 29,743 |
| 1922 general | U.S. House District 6, John A. Smith | county rows sum to 3,672, printed Total is 8,672 (the printed total is probably wrong) |
| 1922 general | U.S. House District 6, to fill vacancy, A. R. Humphrey | county rows sum to 40,116, printed Total is 40,079 |
| 1922 general | U.S. House District 6, to fill vacancy, Will M. Maupin | county rows sum to 32,326, printed Total is 32,348 |
| 1922 general | U.S. House District 6, to fill vacancy, B. J. Minort | county rows sum to 6,920, printed Total is 6,916 |
| 1924 general | U.S. House District 5, Ashton C. Shallenberger | county rows sum to 34,766, printed Total is 37,766 |
| 1940 general | U.S. House District 4, R. O. Canady | county rows sum to 29,291, printed Total is 29,311 |
| 1942 general | U.S. House District 3, George Hally | county rows sum to 27,708, printed Total is 27,208 |
| 1944 general | U.S. House District 4, Tom Lanigan | county rows sum to 34,484, printed Total is 34,394 |
| 1952 general | U.S. House District 3, R. D. Harrison | county rows sum to 89,879, printed Total is 89,379 |
| 1960 general | U.S. House District 1, Phil Weaver | county rows sum to 89,276, printed Total is 89,376 |
| 1960 general | U.S. House District 3, Ralph F. Beermann | county rows sum to 68,129, printed Total is 67,129 (Burt County is probably 1,000 too high) |
| 1976 general | U.S. House District 3, Virginia Smith | county rows sum to 150,740, printed Total is 150,720 (Platte County could be 8,060, not 8,080) |
| 1980 general | U.S. House District 3, Stan Ditus | county rows sum to 34,947, printed Total is 34,967 (worn type; a county may be misread) |
| 1986 general | U.S. House District 3, Scott E. Sidwell | county rows sum to 58,870, printed Total is 59,182 (worn type; some counties may be misread) |
| 1988 general | U.S. House District 3, Virginia Smith | county rows sum to 170,129, printed Total is 170,302 (smudged type; some counties may be misread) |
| 1988 general | U.S. House District 3, John D. Racek | county rows sum to 45,233, printed Total is 45,183 (smudged type; some counties may be misread) |
| 1976 general | President, Jimmy Carter | county rows sum to 233,293, printed Total is 233,287; a handwritten note on the page corrects it to 233,293 |
| 2016 general | President, District 1, Jill Stein & Ajamu Baraka | county rows sum to 3,375, printed Total is 3,374 |
| 2016 primary | President, Libertarian, John McAfee | county rows sum to 124, printed Total is 123 |
| 2000 general | U.S. Senate, Don Stenberg | county rows sum to 337,967, printed Total is 337,977 |
| 2000 general | U.S. Senate, Ben Nelson | county rows sum to 353,097, printed Total is 353,093 |
| 2000 primary | Dixon County, every race | votes appear to be doubled (see "The 2000 primary") |
| 2000 primary | U.S. House District 3, Republican ballot, nonpartisan voters, Tom Osborne | county rows sum to 594, printed Total is 320 |
| 2000 primary | U.S. House District 3, Republican ballot, nonpartisan voters, John A. Gale | county rows sum to 143, printed Total is 136 |
| 2000 primary | President, Democratic, Write In | county rows sum to 1,431, printed Total is 557 (right half of the page only) |
| 2000 primary | President, Libertarian, Write In | county rows sum to 15, printed Total is 4 (right half of the page only) |
| 2002 general | State Board of Education District 7, Kathy Wilmot | county rows sum to 28,486, printed Total is 28,485 |
| 2002 primary | U.S. Senate, Democratic ballot, nonpartisan voters, Charlie A. Matulka | county rows sum to 562, printed Total is 561 |
| 2006 primary | U.S. House District 2, Democratic, Jim Esch, Sarpy County | printed 39,978; stored as 2,726 (with Platte County in the 1976 U.S. Senate race, the only county votes in this file not kept as printed; see "Scanned books (2006 primary)") |
| 2014 primary | Auditor of Public Accounts, Republican, Charlie Janssen | county rows sum to 93,262, printed Total is 93,212 |
| 2016 primary | University Regents District 7, Bob Phares | county rows sum to 35,549, printed Total is 33,549 (a digit may be wrong in the Total or in a county; not resolved) |

## Limits

* **Column assignment of names is only partly checked independently.** The sum checks catch a wrong number, a missing
  row and a wrong table. They cannot catch two adjacent candidates' names being swapped, or a candidate column that was
  never read. Two later checks narrow this. The build now fails if a text-layer book prints a number on a county row
  that lands in no table, or if a county name is not one of the 93. And in December 2026 the county votes were compared
  with OpenElections' separately collected Nebraska files (the 2006-2020 general elections and the 2016 primary, for the
  offices those files carry), matched on surname, office and district: 10,936 county votes agree and 17 do not. All 17
  were looked up in the canvass books, and this file matches the book each time. `check_openelections.py` repeats the
  comparison and lists the 17. Elections outside that list have not had an independent check. Before that, I checked names on the
  2024 general (where the winner mark must be on the top vote-getter: all 44 races) and the 2026 general (all 42) and spot-checked other
  years against the PDFs, but I did not hand-verify every name.
* **Completeness is checked by census, not proof.** I tabulated races per office per election and looked for
  gaps. A race the parser never found would not trigger a sum failure.
* **Ballot-measure, judicial and local races are absent** (see above).
* **Candidate identity is the printed name.** The same person can be spelled differently across years. This
  file has no candidate ID; `candidates.csv` links the spellings (join on name and year).
* **Over- and undervotes are not in the books.** These are votes for candidates only.

## Reproducing

```
python3 extract_races.py            # report for every text-layer book
python3 extract_races.py --write    # rebuild data/race_results.csv (fails unless the published books pass)
```
Requires `pdfplumber`. `PUBLISH` in `extract_races.py` lists the elections written to the CSV.
