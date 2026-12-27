# Database and workbook schema

The project stores its data as CSV files. They can be opened anywhere, and each new decision is a new line. `docs/DATA_DICTIONARY.md` lists the columns.

## Tables and links

```
data/originals ── config/sources.csv ── data/track_b/corpus_ids.csv (passages FC-…)
                                                │
outputs/RUN-C008/raw_matches.csv (RM-…)         │
        │                                       │
derived/…/position_linkage.csv (AT-…:start-end) │
        │                                       │
data/annotations/v1/units.csv (AU-AT-…) ────────┘
        │
annotation_events.csv (AN-…) ── annotation_batches.csv (AB-…)
```

| From | Column | To |
| --- | --- | --- |
| `units`, `manual_units` | `sentence_id` | `corpus_ids.corpus_id` |
| `units` | `match_ids` | `raw_matches.match_id` in RUN-C008 |
| `units` | `term_ids` | entries of Dictionary V1.2 |
| `units` | `sample_expression_ids` | `track_b/expressions.expression_id` |
| `annotation_events` | `unit_id` | `units` or `manual_units` |
| `annotation_events` | `batch_id` | `annotation_batches` |
| `annotation_events` | `supersedes` | an earlier event for the same unit, dimension and slot |
| `annotation_events` | `slot` | a category, a text version or a framework, depending on the dimension |
| `span_reviews`, `alignment_reviews` | `import_id` | `runs/imports` |

The older tables are defined in `migrations/001_stage5_additive.sql`. `check-schema` tests them in a temporary database.

## Which folder can change

| Folder | Rule |
| --- | --- |
| `data/originals`, `data/track_a`, `data/legacy` | Fixed |
| `outputs/RUN-S…`, `RUN-C001` to `RUN-C008`, `derived`, `review` | Fixed; the acceptance log may grow |
| `data/track_b`, `data/runs`, `data/annotations/v1` | Rows are added at the end, only by an approved import or a run |
| `outputs/RUN-V…`, `RUN-R…`, `RUN-I…` | A new folder for each run |
| `local` | Your working files; never packaged |

`data/integrity/protected_files_v1.csv` holds the registered fingerprints. Every new run and import checks them first and stops if one differs.

## Workbooks

| Workbook | Made by | Sheets | Goes to |
| --- | --- | --- | --- |
| Annotation | `annotate-export` | Start here, Annotation, Cross-version, New places | `data/annotations/v1` |
| IMP-002 | exists in `review/pending` | Start Here, Unresolved Cases, Flagged Metaphors, Categories, Reading Links, Other Metaphors, Lists | decision tables in `data/track_b` |
| Figurative spans | exists in `outputs/RUN-S006/review` | Start here, Spans | `span_reviews` |
| Alignments | exists in `outputs/RUN-S006/review` | Start here, Alignments | `alignment_reviews` |

One command, `import`, recognises all four by their sheets.
