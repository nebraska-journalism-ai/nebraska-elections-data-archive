# ERRATA: `local_results.csv`

Read this before using the dataset. It records the schema, what is covered, every judgment call and every known
problem in the source.

## What the dataset is

Votes by county and candidate for the local boards in the state's canvass books: 4,962 races for 84 boards, in all 28 elections.

| office | races |
|---|---|
| Natural Resources District Board | 2,303 |
| Public Power District Board (public power, and public power and irrigation) | 1,192 |
| Educational Service Unit Board | 750 |
| Community College Board of Governors | 559 |
| Reclamation District Board | 78 |
| Learning Community Coordinating Council | 60 |
| Metropolitan Utilities District Board (2020 and later) | 20 |

**Five of the books are scanned paper:** the 2000 primary and general, the 2002 general, and the 2006 primary and general.
Their 892 races were transcribed from the page images. "How it was checked" says how far those numbers can be trusted.

**School boards, cities, villages and county offices are not here.** The state's books do not report them.

One row per candidate × jurisdiction, 32,477 rows.

| column | meaning |
|---|---|
| `election_date`, `election_type` | as in the other datasets |
| `race_id` | one race in one election, for example `2022-11-08-lower-loup-natural-resources-district-subdistrict-5` |
| `office` | the kind of board, one of the seven above |
| `board`, `board_as_printed` | the board, with one spelling for all years, and the book's heading |
| `district`, `district_as_printed` | the seat, and the whole label printed over the table. `At Large` where the book says so |
| `term` | the length of the term, where the book prints it with the race (below) |
| `vote_for` | how many candidates a voter could choose, where the book says so. Blank means the book does not say, not "one" |
| `seats` | how many candidates are elected, where the book says so. Blank means the book does not say |
| `is_recount` | `True` where the book labels the numbers as a recount |
| `jurisdiction`, `jurisdiction_type` | county name (`county`), or `Total` (`race_total`) |
| `candidate`, `candidate_as_printed` | the name without and with labels such as "(Write-In)" |
| `party` | `Write-In` or `By Petition` where printed. Otherwise blank: these offices are nonpartisan |
| `is_write_in` | `True` for "Write-In Scatterings", which counts write-in votes for no named person. Named write-in candidates have `party` `Write-In`, as in `race_results.csv` |
| `winner` | `True` or `False` in the 2022, 2024 and 2026 generals and the 2026 primary, the books that put a check mark next to winners. In the primary the mark means nominated. **Blank everywhere else; blank means unknown, not "lost"** |
| `votes` | votes for that candidate |
| `total_derived` | `True` on a `Total` row the book does not print. All are races in a single county, so the total is that county's number |

**Do not sum across `jurisdiction` without excluding `Total`.**

**Do not count races or votes without handling recounts** (see below).

## Uncontested races

* **In primaries, most races are missing on purpose.** The books usually list candidates without enough opposition under
  "Nominated without opposition", with no votes, and they are not in this file. That is why a primary has 9 to 49 races and a
  general has 250 to 391. There are exceptions: the 2000 primary prints votes for 26 candidates who ran alone, the 2002 primary
  for 22, and a few later primaries print one or two such races.
* **In generals, most races have one candidate:** 3,565 of 4,667. Those candidates still have votes.
* **Seats nobody filed for** ("No candidate filed") have no rows, unless the book prints votes for write-ins.
* **2000 general and 2004 general:** the books report no Educational Service Unit races.

## Judgment calls

* **Board names are standardized.** "Butler County Public Power District" and "Butler Public Power District" are one board,
  for example, and so are the versions with and without "Rural". `board_as_printed` has the original.
* **Southern Nebraska Rural Public Power District** (2000 and 2002) is stored as Southern Public Power District, the name from
  2004 on. The seats are numbered the same way and the same directors appear under both names.
* **Educational Service Unit No. 14** has races only in 2002. Its counties (Cheyenne, Deuel, Garden and Kimball) are in ESU 13's
  race in 2006.
* **The word for a seat is kept as printed.** The same board's seats can be a "Subdivision" in one book and a "District" or
  "Subdistrict" in another. This happens for Butler, McCook, Middle Loup, Norris, North Loup River, Northeast Nebraska,
  Northwest Rural, Polk County, Roosevelt, Seward County, South Central and Southwest power districts, the North Central Reclamation District,
  and the Learning Community ("Subcouncil" in 2026). Compare the numbers, not the words, when you follow a seat over time.
  The exceptions are KBR ("Rock County District", "Rock District") and Wheat Belt ("South Subdistrict"), whose seats are
  always stored as `Rock Subdivision`, `South Subdivision` and so on.
