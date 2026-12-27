# Architecture

## The project in one view

```
originals ─ setup ─ local texts ─┬─ compare-versions ─ RUN-V…
RUN-C008 ─ units ────────────────┤
Dictionary V1.2 ─────────────────┴─ annotate-export ─ workbook ─ your answers ─ import ─ annotation store
                                                                                              │
                                                          RUN-R… ─ report ────────────────────┤
                                                          checks ─ validate ──────────────────┘
```

`run.py` is the one entry point. Version 1.0 adds the research phase and reuses the earlier modules below.

| Module | Purpose |
| --- | --- |
| `localtext.py` | Rebuilds the complete texts in `local/`, checks them byte for byte, finds passages and positions, finds identical texts |
| `annotate.py` | Units, vocabulary, rules, append-only decisions and their audit |
| `annotation_books.py` | Annotation workbook: export and checked import |
| `imp002.py` | Field mapping, exact export, conflict check and guarded import of IMP-002 |
| `review_imports.py` | Import of the span and alignment workbooks |
| `textalign.py` | The two alignment methods. Knows nothing about the project |
| `versions.py` | Cross-version comparison, graded proposals, test against the dissertation examples |
| `research_report.py` | Statistics, open cases, source quality, provenance |
| `validate.py` | All checks in one place |
| `protection.py` | Fingerprints of everything that must not change |
| `workrun.py` | New run folders with provenance |

## Migration from version 0.11

- Nothing was moved or converted. Every file of the accepted state is still in its place.
- New data has new places: `data/annotations/v1`, `local`, and runs named V, R and I.
- New settings have version numbers in their names. `config/schemas.csv` is unchanged; new tables are described in `config/schemas_v1.csv`.
- Gates: 5F (alignment), 5H (reports) and `annotation` are open, as your master task orders. 5E, the automatic search for figure markers, stays closed. No module for it exists.

## Main decisions

| Question | Decision |
| --- | --- |
| Where do new decisions go? | Into a store of their own. The sample tables of Track B keep their history |
| What is the unit? | The textual position, so that JSJ-PDF and JSJ-RTF are not annotated twice |
| CSV or a database? | CSV. It can be read without the programme, and rows are only added |
| How are Chinese and English aligned? | By order, names and length, for each Chinese copy separately. Agreement between the two results gives the grade |
| Are *Jinsuo ji* and *Yuannü* aligned? | No. The second is a rewriting, and shared wording is too little evidence |
| When does an import stop? | When a protected file changed, or when approval, name or date is missing |

# Earlier stages

The programme is one Python package with small modules. Each reads defined tables and returns defined tables. Research content stays in CSV files; settings stay in `config`.

## Flow of a run

1. Verify originals, Track A and the decision history. Stop if anything changed.
2. Extract and normalise the texts, with a position map back to the source.
3. Build passages and sentence segments. Locate the original markings.
4. Match keywords and count, each source separately.
5. Compare the two *Jinsuo Ji* copies and list the cross-version alignments.
6. Read the decision history and derive the current status. Nothing is decided here.
7. Write tables, charts and the run report. Verify the originals again.

## Modules

