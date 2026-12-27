# Schema changes for Stage 5

Migration `migrations/001_stage5_additive.sql` adds nine tables. It changes no existing table, column, ID or row, and it moves no data.

## New tables

| Table | Folder | Primary key | Must be unique | Refers to | State now |
| --- | --- | --- | --- | --- | --- |
| `corpus_sources` | `config` | `file_id` | | `sources.file_id` | Filled in Stage 5A, approved by the author |
| `candidate_terms` | `config` | `term_id` | term, language and category | `categories.category_code`, `lexicon.lexicon_id` | Empty until Gate 4 |
| `figure_markers` | `config` | `marker_id` | marker and language | | Empty until Stage 5E |
| `name_pairs` | `config` | `pair_id` | Chinese and English name | | Empty until Stage 5F |
| `corpus_ids` | `data/track_b` | `corpus_id` | record type and natural key | `sources.file_id`, `runs.run_id` | Filled in Stage 5B, passages only |
| `corpus_links` | `data/track_b` | `link_id` | both ends and relation | `runs.run_id`, and the tables named by the two type columns | Filled in Stage 5B |
| `span_reviews` | `data/track_b` | `span_review_id` | span and sequence | `imports.import_id`, itself; a span in `figurative_spans` or `corpus_ids` | Empty until the author approves an import |
| `alignment_reviews` | `data/track_b` | `alignment_review_id` | alignment and sequence | `imports.import_id`, itself; an alignment in `alignments` or `corpus_ids` | Empty until the author approves an import |
| `example_records` | `data/track_a` | `example_record_id` | example number and sequence | `additions_log.addition_id`, itself | 32 records, approved by the author, `TA-002` |

`example_records` was created on 2026-12-27 together with its entry in the additions log. The Track A manifest was updated once for these two files. `migrate` never creates this table.

## Relationships

- **Source to run:** every row of `corpus_ids` names a registered file and the run that first produced it.
- **Links:** `corpus_links` joins sources, passages, expressions, spans, markings and dissertation examples. The type columns say which table an ID belongs to. The programme checks these IDs, since one column can refer to several tables.
- **Reviews:** each review row names the import that brought it in. A later answer is a new row with a higher sequence number and a `supersedes` value. No row is edited.
- **Alignment result and source condition** are two columns. A passage can be a partial match and garbled at the same time.
- **Earlier alignment wording** (`matched`, `no_match_in_this_source`, `no_problem_seen` and so on) stays in `alignments` as it was recorded.

## Checking

`python -m jinsuoji check-schema` loads all tables into a temporary database with these rules. It reports duplicate keys, broken references and values that are not allowed.

## Undoing the migration

Since Stage 5B, the outputs refer to IDs in `corpus_ids`, so these tables should stay.