* **Districts are redrawn.** Norris Public Power District's Subdivision 6, for example, covers Gage, Saline and Seward
  counties in 2008, Lancaster in 2016 and Thayer in 2022. Howard Greeley's seats have different numbers in 2000 and 2006: Dale
  Kluthe holds Subdivision 1 in 2000 and Subdivision 2 in 2006.
* **Seward County Rural Public Power District, 2006 general:** the book's label is "District Five - At Large". It is stored as
  `District 5`; OpenElections calls it at large.
* **`term` is filled only when it is printed with the race.** Some books state the usual term once, for a board or a whole
  section ("Six Year Term", "Term Length: Four years, unless otherwise stated"). That is not copied to each race. One board can
  have two races for the same seat in one election, a full term and a two-year vacancy.
* **`vote_for` and `seats` stated once for a section are copied to its races.** This applies to the 2024 and 2026 books and to
  the Learning Community. A Learning Community voter chooses one candidate, and two are elected.
* **Most districts split counties.** A county's votes are often from part of the county, so do not divide them by the county's
  ballots cast.
* **Names are not merged across years or offices.** "Rodney Garwood" and "Rodney V. Garwood", for example, held
  the same ESU 1 seat. Some people
  run for two boards in one election.
* **Winners are not worked out from the votes.** The books print winners in bold in every year. Bold type is not captured.
* **Ties.** Two races in the scanned books ended even. 2002 general, Howard Greeley Rural Public Power District, Subdivision 4:
  Jim Hirschman and Robert Dvorak had 348 each after a recount, and the book says the Canvass Board declared Hirschman elected by
  drawing. 2006 general, Upper Republican NRD, Subdistrict 10: Greg Pelster and Brett Bullock had 151 each.
* **Write-ins in the 2000 books.** The community college races have a "Write In" column, kept with `is_write_in` `True`. In the
  2000 primary, Southeast Community College District 1 has only that column.
* **Spelling slips in the scanned books' labels** ("Sundistrict Four", "Subdivison Five", "North Subdivison" in 2002) are corrected in
  `district_as_printed`.

## Recounts

`is_recount` is `True` for 14 races, and their `race_id` ends in `-recount`.

Four were counted twice in the book, so **both counts are in the file. Drop one**:

| race | first count | recount |
|---|---|---|
| 2012 general, Omaha Public Power District, Metropolitan Subdivision | Cavanaugh 87,903, Dodge 58,247, Mills 46,268, Barrett 58,351 | 87,903, 58,252, 46,268, 58,364 |
| 2012 general, Papio-Missouri River NRD, Subdistrict 3 | Frost 9,960, Clark 9,929 | 9,960, 9,934 |
| 2012 general, Southeast Community College, At Large | Garver 62,916, Ottmann 63,315 | 62,913, 63,314 |
| 2020 general, Lower Platte North NRD, Subdistrict 5 | Hannah 9,820, Lawrence 9,821 | 9,819, 9,821 |

For the other ten the book prints only the recounted numbers, so **keep them**: 2002 general, Upper Niobrara
White NRD, Subdistrict 5, Howard Greeley Rural Public Power District, Subdivision 4, and KBR Rural Public Power District, Rock
Subdivision; 2008 primary, Nebraska Public Power
District, Subdivision 9; 2010 primary, Lower Loup NRD, At Large; 2014 primary, Upper Big Blue NRD, Subdistrict 4; 2014 general,
Lower Elkhorn NRD, Subdistrict 1, Metropolitan Community College, District 1, and Omaha Public Power District, Subdivision 2;
2024 general, Dawson Public Power District, Dawson Subdivision.

## Problems in the state's books

All numbers are kept as printed.

**Totals that do not match the counties.** I can't tell from the book which number is wrong.

| election | race | candidate | counties add to | printed total |
|---|---|---|---|---|
| 2000 primary | Western Community College, District 2 | Write In | 1 | 0 |
| 2000 general | Western Community College, District 2 | Dennis W. Miller, Jr. | 6,138 | 6,136 |
| 2000 general | Wheat Belt Public Power District, North Subdivision | Paul D. Robinson | 542 | 562 |
| 2004 general | Northeast Community College, District 3 | Betty J. Curry | 7,327 | 8,327 |
| 2004 general | Middle Republican NRD, At Large | Mary J. Robinson | 2,864 | 2,870 |
| 2012 general | Wheat Belt Public Power District, South Subdivision, 4-year term | Brian Zimmerman | 1,129 | 1,229 |
| 2016 general | Northeast Community College, District 4 | Gene L. Willers | 9,804 | 9,814 |
| 2016 general | Lower Platte South NRD, Subdistrict 1, 2-year term | Scattering Write In | 148 | 132 |
| 2016 general | Upper Niobrara White NRD, Subdistrict 1 | Rich Zochol | 9,137 | 8,723 |
| 2016 general | Twin Loups Reclamation District, Subdivision 3 | Donald E. Hughes | 265 | 235 |

