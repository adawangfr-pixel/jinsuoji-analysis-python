# Change log

## 1.0.0 (2026-12-27): research phase

### Added

- `run.py`, the one entry point, with `setup`, `status`, `all`, `show`, `annotate-export`, `import`, `imp002-export`, `imp002-check`, `compare-versions`, `report` and `validate`.
- Annotation store in `data/annotations/v1` with 1,384 units from RUN-C008. It holds no decision yet.
- Annotation workbook, guarded import of IMP-002, and import of the span and alignment workbooks.
- Cross-version comparison (`RUN-V001`), research report (`RUN-R001`) and IMP-002 check (`RUN-I001`).
- Rebuilding of the complete texts on a new computer, checked against RUN-C002 byte for byte.
- `protected_files_v1.csv`: registered fingerprints of the accepted state.
- Public package without any passage of the texts: `tools/make_package.py --public`.
- Tests 20 to 22.

### Changed

- Gates 5F, 5H and `annotation` are open, as the author's master task orders. 5E stays closed.
- Two older tests: the gate test expects 5F and 5H to be open, and one test allows decisions that are added later. All test copies start from the registered data, so your own imports do not make tests fail.
- `counts.py` also finds the texts in the local folder. `workbooks.py` uses the first free import number, so IMP-002 stays reserved.

### Not changed

Originals, Track A, decision tables, dictionaries, runs S005 to C008, derived statistics, reviews and the acceptance log. No search was run, and nothing was imported.

## 2026-12-27: acceptance by the author

- Ada Wang formally accepted RUN-C008 as a lexical candidate search run, and the derived statistics for RUN-C006, RUN-C007 and RUN-C008.
- Totals of RUN-C008: 1,543 `source_record_matches` and 1,272 `unique_text_matches` (1,013 Chinese and 259 English, reported separately).
- 寂寂 stays a lexical candidate with an undecided interpretation. Its evidence statuses for the PDF and RTF records are unchanged.
- RUN-C006, RUN-C007, RUN-C008 and Dictionary V1.2 are immutable. Stage 5E stays closed, and IMP-002 stays open for the author's review.
- Record: `review/stage5D/author_acceptance_RUN-C008_2026-12-27.md` and `review/author_acceptance_log.csv`. No search or calculation was run.

## 2026-12-27: post-run statistics (programme version unchanged)

- `derived/unique_text_statistics_C006-C008`: source-record counts and unique-text counts for RUN-C006, RUN-C007 and RUN-C008, calculated from the stored files. The script stands in the same folder.
- Tests in `test_19_derived_statistics.py`. No search was run, and no run, report, dictionary or older test was changed.

## 0.11.0 (2026-12-27): Dictionary V1.2

### Added

- `dictionary_v12.py`: builds Dictionary V1.2 from V1.1 and `review/stage5D/dictionary_v1_2_changes.csv`. V1 and V1.1 are unchanged.
- 寂寂 is an approved lexical candidate without a category. `evidence_places` records what was checked at each place.
- `match_types` separates independent 恨, approved compounds and 恨 inside a longer expression.
- `review/stage5D/dictionary_decision_log.csv`: all changes since V1 in one log.
- `RUN-C008`: search with V1.2. A place that comes back after a break gets its old match ID.
- Tests in `test_18_dictionary_v12.py`. No older test was changed.

### Not changed

Track A, decision tables, IMP-002, original files, RUN-C006, RUN-C007 and all earlier runs. Stage 5E stays closed.

## 0.10.0 (2026-12-27): Dictionary V1.1

### Added

- `dictionary_v11.py`: builds Dictionary V1.1 from V1 and the closed list `review/stage5D/dictionary_v1_1_changes.csv`. Each change names the author's decision. V1 and its file are unchanged.
- `rundiff.py`: details of a match (complete phrase, construction, possible sense), damaged text, excluded places, and the comparison of two runs place by place.
- Options `--version` for `dictionary`, and `--dictionary` and `--compare` for `candidates`. Without them both commands work as before.
- `RUN-C007`: first run with Dictionary V1.1. A place that also stands in RUN-C006 keeps its match ID.
- Tests in `test_17_dictionary_v11.py`. No older test was changed.

### Not changed

Track A, decision tables, IMP-002, original files, RUN-C006 and all earlier runs. Stage 5E stays closed.

## 0.9.0 (2026-12-27): Stage 5D

### Added

- `dictionary_v1.py` and the command `dictionary`: read the approved decision workbook and the closed list of search forms, check them and write `config/dictionary_v1.json`.
- `candidates.py` and the command `candidates`: find the approved forms in the sentences of a Stage 5B run (`RUN-C006`). Every match is a `raw_match`.
- `review/stage5D/search_forms_v1.csv` and `search_compounds_v1.csv`: the approved scope of each entry as single forms.
- 24 tests in `test_16_candidates.py`.

### Changed

