# Annotation protocol, version 1

You decide; the programme records and checks. The allowed values stand in `config/annotation_schema_v1.csv`.

## What is annotated

A **unit** is one place in one text version, for example `AU-AT-JSJ-1:7767-7769`. RUN-C008 gives 1,384 units. 1,272 of them count; the other 112 lie inside a longer form or are a second form of the same entry. JSJ-PDF and JSJ-RTF share their units, because they hold the same text.

You can add places that the search did not find, in the sheet New places. They are always counted apart from the matches.

## Principles

- A match is not yet a valid occurrence.
- A valid occurrence is not yet figurative.
- A figurative expression is not yet a metaphor.
- A semantic category is not a mechanism. A literal expression can have a category too.
- A programme proposal is not your interpretation.

## Steps

| Step | Dimension | Answer | Needs |
| --- | --- | --- | --- |
| 1 | `lexical_validation` | `valid` or `not_valid` | nothing |
| 2 | `contextual_sense` | your words | `valid` |
| 3 | `literal_figurative` | `literal`, `figurative` or `both` | `valid` |
| 4 | `figurative_mechanism` | `metaphor`, `simile`, `metonymy`, `synecdoche`, `personification`, `symbol`, `idiom` or `other` | `figurative` or `both` |
| 5 | `semantic_category` | one or more of the 12 categories; `not SPACE` rejects one | `valid` |
| 6 | `cross_version` | `corresponds`, `modified`, `missing` or `not_comparable`, for each other text | `valid` |
| 7 | `theoretical_interpretation` | your words, with the framework | `valid` |

Claude proposed the list of mechanisms, and you have not approved it yet. To change it, edit the rows for `figurative_mechanism` before the first import. Later, only add values.

## State of a decision

| State | Meaning |
| --- | --- |
| `provisional` | Your present view |
| `verified` | You have checked this decision yourself |
| `unresolved` | You looked at it and it is still open. Say in the note what is missing |
| `withdrawn` | An earlier decision no longer holds. The history keeps it |

A rejected candidate is a unit with `lexical_validation = not_valid`. It needs a note. A later step cannot be verified while the step it rests on is provisional.

## Working with the workbook

1. Export: `python run.py annotate-export local/workbooks/part1.xlsx --text AT-JSJ-1 --limit 100`
2. Fill in the yellow cells. A blank cell changes nothing.
3. In Start here, enter your name, the date and `yes`.
4. Check: `python run.py import local/workbooks/part1.xlsx --dry-run`
5. Import: the same command without `--dry-run`.

Rows with a problem are listed and not imported. Correct them, save the file and import it again. Rows that were already imported and not changed are skipped. If a place got a newer decision in the meantime, export it again.

`decision_state` applies to the whole row. If your answers differ in certainty, copy the row and split the answers.

Choose places with `--text`, `--term ST-090`, `--status unresolved` and `--limit`.

## Revision

Export the unit again, enter the new answer and import. The new decision replaces the old one, and both stay in the history. Do not edit the CSV files: `validate` detects changes made outside an import.

## Records

| File in `data/annotations/v1` | Content |
| --- | --- |
| `units.csv` | The 1,384 places. Never changes |
| `manual_units.csv` | Places you added |
| `annotation_events.csv` | Every decision with reviewer, date and the decision it replaces |
| `annotation_batches.csv` | Every import, with the fingerprint of the workbook |

The 35 expressions and ten spans of the validation sample keep their own history in `data/track_b`. The workbook shows the earlier record beside the same place. It is never copied into the new store.
