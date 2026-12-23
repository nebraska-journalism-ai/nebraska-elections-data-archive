# ERRATA: `candidates.csv`

Read this before using the dataset. It says how names were grouped into people and where the grouping could be wrong.

## What the dataset is

`race_results.csv` keeps every candidate's name as the book prints it, and the same person can be printed several
ways. This file links those spellings: 1,584 rows for 1,488 people. It covers `race_results.csv` only, not judges or
local contests. Unnamed write-in rows are left out.

One row per printed name, except that a name used by two people has one row for each of them.

| column | meaning |
|---|---|
| `candidate` | the name exactly as in `race_results.csv` |
| `person_id` | the same for every spelling of one person |
| `display_name` | one spelling chosen for display, usually the most recent. For a ticket, the first person on it |
| `offices`, `parties` | everything this printed name ran for, and the parties printed with it |
| `first_year`, `last_year`, `races` | when this printed name appears, and in how many races |
| `spellings` | how many printed names share the `person_id` |
| `needs_review` | `yes` if the grouping is a guess nobody has confirmed |

## Joining to `race_results.csv`

**Match on the name and the year**, not the name alone. Three names, Lee Terry, Paul Burke and Michael Jacobson, each
belong to two people, and a join on the name alone would count their votes twice. Match `candidate`, and require the year of
`election_date` to fall between `first_year` and `last_year`. Every named candidate row then matches exactly one person.

## How names were grouped

1. Names that are the same without punctuation, middle initials, nicknames in quotes and suffixes such as "Jr."
2. Names with the same last name, a matching or common short first name (Dave, David), and an office in common.
3. Tickets for President and Governor, by the first person on the ticket. Running mates have no `person_id` of their own.

Groups from rule 2, groups where only some spellings have a suffix, and groups whose spellings share no office were
marked for review. In December 2026 the archive's maintainer settled all of them: 36 groups are one person each, and
the exceptions are below. The decisions were not checked against outside records. No row is marked `yes` now; a new
spelling added later may be.

## Different people with similar names

| name | separate people |
|---|---|
| Lee Terry | the 1976 U.S. House candidate, and the one of 1998-2014 |
| Paul Burke | U.S. House District 3 in 1940-1946, and 9 write-in votes in District 1 in 1988 |
| Michael Jacobson | Legislature District 49 in 2008, and District 43 in 2012. The second is Mike Jacobson of District 42 (2022-2026) and shares that `person_id` |
| Tony Raimondo, Tony Raimondo Jr. | U.S. Senate in 2008, and University Regents in 2012 |

Other pairs kept apart are listed under `DISTINCT` in `build_candidates.py`.

## Open questions

* Groups made by rule 1 where the spellings share an office were never marked for review, so two people with the same
  name could still be combined. The reverse is possible too: one person whose spellings no rule connects has two ids.

## Corrections

Do not edit the CSV. `build_candidates.py` rewrites it. Decisions are recorded there in `DISTINCT`, `SPLIT_NAME` and `CONFIRMED`.
