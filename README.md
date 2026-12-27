# Jinsuo Ji: computational research project

This project reconstructs your 2022 dissertation (Track A) and supports the new computational study (Track B). It finds places, compares versions, records your decisions and counts them. **It never decides what is a metaphor.**

## Install

You need Python 3.11 or later. Open a terminal in this folder.

1. Install the packages:

   ```
   python -m pip install -r requirements.txt
   ```

2. Add your original files. They are not in this package. The programme checks them and rebuilds the complete texts on your computer, which takes about half a minute.

   ```
   python run.py setup "8. 金锁记文本.zip" --dissertation "03_03_Dissertation_details.pdf"
   ```

3. Check the result:

   ```
   python run.py status
   python run.py validate
   ```

If `python` is not found, try `python3` (macOS, Linux) or `py` (Windows).

## Everyday work

| Task | Command |
| --- | --- |
| See what is done and what is open | `python run.py status` |
| Get places to annotate | `python run.py annotate-export local/workbooks/part1.xlsx --text AT-JSJ-1 --limit 100` |
| Check a filled workbook | `python run.py import local/workbooks/part1.xlsx --dry-run` |
| Import it | `python run.py import local/workbooks/part1.xlsx` |
| Compare versions, write the report, run all checks | `python run.py all` |
| Look at a place in its context | `python run.py show AT-JSJ-1:7767-7769` |
| Get the IMP-002 workbook | `python run.py imp002-export local/workbooks/imp002.xlsx` |
| Check IMP-002 without importing | `python run.py imp002-check local/workbooks/imp002.xlsx` |

`python run.py --help` lists every command. `import` accepts all workbooks of the project.

## Read first

| Question | Document |
| --- | --- |
| How do I annotate? | `docs/ANNOTATION_PROTOCOL.md` |
| What is still open? | `docs/KNOWN_ISSUES.md` |
| How does IMP-002 work? | `docs/IMP002_INTEGRATION.md` |
| How is the programme built? | `docs/ARCHITECTURE.md` |
| What does a column mean? | `docs/DATA_DICTIONARY.md`, `docs/DATABASE_SCHEMA.md` |
| Which rules apply? | `docs/METHODOLOGICAL_NOTES.md` |
| Which tests were run? | `docs/TEST_REPORT.md`, `docs/CLEAN_INSTALL_TEST_REPORT.md` |

## Results in this package

- `outputs/RUN-C008`: the accepted lexical search. Its "Independent matches" are source-record counts.
- `derived/unique_text_statistics_C006-C008`: counts for unique texts. Read its `METHODOLOGY_NOTE.md` first.
- `outputs/RUN-V001/version_comparison_report.md`: comparison of the versions.
- `outputs/RUN-R001/research_report.md`: statistics and open cases.
- `outputs/RUN-I001/imp002_report.md`: fields and present answers of IMP-002.

## Test and debug

```
python -m pytest
python -m pytest tests/test_21_workbooks_and_reports.py
```

Tests work on temporary copies. They never change your data. To use a debugger, start `run.py` with the arguments of the command.

## What must stay private

`data`, `outputs`, `review` and `local` hold passages, contexts or personal review data. Do not publish them. `.gitignore` leaves them out, and this command makes a package without any passage of the texts:

```
python tools/make_package.py --public jinsuoji_public.zip
```

## Commands of the earlier stages

They still work and write new runs: `verify`, `run`, `prepare-sources`, `segment`, `count`, `dissertation`, `gate4`, `dictionary`, `candidates` and `check-schema`. You do not need them for the annotation. The accepted runs are never overwritten.