Zochol's printed total, 8,723, is also the total printed for Subdistrict 2 just below it.

**Votes that appear to be doubled:**

* **2002 general, Lower Niobrara NRD, Boyd County, all seven races.** Boyd has 1,022 to 1,252 votes in each, but only 992 people voted
  in the county. All seven numbers are even, and halved they are 511 to 626, in line with Boyd's 653 votes for Northeast Community
  College. Boyd's other results in the book look normal. The printed totals include these votes. To correct for it, halve
  Boyd's votes and take the same amount off the race total. All seven candidates ran alone, so no result changes.
* **2000 primary, Dixon County.** Every Dixon number in this book appears to be doubled (see `race_results.ERRATA.md`). Here that
  means Northeast Community College, District 3 (Curry 2,456, Write In 16) and At Large (McIntosh 2,092, Write In 10); 1,529 people
  voted. The same correction applies.

**Other numbers and labels that look wrong:**

* **2000 primary, Mid-Plains Community College, Hooker County:** in District 3, Louis Stithem has 0 votes and "Write In" has 118. In
  every other county Stithem has all the votes, so the two columns may be swapped.
* **2000 general, Nebraska Public Power District, Subdivision 5:** Darrell Nelson, who ran alone, has 0 votes in Thomas County.
  The race's counties add to the printed total without Thomas.
* **2012 general, Nebraska Public Power District, Subdivision 11, Wayne County:** 4,233 votes, but only 3,712 people voted in
  Wayne County. The race's counties do add to its printed totals.
* **2004 general, Northeast Nebraska Public Power District:** two races are both headed "Subdivision One", with different
  candidates (book pages 65 and 66). The second has `-2` at the end of its `race_id`. The book doesn't say how they differ.
* **2012 general, Perennial Public Power District:** the race labeled Subdivision 2 has Hamilton and York counties. In every
  other year those are Subdivision 1, and Subdivision 2 is Clay and Fillmore. The label is probably wrong.
* **2012 primary, Omaha Public Power District, Metropolitan Subdivision:** 97,286 votes from 75,277 Douglas County ballots.
  Voters could choose two, as the 2012 general book says. The primary book doesn't, so `vote_for` is blank.
* **2008 general:** OpenElections' precinct file has 4,703 votes in Dodge County for William Taylor (Lower Platte North NRD,
  Subdistrict 3). The book has 4,704.

## Ballot mistakes the books report

These come from the "Reported Problems" pages. The votes are as certified, so **the results below may not reflect what
voters would have done**.

**Changed the result, or could have, according to the book:**

* **2014 primary, Upper Big Blue NRD, Subdistrict 4, York County:** 1,056 voters did not get the race, and the margin was 18
  votes. The book says the error "impacted the outcome of the election". The recount also left out ballots without a poll worker's initials. The book prints the recount (Boehr 3,004, Roesler
  2,563, Ulmer 2,539) in the results. The first count was 3,422, 2,852 and 2,870.
* **2024 general, Dawson Public Power District, Dawson Subdivision:** ballots said "Vote for ONE" when voters could choose two.
  It affected 61 voters, and the margin was 20. The book says those voters "could have impacted the outcome".

**Others:**

* **2000 primary:** in one Douglas County precinct (9-7), 78 voters did not get a nonpartisan ballot. The book says Metropolitan
  Community College District 1 was affected: 17 votes separate second and third place (Olsen 3,186, Evans 3,169).
* **2000 general, Wheat Belt Public Power District, South Subdivision:** the Deuel County clerk gave the race to every voter in the
  county, not only the 317 who lived in the district. **The book reports Deuel as 0; that is not a count of votes.** It says 317
  votes could not have changed the result (Morgan 659, Freeman 300).
* **2006 primary, North Platte NRD, Subdistrict 2:** the race was left off Sioux County's ballot, so Sioux has 0 votes. The book
  says 53 voters were affected, too few to change the outcome.
* **2002 primary:** Hayes County left the Mid-Plains Community College board off its ballot and Banner County left off the
  Western Community College board. Both races were unopposed.
* **2004 general:** in Howard Greeley Rural Public Power District, 25 votes for Rassmussen were reported as 125 on election
  night. The book has the corrected number.
* **2008 general:** Furnas County left Ron Schoneberg off the ballot for ESU 11, District 7.
* **2010 general:** Gage County left Nebraska Public Power District Subdivision 8 off 456 early ballots; 419 replacements were
  counted. Furnas County gave all voters both Subdistricts 1 and 2 of the Lower Republican NRD; a later certification removed
  the improper votes.
