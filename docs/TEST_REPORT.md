# Test execution report, version 1.0.0

- Date: 2026-12-27
- System: Linux, Python 3.13. Windows and macOS were not tested
- Claude wrote both the programme and the tests. They are not an independent validation.

## Result

| Test run | Passed | Skipped | Failed |
| --- | --- | --- | --- |
| Complete test suite in the project | 291 | 0 | 0 |
| New installation from the zip, without your files | 149 | 142 | 0 |
| The same installation, with your files | 291 | 0 | 0 |
| `validate`: checks of the real data | 22 | 0 | 0 |

Skipped tests need your original files. Details: `CLEAN_INSTALL_TEST_REPORT.md`.

## What the 53 new tests cover

| Area | Examples |
| --- | --- |
| Corpus | The texts are rebuilt byte for byte; a changed text is refused; a place is found by ID or position |
| Units | 1,384 units, the same when built again; all 32 sample expressions found by search are linked |
| Annotation rules | No figurative decision without a valid occurrence; no mechanism for a literal expression; no verified step on a provisional one |
| History | Revision, withdrawal, unresolved cases; changes outside an import are detected |
| Workbooks | Dry run, import, second import, outdated workbook, wrong rows, missing approval, added places |
| IMP-002 | All 75 fields mapped; exact export; import in a test copy; four kinds of changed or unapproved workbook refused |
| Spans and alignments | Import, wrong rows, number IMP-002 stays reserved |
| Version comparison | Every Chinese position has one result; links agree in both directions; no claim without evidence |
| Statistics | Only decisions are counted; every table names unit and population; repeated runs are identical |
| Protection | A changed file stops every run and import |
| Publication | The public package holds no run of 25 Chinese characters or 15 English words from the texts |

All answers in the tests are invented and exist only in temporary copies.

## Checks of the real data

`python run.py validate` covers source integrity, stable IDs, missing records, duplicate records, offsets, the dictionary, annotation, cross-version links, reproducible statistics, and the separation of Track A and Track B.

## Found and corrected during the work

- The texts could not be rebuilt identically at first, because later search variants added warnings. The programme now uses the settings of the approved run.
- Matches in long gaps of a file were first reported as not alignable. They are now reported as `missing`, with the length of the gap.
- Tests depended on today's review state and would have failed after your first import. They now start from the registered data.
- English places showed no Chinese counterpart in the workbook. They now show the proposals from both Chinese copies.

## Remaining failures

None.