- Stage gate 5D is open, as the author ordered. Four older tests checked that 5D is closed. They now check 5E, the next closed stage. No other older test was changed.

### Not changed

Track A, decision tables, IMP-002, original files, Stage 5A to 5C code, earlier runs, the delivered dictionary workbook and the audit workbook.

## 0.8.0 (2026-12-27): after Gate 4

### Added

- Track A: 32 approved records in the new table `example_records`, entered as `TA-002` in the additions log. Example 27 stays unresolved.
- `tracka.py`, the only way into Track A. It accepts approved addition IDs only, never opens an earlier table for writing, and adds one row to the log.
- `gate4`: import report, final register, dictionary workbook for the author's decisions, note on madness, and name variants (`RUN-C005`).
- Search rules SV-03 to SV-09 for misread names in `YN-PDF` and `GC-PDF`, approved for search only.
- `review/stage5D`: plan and draft configuration for Stage 5D. No programme file reads them.

### Changed

- The Track A manifest lists the new table and the new state of the log.
- The dictionary has four evidence classes. IDs, terms and quotations are the same as in RUN-C004.
- A new frequency run would also use the new name rules, including those for English. RUN-C003 is kept as it was.
- Passages with a misread name get a note about the rule in new segmentation runs. Text, positions and IDs are the same.

### Not changed

Seven earlier Track A tables except for the added log row, all decision tables, the 12 categories, earlier runs and original files. `candidate_terms` is empty, and Stage 5D is closed.

## 0.7.0 (2026-12-26): Stage 5G

### Added

- `dissertation`: register of the 32 examples, evidence register and proposed search dictionary (`RUN-C004`). All of it is a proposal for review.
- Input files in `review/stage5G`: which sentences and terms were chosen, and why.
- Review list for 14 possible misreadings of the name in `YN-PDF` and ten in `GC-PDF`. None is applied.

### Changed

- `GC-PDF` has a quality warning. The warnings of all sources stand on the first sheet of every new report on the complete texts.
- Documentation: the 14,581 records of `RUN-C002` are 2,506 paragraphs and 12,075 sentences.
- Stage gate 5G is open. 5D, 5E, 5F and 5H stay closed.

### Not changed

Track A, all decision tables, the search dictionary, the approved search variants, earlier runs and original files. `example_records` does not exist yet, and `candidate_terms` is empty.

## 0.6.0 (2026-12-26): Stages 5B and 5C

### Added

- `segment`: chapters, scenes, paragraphs and sentences of the complete texts, with permanent IDs (`RUN-C002`).
- `count`: characters, segmented Chinese words, English words and the 23 existing keywords (`RUN-C003`).
- Two search variants in `settings.toml`: 银梯 to 银娣 in `YN-PDF`, and 包皮 to 包 in `JSJ-PDF` and `JSJ-RTF`.
- Rows in `corpus_ids` (14,581) and `corpus_links` (666).

### Changed

- Paragraphs of `JSJ-PDF`, `GC-PDF` and `YN-PDF` are found by the indent of the line. The earlier rule missed most paragraphs of `GC-PDF`. The validation sample keeps its own rule.
- `corpus_sources`: all rows are marked as approved by the author.
- Stage gates: 5B and 5C are open. 5D to 5H stay closed.

### Not changed

Original files, Track A, all decision tables, IMP-001, the IMP-002 workbook, earlier runs, existing IDs, tokenisation and the search dictionary.

## 0.5.0 (2026-12-26): Stage 4.1 and Stage 5A

### Corrected

- **Markings.** Stage 4 said that all 304 markings agree with the register. That mixed three questions, which are now reported separately. The complete text could be compared for 195 markings only.
- **Marking comparison.** Page, type, colour, date, user and note are now compared. Before, only the text and the note were.
- **Frequency labels.** The rate column is now `sample_passage_rate`, with its denominator, unit and denominator type.
- **Charts.** Chinese and English samples have separate charts.
- **Position of FS-007.** RUN-S005 gave its position inside the paragraph. New runs give the position in the whole chapter file. The span and the stored table are unchanged.
- **`YN-PDF`.** Stage 4 called this file scanned and unread. It has a text layer made by recognition software, and Stage 5A reads it.

### Added

- Review workbooks for 10 spans and 12 alignments. All answers are blank.
- Migration 001: eight new tables; a ninth is defined for Stage 5G.
- Stage 5A command `prepare-sources`, and run `RUN-C001`.
- Approval gates in `settings.toml`. Stages 5B to 5H are closed.
- One extraction rule (`YN-PDF`) and one known issue (KI-17, unreadable speech in `JSJ-V2`).
- Tests that run Chinese segmentation without the original files, and an option that treats a skipped test as a failure.

### Not changed

Original files, Track A tables, all decision tables, IMP-001, the IMP-002 workbook, `RUN-S005`, existing IDs, tokenisation, the search dictionary and all raw counts.

## 0.4.0 (2026-12-26): Stage 4

Modular programme for the validation sample; `RUN-S005`.
