-- Migration 001: Stage 5 additive tables. Approved by the author on 2026-12-26.
-- The project stores tables as CSV. This file is the formal definition: `python -m jinsuoji check-schema`
-- loads every CSV into a temporary SQLite database with these rules and reports any violation.
-- Nothing here alters or deletes an existing table, column, ID or row.

-- Settings tables (config/) ------------------------------------------------------------------

CREATE TABLE corpus_sources (
  file_id            TEXT PRIMARY KEY REFERENCES sources(file_id),
  source_id          TEXT NOT NULL,
  source_title       TEXT NOT NULL,
  eligibility        TEXT NOT NULL CHECK (eligibility IN ('eligible','eligible_with_warning','not_eligible','track_a_only','unresolved')),
  reason             TEXT NOT NULL,
  text_group         TEXT NOT NULL,          -- files with the same analytical text share a group
  count_in_totals    TEXT NOT NULL CHECK (count_in_totals IN ('yes','no')),
  included_part      TEXT NOT NULL,
  excluded_material  TEXT NOT NULL,
  author_review      TEXT NOT NULL CHECK (author_review IN ('awaiting_review','approved','rejected')),
  reviewed_on        TEXT
);

CREATE TABLE candidate_terms (
  term_id            TEXT PRIMARY KEY,
  term               TEXT NOT NULL,
  language           TEXT NOT NULL CHECK (language IN ('zh','en')),
  category_code      TEXT NOT NULL REFERENCES categories(category_code),
  term_origin        TEXT NOT NULL CHECK (term_origin IN ('existing_keyword','newly_proposed')),
  lexicon_id         TEXT REFERENCES lexicon(lexicon_id),
  dissertation_page  TEXT NOT NULL,          -- page number or 'new'
  supporting_quotation TEXT,
  reason             TEXT NOT NULL,
  approval           TEXT NOT NULL CHECK (approval IN ('proposed','approved','rejected')),
  approved_by        TEXT,
  approved_on        TEXT,
  UNIQUE (term, language, category_code)
);

CREATE TABLE figure_markers (
  marker_id          TEXT PRIMARY KEY,
  marker             TEXT NOT NULL,
  language           TEXT NOT NULL CHECK (language IN ('zh','en')),
  pattern            TEXT NOT NULL,
  usual_figure       TEXT NOT NULL,
  known_false_uses   TEXT,
  active             TEXT NOT NULL CHECK (active IN ('yes','no')),
  UNIQUE (marker, language)
);

CREATE TABLE name_pairs (
  pair_id            TEXT PRIMARY KEY,
  name_zh            TEXT NOT NULL,
  name_en            TEXT NOT NULL,
  basis              TEXT NOT NULL,
  note               TEXT,
  UNIQUE (name_zh, name_en)
);

-- Track B tables (data/track_b/), append-only -------------------------------------------------

CREATE TABLE corpus_ids (
  corpus_id          TEXT PRIMARY KEY,       -- never reused, never renumbered
  record_type        TEXT NOT NULL CHECK (record_type IN ('passage','candidate','span','alignment')),
  natural_key        TEXT NOT NULL,          -- what makes the record the same record in a later run
  file_id            TEXT REFERENCES sources(file_id),
  char_start         INTEGER,
  char_end           INTEGER,
  text_sha256        TEXT,
  first_run_id       TEXT NOT NULL REFERENCES runs(run_id),
  created_on         TEXT NOT NULL,
  UNIQUE (record_type, natural_key),
  CHECK (char_start IS NULL OR char_end > char_start)
);

CREATE TABLE corpus_links (
  link_id            TEXT PRIMARY KEY,
  from_type          TEXT NOT NULL CHECK (from_type IN ('source','passage','expression','span','marking','example','candidate','alignment')),
  from_id            TEXT NOT NULL,          -- ID in the table named by from_type; checked by the programme
  to_type            TEXT NOT NULL CHECK (to_type IN ('source','passage','expression','span','marking','example','candidate','alignment')),
  to_id              TEXT NOT NULL,
  relation           TEXT NOT NULL,
  basis              TEXT NOT NULL,          -- how the link was made
  run_id             TEXT NOT NULL REFERENCES runs(run_id),
  created_on         TEXT NOT NULL,
  UNIQUE (from_type, from_id, to_type, to_id, relation)
);

CREATE TABLE span_reviews (                  -- stays empty until the author approves an import
  span_review_id     TEXT PRIMARY KEY,
  span_id            TEXT NOT NULL,          -- figurative_spans.span_id or corpus_ids.corpus_id
  sequence           INTEGER NOT NULL,
  import_id          TEXT NOT NULL REFERENCES imports(import_id),
  reviewer_decision  TEXT NOT NULL CHECK (reviewer_decision IN ('confirm','revise','reject','undecided')),
  revised_span_text  TEXT,
  revised_start      INTEGER,
  revised_end        INTEGER,
  figurative_target  TEXT,
  source_image       TEXT,
  figurative_relation TEXT,
  lexical_items_that_remain_literal TEXT,
  evidence           TEXT,
  reviewer_reason    TEXT NOT NULL,
  reviewer           TEXT NOT NULL,
  review_date        TEXT NOT NULL,
  supersedes         TEXT REFERENCES span_reviews(span_review_id),
  UNIQUE (span_id, sequence),
  CHECK (reviewer_decision <> 'revise' OR revised_span_text IS NOT NULL)
);

CREATE TABLE alignment_reviews (             -- stays empty until the author approves an import
  alignment_review_id TEXT PRIMARY KEY,
  alignment_id       TEXT NOT NULL,          -- alignments.alignment_event_id or corpus_ids.corpus_id
  sequence           INTEGER NOT NULL,
  import_id          TEXT NOT NULL REFERENCES imports(import_id),
  reviewer_decision  TEXT NOT NULL CHECK (reviewer_decision IN ('confirm','revise','reject','undecided')),
  alignment_result   TEXT NOT NULL CHECK (alignment_result IN ('confirmed_match','partial_match','no_match','undecided')),
  source_condition   TEXT NOT NULL CHECK (source_condition IN ('normal','source_gap','source_garbling','other_issue','unknown')),
  evidence           TEXT,
  reviewer_notes     TEXT,
  reviewer           TEXT NOT NULL,
  review_date        TEXT NOT NULL,
  supersedes         TEXT REFERENCES alignment_reviews(alignment_review_id),
  UNIQUE (alignment_id, sequence)
);

-- Track A table (data/track_a/), append-only, created in Stage 5G ------------------------------

CREATE TABLE example_records (
  example_record_id  TEXT PRIMARY KEY,
  example_number     INTEGER NOT NULL CHECK (example_number BETWEEN 1 AND 32),
  sequence           INTEGER NOT NULL,
  dissertation_page  TEXT NOT NULL,
  quoted_zh          TEXT,                   -- as the dissertation quotes it, not as any file has it
  quoted_en          TEXT,
  explicit_observation TEXT,
  explicit_interpretation TEXT,
  theoretical_framework TEXT,
  evidence_location  TEXT NOT NULL,
  reconstruction_status TEXT NOT NULL CHECK (reconstruction_status IN ('dissertation_explicit','quoted_not_analysed','reconstruction_candidate','not_discussed','unresolved')),
  addition_id        TEXT NOT NULL REFERENCES additions_log(addition_id),
  supersedes         TEXT REFERENCES example_records(example_record_id),
  UNIQUE (example_number, sequence)
);
