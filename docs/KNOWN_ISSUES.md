# Known issues and open research decisions

The software is complete. The linguistic research is not: no place of the complete texts has a decision yet.

## Decisions that only you can make

| Case | Number | Where |
| --- | --- | --- |
| Accepted matches without review | 1,272 | Annotation workbook |
| Sample expressions without a verified decision | 35 | IMP-002 |
| Changes already filled in from your message | 9 | IMP-002; please check them |
| Figurative spans of the sample | 10 | Span workbook |
| Alignments of the sample | 12 | Alignment workbook |
| List of figurative mechanisms | 1 | `config/annotation_schema_v1.csv`; proposed by Claude |
| Dissertation example 27, claim CL-A-04 | 1 | Needs the 2005 Harbin edition |
| 寂寂 in a printed edition | 1 | Not checked |
| Row-by-row review proposals for RUN-C006 | 1,334 rows | Your own workbook. They are not copied into the annotation |

## Limits of the material

- **One English version.** Only *The Golden Cangue* is registered, so English versions cannot be compared. Register a second file, and the overview will say that a comparison is possible. The comparison itself would then have to be added.
- **JSJ-PDF and JSJ-RTF** lack several passages, two of them longer than 400 characters. The 14 counted matches that only JSJ-V2 has lie in these gaps.
- **JSJ-V2** has two damaged speeches. **YN-DOCX** lacks phrases and all quotation marks. **GC-PDF** and **YN-PDF** have reading errors.
- The edition of JSJ-PDF, JSJ-RTF, GC-PDF and YN-DOCX is unknown.

## Limits of the methods

- **Chinese-English proposals** can be wrong at every grade. In the test, 143 of 153 sentences led into the right quotation. That test covers the passages quoted in the dissertation and says less about the rest of the story.
- **`no_listed_english_form`** says nothing about a missing translation.
- **Places near the start or end of a chapter** can be `not_securely_aligned`.
- **Expressions without a listed form** are not found by any search. Add them by hand in the sheet New places.
- **Stage 5E is closed.** The programme does not look for 像, *like* or other markers.
- Two different places in one sentence cannot be joined into one unit. Annotate them separately and use the note.

## Technical notes

- The tests take about 10 minutes. `python -m pytest tests/test_20_units_and_text.py` runs one part.
- Excel must be closed while a workbook is imported on Windows.
- On Windows, long folder names can cause errors. Unpack the project near the top of the drive, for example `C:\jinsuoji`.
- The programme was tested on Linux only. The commands avoid system-specific features, but Windows and macOS were not tested.