| Module | File | Input | Output |
| --- | --- | --- | --- |
| Settings and paths | `config.py` | `settings.toml` | Project object; the command `run` refuses any scope but the sample |
| Tables | `tables.py` | CSV files | Reading, append-only writing, schema checks |
| 1. Sources | `sources.py` | `sources.csv`, originals | Fingerprints, inventory, integrity checks |
| 2. Extraction | `extract.py` | PDF, DOCX, RTF, TXT | Raw text, page notes kept apart, uncertainties |
| 2. Normalisation | `normalise.py` | Raw text | Normalised text, position map, list of excluded lines |
| 3. Passages | `passages.py` | Passage list, extracted text | Passages and segments with file, page and position |
| 4. Markings | `markings.py` | Register of 304 markings, originals | Three separate checks and overlap links |
| 5. Language | `language.py` | Text | Chinese and English tokens, counts and matching forms |
| 6. Frequency | `frequency.py` | Passages, dictionary | Raw matches, rates, word frequency, concordance |
| 7. Comparison | `compare.py` | Passages | Neutral differences, alignment report |
| 8. Decision history | `annotations.py` | Track B history tables | Current status, unified events, verified counts |
| 8. Workbook import | `workbooks.py` | Review workbook | New events, or a list of problems |
| 9. Figurative spans | `spans.py` | Span table and decisions | Span status beside the status of its words |
| 7, 9. Review workbooks | `review_sheets.py` | Spans, alignments, passages | Two Excel workbooks with blank answers |
| 10. Reporting | `report.py` | All tables | CSV, Excel, charts, run report, open cases |
| Pipeline | `pipeline.py`, `__main__.py` | Project | One complete sample run |
| Stage 5A | `corpus.py` | `corpus_sources.csv`, originals | Inventory, exclusions, sizes and comparison of copies |
| Stage 5B | `segment.py`, `fullcorpus.py` | Approved sources | Passages, permanent IDs, links, chapter and scene mapping, checks |
| Stage 5C | `counts.py` | Passages of a Stage 5B run | Frequencies in three separate units, raw and normalised |
| Stage 5G | `dissertation.py`, `stage5g.py` | Dissertation PDF, `review/stage5G` | Register of the 32 examples, proposed dictionary, variant review |
| After Gate 4 | `tracka.py`, `gate4.py` | RUN-C004, `review/stage5G`, passages of RUN-C002 | Track A addition, final register, dictionary workbook, name variants |
| Stage 5D | `dictionary_v1.py`, `candidates.py` | `review/stage5D`, passages of RUN-C002 | Dictionary V1, raw matches, overlap and review lists |
| Dictionary V1.1 | `dictionary_v11.py`, `rundiff.py` | Dictionary V1, decisions and changes in `review/stage5D`, RUN-C006 | Dictionary V1.1, details of matches, difference report |
| Dictionary V1.2 | `dictionary_v12.py`, `rundiff.py` | Dictionary V1.1, follow-up decisions in `review/stage5D`, RUN-C007 | Dictionary V1.2, kinds of match for 恨, evidence for 寂寂, difference report |
| New tables | `schema.py` | `migrations/001_stage5_additive.sql` | Empty tables; check of keys and references |

## Safeguards

- **Track A** can only grow through `tracka.py`, with an addition ID that the author approved in `settings.toml`. Its fingerprints are checked before and after a run.
- **History tables** only grow. The first bytes of each table are compared with a registered baseline.
- **Verification** counts only when given for an individual decision. Batches entered before that rule are listed in `settings.toml`.
- **Scope** other than `sample` raises an error in `run`.
- **Stages** run only when they are listed as approved in `settings.toml`.

## Design decisions

| Question | Decision |
| --- | --- |
| Word or phrase as metaphor? | Words keep their own status. A whole image is a figurative span with its own history. Neither changes the other |
| 懒怠 / languid | Kept as manual entries, outside keyword groups. The programme refuses `false_match` for them |
| Waning moon and full moon | Six spans in three sources, linked to the existing expressions |
| Glass and moon in *Yuannü* | One passage-level span linked to E-033, E-034 and E-035 |
| Word-level or passage-level categories? | Each category shows the level of its dissertation evidence: expression, passage or general |
| New fields for decision events | Earlier tables are unchanged. Evidence is stored in `event_evidence.csv`; `decision_events` joins everything |

## Known limits

- Paragraphs in the PDFs are detected from the layout. Page breaks in `JSJ-V2` can look like paragraph breaks.
- `YN-PDF` is read in Stage 5A. Its paragraphs are found by indent, which is less certain on a page image.
- Traditional and simplified forms are matched only for the pairs in `variants_zh.csv`.
- Rows and columns of a workbook are read as saved. The Check column must have been calculated by Excel or a similar programme.
- Track A holds the nine example records used in the sample. The other dissertation examples are still to be entered.
- The review workbooks for spans and alignments can be imported since version 1.0.