* **2014 general:** Dodge County (Cuming County Public Power District, Subdivision 2) had 40 voters without the race, with a
  margin of 69. There were also errors in Saline County (Lower Big Blue NRD, Subdistrict 3), Sioux County (Upper Niobrara
  White NRD, Subdistrict 5 and At Large) and Valley County (Loup Valleys Rural Public Power District, At Large).
* **2020 general:** Cedar County left Timothy Miller off the ballot for Northeast Community College, At Large. Miller lost
  21,905 to 30,799; Jeff Scherer had 3,798 of those votes in Cedar County. Hitchcock County misprinted how many to vote for in
  Southwest Public Power District, Subdivision 2.
* **2022 general:** Dodge County left Doug Shuster (Lower Platte North NRD, Subdistrict 7) off early ballots, and 208 were not
  corrected; the margin was 2,014. Platte County left off Loup River Public Power District, Subdivision 3; 78 replacement
  ballots were not returned, and the margin was 393.
* **2024 general:** Gage County left Lower Big Blue NRD, Subdistrict 1, off 32 of 41 ballot styles (2,396 voters).
* **2026 primary:** Washington County put Learning Community Subcouncil 1 on every ballot style.
* **2026 general:** Butler County left ESU 7, District 7, off 9 of 11 ballot styles (666 voters). Dundy County left the
  Upper Republican NRD At Large race off 6 of 13 (591 voters).

## How it was checked

Every run of `extract_local.py` checks these, and writes nothing if one fails without a listed explanation:

* each candidate's counties add to the printed total
* in the 23 books with a text layer, every number on the pages ends up in the data, apart from page numbers, dates and numbers in labels
* every race has a board and a district, and no county, candidate or `race_id` appears twice
* no county has more votes than its ballots cast times the number of votes allowed
* in the books with check marks, the marks are on the candidates with the most votes, and in the generals there are as many
  marks as seats

I also made these checks once:

* **An independent source, 2006 general.** All 2,199 county votes that
  [OpenElections](https://github.com/openelections/openelections-sources-ne)' copy of the state's precinct file has for these
  races, added up by county, equal the transcribed numbers. The seats match too, apart from the Seward County label above. Twelve
  more are zeros with no row in that file.
* **An independent source, 2008 general.** All 1,767 county votes were compared with
  [OpenElections](https://github.com/openelections/openelections-data-ne)' precinct file, added up by county and matched on board,
  seat and candidate. 1,738 agree. In 28 the book prints a zero and OpenElections has no row. One differs, by one vote
  (above). OpenElections has no votes in these races that are missing here. **The other 26 elections have no independent
  check.**
* **The transcribed books.** Every number was read by eye from an enlarged page image and compared with seven automatic (OCR)
  readings of the same page. Where no OCR reading agreed, the number was looked at again or is confirmed by its printed total. Races in one county
  have no printed total to add up to: 266 of the 892. They rest on that double reading alone, except the 89 in the 2006 general,
  which OpenElections confirms. Weakly read ones were looked at a second time. Names were compared with the OCR and with other years.
* **Repeated pages.** The PDFs for 2000 hold three copies of each book. The copies are identical, and only the first is used.
* **Completeness.** Every board in each general book's contents list, except the 2000 book's, has races here, or the book prints that nobody filed (six
  cases, looked up on the page). Many boards in the primary contents have no races here. No numbers on those pages were left
  unread, so they had no vote tables. I found no contents list in the 2000 general book; every page of its local section (PDF pages
  38 to 92) has races here.
* **Primary against general.** In 183 seats with votes in both, the general election candidates all come from the primary, apart
  from one spelling, one changed surname and two boards that had a two-year and a four-year race for the same seat.
  In the 111 seats that involve a scanned book, there are two surprises: Keith Harvey (2000, Northeast Community
  College, District 2, a declared write-in) was not in the primary, and in Lower Platte South NRD Subdistrict 8 (2000), Dale Flowerday ran alone although
  Dale Watermeier had led the primary.
* **District labels.** Each seat's counties were compared with the elections before and after it. Twelve had no county in
  common with their neighbors. I looked at those: the labels match what the book prints, and only Perennial's looks like
  the book's mistake.
* **Page images.** Every table on three pages (2008 general p. 48, 2010 general p. 58, 2020 general p. 64), and the Norris
  and ESU 1 tables on ten more, were compared with the finished data by eye. All match. The ten mismatched totals were also
  confirmed on the page.

A wrong district label or candidate name that breaks none of these would not have been caught.

## How to rebuild

`python3 extract_local.py` (about 10 seconds). `--list` prints every race.
