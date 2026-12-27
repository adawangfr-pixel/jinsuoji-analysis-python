# Data dictionary

Made by `python tools/make_data_dictionary.py`. All tables are CSV files in UTF-8.

## Tables of the research phase

### `config/alignment_names_v1`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `pair_id` | yes | free | ID |
| `name_zh` | yes | free | Chinese name |
| `name_en` | yes | free | English name |
| `basis` | yes | free | Basis |
| `note` | no | free | Note |

### `config/annotation_schema_v1`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `dimension` | yes | lexical_validation; contextual_sense; literal_figurative; figurative_mechanism; semantic_category; cross_version; theoretical_interpretation | What was decided |
| `value` | no | free | Value |
| `kind` | yes | free | Kind of record |
| `meaning` | yes | free | Explanation |
| `needs` | no | free | Decision that must exist first |

### `config/imp002_field_map_v1`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `sheet` | yes | free | Sheet |
| `column` | yes | free | Column |
| `role` | yes | free | key, answer, evidence, reference, control or check |
| `target` | yes | free | Table and column that receive the answer |

### `data/annotations/v1/annotation_batches`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `batch_id` | yes | free | Import |
| `kind` | yes | free | Kind of record |
| `workbook_name` | yes | free | Name of the workbook |
| `workbook_sha256` | yes | free | Fingerprint of the workbook |
| `reviewer` | yes | free | Reviewer |
| `decided_on` | no | free | Date |
| `events_added` | yes | free | Decisions added |
| `units_added` | yes | free | Places added |
| `rows_with_problems` | yes | free | Rows not imported |
| `programme_version` | yes | free | Programme version |
| `events_bytes_after` | yes | free | Size of the event table after the import |
| `events_sha256_after` | yes | free | Fingerprint of the event table after the import |
| `manual_units_bytes_after` | yes | free | Size of the table of added places |
| `manual_units_sha256_after` | yes | free | Fingerprint of that table |

### `data/annotations/v1/annotation_events`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `event_id` | yes | free | ID of the decision |
| `batch_id` | yes | free | Import |
| `unit_id` | yes | free | ID of the annotated place: AU- and the text position |
| `dimension` | yes | lexical_validation; contextual_sense; literal_figurative; figurative_mechanism; semantic_category; cross_version; theoretical_interpretation | What was decided |
| `slot` | no | free | Category, text version or framework; blank for the other dimensions |
| `sequence` | yes | free | Number of the decision for this place and dimension |
| `value` | no | free | Value |
| `decision_state` | yes | provisional; verified | provisional or verified |
| `evidence` | no | free | Basis of the result, or evidence given by the reviewer |
| `note` | no | free | Note |
| `decided_by` | yes | free | Reviewer |
| `decided_on` | no | free | Date |
| `supersedes` | no | free | Earlier decision that this one replaces |

### `data/annotations/v1/manual_units`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `unit_id` | yes | free | ID of the annotated place: AU- and the text position |
| `unit_kind` | yes | free | accepted_match, expression, phrase or passage |
| `text_position_id` | yes | free | Text version and character offsets |
| `text_version_id` | yes | free | Registered text version |
| `language` | yes | free | zh or en |
| `source_ids` | yes | free | Source records with this text |
| `sentence_id` | yes | free | Sentence |
| `start_offset` | yes | free | First character |
| `end_offset` | yes | free | Position after the last character |
| `expression` | yes | free | Words at the place |
| `term_ids` | yes | free | Dictionary entries, or none |
| `counting_status` | yes | free | counted, contained, second_form_of_same_entry or added_by_hand |
| `contained_in_position` | yes | free | Longer form around it |
| `dictionary_category` | yes | free | Possible category of the entry; no decision about the place |
| `match_ids` | yes | free | Matches of RUN-C008 |
| `sample_expression_ids` | yes | free | Same place in the validation sample |
| `added_by` | yes | free | RUN-C008 or the reviewer |
| `added_on` | yes | free | Date |
| `note` | no | free | Note |

### `data/annotations/v1/units`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `unit_id` | yes | free | ID of the annotated place: AU- and the text position |
| `unit_kind` | yes | free | accepted_match, expression, phrase or passage |
| `text_position_id` | yes | free | Text version and character offsets |
| `text_version_id` | yes | free | Registered text version |
| `language` | yes | free | zh or en |
| `source_ids` | yes | free | Source records with this text |
| `sentence_id` | yes | free | Sentence |
| `start_offset` | yes | free | First character |
| `end_offset` | yes | free | Position after the last character |
| `expression` | yes | free | Words at the place |
| `term_ids` | yes | free | Dictionary entries, or none |
| `counting_status` | yes | free | counted, contained, second_form_of_same_entry or added_by_hand |
| `contained_in_position` | yes | free | Longer form around it |
| `dictionary_category` | yes | free | Possible category of the entry; no decision about the place |
| `match_ids` | yes | free | Matches of RUN-C008 |
| `sample_expression_ids` | yes | free | Same place in the validation sample |
| `added_by` | yes | free | RUN-C008 or the reviewer |
| `added_on` | yes | free | Date |
| `note` | no | free | Note |

### `data/integrity/protected_files_v1`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `file` | yes | free | File |
| `rule` | yes | fixed; grows | fixed or grows |
| `bytes` | yes | free | Registered size |
| `sha256` | yes | free | Registered fingerprint |

### `data/integrity/test_state_v1`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `file` | yes | free | File |
| `bytes` | yes | free | Size of the registered beginning; used by the tests only |

### `outputs/RUN-I…/imp002_answers`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `sheet` | yes | free | Sheet |
| `row` | yes | free | Excel row |
| `expression_id` | yes | free | Expression of the sample |
| `column` | yes | free | Column |
| `value` | no | free | Value |
| `origin` | yes | free | Where the record comes from |
| `target` | yes | free | Table and column that receive the answer |

### `outputs/RUN-I…/imp002_field_mapping`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `sheet` | yes | free | Sheet |
| `column` | yes | free | Column |
| `role` | yes | free | key, answer, evidence, reference, control or check |
| `target` | yes | free | Table and column that receive the answer |
| `filled_cells` | yes | free | Cells with a value |

### `outputs/RUN-I…/imp002_issues`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `sheet` | yes | free | Sheet |
| `row` | yes | free | Excel row |
| `column` | yes | free | Column |
| `issue` | yes | free | Issue |
| `blocks_import` | yes | yes; no | yes or no |

### `outputs/RUN-R…/audit`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `file` | yes | free | File |
| `rule` | yes | fixed; grows | fixed or grows |
| `result` | yes | free | Result |

### `outputs/RUN-R…/cross_version_statistics`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `text_version` | yes | free | Text version; the 15 Word chapters are one |
| `other_version` | yes | free | Text version compared with |
| `decision` | yes | free | Decision |
| `verified` | yes | free | All decisions verified by the reviewer |
| `provisional` | yes | free | With provisional decisions |
| `unresolved` | yes | free | Looked at and still open |
| `counting_unit` | yes | free | What is counted |
| `source_population` | yes | free | Records the figure refers to |

### `outputs/RUN-R…/figurative_statistics`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `text_version` | yes | free | Text version; the 15 Word chapters are one |
| `decision` | yes | free | Decision |
| `verified` | yes | free | All decisions verified by the reviewer |
| `provisional` | yes | free | With provisional decisions |
| `unresolved` | yes | free | Looked at and still open |
| `counting_unit` | yes | free | What is counted |
| `source_population` | yes | free | Records the figure refers to |

### `outputs/RUN-R…/lexical_frequency`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `text_group` | yes | free | One unique text |
| `source_ids` | yes | free | Source records with this text |
| `term_id` | yes | free | Dictionary entry |
| `term` | yes | free | Term of the entry |
| `language` | yes | free | zh or en |
| `searched` | yes | free | no, if the entry is limited to other sources |
| `all_matches` | yes | free | All matches with contained ones |
| `counted_matches` | yes | free | Matches that count |
| `contained_matches` | yes | free | Matches inside a longer form |
| `also_counted_under` | yes | free | Entries with the same matches |
| `text_size` | yes | free | Size of the text |
| `size_unit` | yes | free | Unit of the size |
| `counted_per_10000` | yes | free | Rate for this unit only |
| `counting_unit` | yes | free | What is counted |
| `source_population` | yes | free | Records the figure refers to |

### `outputs/RUN-R…/mechanism_statistics`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `text_version` | yes | free | Text version; the 15 Word chapters are one |
| `decision` | yes | free | Decision |
| `verified` | yes | free | All decisions verified by the reviewer |
| `provisional` | yes | free | With provisional decisions |
| `unresolved` | yes | free | Looked at and still open |
| `counting_unit` | yes | free | What is counted |
| `source_population` | yes | free | Records the figure refers to |

### `outputs/RUN-R…/provenance`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `kind` | yes | free | Kind of record |
| `record` | yes | free | ID of the record |
| `date` | yes | free | Date |
| `by` | yes | free | Person or programme |
| `detail` | no | free | Detail |

### `outputs/RUN-R…/review_progress`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `text_version` | yes | free | Text version; the 15 Word chapters are one |
| `language` | yes | free | zh or en |
| `origin` | yes | free | Where the record comes from |
| `positions` | yes | free | Number of textual positions |
| `not_reviewed` | yes | free | Without a decision |
| `unresolved` | yes | free | Looked at and still open |
| `provisional` | yes | free | With provisional decisions |
| `verified` | yes | free | All decisions verified by the reviewer |
| `rejected_candidate` | yes | free | Lexical validation says not_valid |
| `counting_unit` | yes | free | What is counted |
| `source_population` | yes | free | Records the figure refers to |

### `outputs/RUN-R…/sample_expressions`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `scope` | yes | free | Scope |
| `source_id` | yes | free | Source record |
| `group` | yes | free | Old keyword group |
| `expressions` | yes | free | Expressions |
| `verified_metaphorical` | yes | free | Verified as metaphorical |
| `verified_literal` | yes | free | Verified as literal |
| `verified_false_match` | yes | free | Verified as false match |
| `provisional` | yes | free | With provisional decisions |
| `undecided` | yes | free | Undecided |
| `counting_unit` | yes | free | What is counted |
| `source_population` | yes | free | Records the figure refers to |

### `outputs/RUN-R…/semantic_category_statistics`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `text_version` | yes | free | Text version; the 15 Word chapters are one |
| `category_code` | yes | free | Semantic category |
| `decision` | yes | free | Decision |
| `verified` | yes | free | All decisions verified by the reviewer |
| `provisional` | yes | free | With provisional decisions |
| `unresolved` | yes | free | Looked at and still open |
| `counting_unit` | yes | free | What is counted |
| `source_population` | yes | free | Records the figure refers to |

### `outputs/RUN-R…/source_quality`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `source_id` | yes | free | Source record |
| `kind` | yes | free | Kind of record |
| `place` | yes | free | Place |
| `detail` | no | free | Detail |
| `recorded_in` | yes | free | File with the record |

### `outputs/RUN-R…/statistic_definitions`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `table_name` | yes | free | Table |
| `counting_unit` | yes | free | What is counted |
| `source_population` | yes | free | Records the figure refers to |
| `meaning` | yes | free | Explanation |

### `outputs/RUN-R…/theoretical_interpretations`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `text_version` | yes | free | Text version; the 15 Word chapters are one |
| `framework` | yes | free | Theoretical framework |
| `state` | yes | free | State of the comparison or decision |
| `decisions` | yes | free | Number of decisions |
| `counting_unit` | yes | free | What is counted |
| `source_population` | yes | free | Records the figure refers to |

### `outputs/RUN-R…/unresolved_cases`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `kind` | yes | free | Kind of record |
| `reference` | yes | free | ID or name |
| `cases` | yes | free | Number of cases |
| `what_is_open` | yes | free | What is missing |
| `where_to_decide` | yes | free | Where to answer |

### `outputs/RUN-R…/validated_occurrences`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `text_version` | yes | free | Text version; the 15 Word chapters are one |
| `term_id` | yes | free | Dictionary entry |
| `term` | yes | free | Term of the entry |
| `candidates` | yes | free | Matches of the entry |
| `valid_verified` | yes | free | Valid, verified |
| `valid_provisional` | yes | free | Valid, provisional |
| `not_valid_verified` | yes | free | Rejected, verified |
| `not_valid_provisional` | yes | free | Rejected, provisional |
| `unresolved` | yes | free | Looked at and still open |
| `not_reviewed` | yes | free | Without a decision |
| `counting_unit` | yes | free | What is counted |
| `source_population` | yes | free | Records the figure refers to |

### `outputs/RUN-V…/alignment_references`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `reference_id` | yes | free | ID of the existing reference |
| `origin` | yes | free | Where the record comes from |
| `side_a` | yes | free | Passage or sentences |
| `side_b` | yes | free | Passage or sentences |
| `recorded_result` | yes | free | Result as recorded |
| `source_condition` | yes | free | Condition of the source as recorded |
| `status` | yes | free | Status of the record |

### `outputs/RUN-V…/chinese_position_comparison`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `work` | yes | free | Work: JSJ (Jinsuo ji) or YN (Yuannü) |
| `text_position_id` | yes | free | Text version and character offsets |
| `source_id` | yes | free | Source record |
| `other_source_id` | yes | free | Source record compared with |
| `matched_form` | yes | free | Matched words |
| `term_id` | yes | free | Dictionary entry |
| `counting_status` | yes | free | counted, contained, second_form_of_same_entry or added_by_hand |
| `sentence_id` | yes | free | Sentence |
| `result` | yes | free | Result |
| `other_position_id` | yes | free | Position in the other text |
| `other_sentence_id` | yes | free | Sentence in the other text |
| `text_in_other_version` | yes | free | What stands at the place, shortened to 40 |
| `evidence` | no | free | Basis of the result, or evidence given by the reviewer |

### `outputs/RUN-V…/chinese_position_summary`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `work` | yes | free | Work: JSJ (Jinsuo ji) or YN (Yuannü) |
| `source_id` | yes | free | Source record |
| `other_source_id` | yes | free | Source record compared with |
| `result` | yes | free | Result |
| `positions` | yes | free | Number of textual positions |
| `counting_unit` | yes | free | What is counted |

### `outputs/RUN-V…/chinese_text_differences`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `difference_id` | yes | free | ID of the difference in this run |
| `work` | yes | free | Work: JSJ (Jinsuo ji) or YN (Yuannü) |
| `chapter` | yes | free | Chapter, if the text has chapters |
| `source_a` | yes | free | First source record |
| `source_b` | yes | free | Second source record |
| `difference` | yes | free | only_in_a, only_in_b or different_characters |
| `characters_a` | yes | free | Chinese characters in the first text or stretch |
| `characters_b` | yes | free | Chinese characters in the second text or stretch |
| `text_a` | no | free | Differing characters, shortened to 40 |
| `text_b` | no | free | Differing characters, shortened to 40 |
| `sentence_a` | yes | free | Sentence at the place |
| `sentence_b` | yes | free | Sentence at the place |
| `cause` | yes | free | Never decided by the programme |

### `outputs/RUN-V…/chinese_text_summary`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `work` | yes | free | Work: JSJ (Jinsuo ji) or YN (Yuannü) |
| `source_a` | yes | free | First source record |
| `source_b` | yes | free | Second source record |
| `characters_a` | yes | free | Chinese characters in the first text or stretch |
| `characters_b` | yes | free | Chinese characters in the second text or stretch |
| `shared_characters` | yes | free | Characters in shared stretches |
| `share_of_a` | yes | free | Shared part of the first text |
| `share_of_b` | yes | free | Shared part of the second text |
| `differences` | yes | free | Stretches that differ |

### `outputs/RUN-V…/english_proposal_example_check`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `example_number` | yes | free | Dissertation example |
| `source_id` | yes | free | Source record |
| `sentence_id` | yes | free | Sentence |
| `evidence_grade` | yes | strong; medium; weak; insufficient | strong, medium, weak or insufficient |
| `proposed_english_sentences` | yes | free | Proposed English sentences |
| `result` | yes | free | Result |

### `outputs/RUN-V…/english_proposal_grades`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `evidence_grade` | yes | strong; medium; weak; insufficient | strong, medium, weak or insufficient |
| `meaning` | yes | free | Explanation |
| `sentences_jsj_pdf` | yes | free | Sentences of JSJ-PDF with this grade |
| `sentences_jsj_v2` | yes | free | Sentences of JSJ-V2 with this grade |
| `example_sentences_tested` | yes | free | Sentences from dissertation examples |
| `inside_the_english_quotation` | yes | free | Of these, led into the English quotation |

### `outputs/RUN-V…/english_sentence_proposals`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `source_id` | yes | free | Source record |
| `sentence_id` | yes | free | Sentence |
| `sentences_in_group` | yes | free | Chinese sentences aligned together |
| `english_sentence_ids` | yes | free | Proposed English sentences |
| `evidence_grade` | yes | strong; medium; weak; insufficient | strong, medium, weak or insufficient |
| `shared_names` | yes | free | Names on both sides |
| `other_chinese_copy` | yes | free | Sentences with shared wording in the other Chinese text |
| `status` | yes | free | Status of the record |

### `outputs/RUN-V…/expression_comparison_summary`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `source_id` | yes | free | Source record |
| `evidence_grade` | yes | strong; medium; weak; insufficient | strong, medium, weak or insufficient |
| `result` | yes | free | Result |
| `positions` | yes | free | Number of textual positions |
| `counting_unit` | yes | free | What is counted |

### `outputs/RUN-V…/expression_comparison_zh_en`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `text_position_id` | yes | free | Text version and character offsets |
| `source_id` | yes | free | Source record |
| `matched_form` | yes | free | Matched words |
| `term_id` | yes | free | Dictionary entry |
| `sentence_id` | yes | free | Sentence |
| `evidence_grade` | yes | strong; medium; weak; insufficient | strong, medium, weak or insufficient |
| `proposed_english_sentences` | yes | free | Proposed English sentences |
| `listed_english_forms_there` | yes | free | Matches of RUN-C008 in these sentences |
| `result` | yes | free | Result |
| `status` | yes | free | Status of the record |

### `outputs/RUN-V…/version_overview`

| Column | Required | Allowed values | Meaning |
| --- | --- | --- | --- |
| `comparison` | yes | free | Texts that were considered |
| `kind` | yes | free | Kind of record |
| `state` | yes | free | State of the comparison or decision |
| `reason` | yes | free | Reason |

## Earlier tables

The columns of these tables are described in `config/schemas.csv`, which is unchanged.

| Table | Columns |
| --- | --- |
| `config/candidate_terms` | 12 |
| `config/categories` | 7 |
| `config/cited_editions` | 6 |
| `config/corpus_sources` | 11 |
| `config/extraction_rules` | 7 |
| `config/figure_markers` | 7 |
| `config/known_issues` | 6 |
| `config/lexicon` | 8 |
| `config/name_pairs` | 5 |
| `config/review_policy` | 5 |
| `config/reviewers` | 6 |
| `config/sources` | 12 |
| `config/variants_zh` | 3 |
| `data/runs/import_events` | 9 |
| `data/runs/imports` | 14 |
| `data/runs/runs` | 15 |
| `data/track_a/additions_log` | 8 |
| `data/track_a/claims` | 6 |
| `data/track_a/example_records` | 13 |
| `data/track_a/examples` | 11 |
| `data/track_a/original_markings` | 15 |
| `data/track_a/original_markings_register` | 14 |
| `data/track_a/reading_quotations` | 7 |
| `data/track_a/readings` | 8 |
| `data/track_b/alignment_reviews` | 12 |
| `data/track_b/alignments` | 13 |
| `data/track_b/claim_tests` | 9 |
| `data/track_b/consistency_flags` | 11 |
| `data/track_b/corpus_ids` | 9 |
| `data/track_b/corpus_links` | 9 |
| `data/track_b/event_evidence` | 2 |
| `data/track_b/evidence_links` | 5 |
| `data/track_b/evidence_notes` | 7 |
| `data/track_b/example_passages` | 7 |
| `data/track_b/expressions` | 15 |
| `data/track_b/figurative_spans` | 19 |
| `data/track_b/interpretations` | 12 |
| `data/track_b/marking_passages` | 8 |
| `data/track_b/metaphor_decisions` | 10 |
| `data/track_b/passages` | 21 |
| `data/track_b/record_corrections` | 12 |
| `data/track_b/review_progress` | 8 |
| `data/track_b/semantic_tags` | 11 |
| `data/track_b/span_decisions` | 10 |
| `data/track_b/span_reviews` | 17 |
| `outputs/annotation_status` | 12 |
| `outputs/category_status` | 13 |
| `outputs/chapter_differences` | 8 |
| `outputs/chinese_characters` | 10 |
| `outputs/chinese_words` | 10 |
| `outputs/concordance` | 12 |
| `outputs/copy_comparison` | 8 |
| `outputs/copy_comparison_summary` | 4 |
| `outputs/copy_differences` | 12 |
| `outputs/corpus_size` | 10 |
| `outputs/corpus_totals` | 6 |
| `outputs/decision_events` | 15 |
| `outputs/dictionary_by_category` | 9 |
| `outputs/dictionary_summary` | 9 |
| `outputs/difference_by_entry` | 8 |
| `outputs/dissertation_evidence_register` | 16 |
| `outputs/dissertation_examples` | 21 |
| `outputs/duplicate_text_report` | 4 |
| `outputs/english_forms_and_damage` | 5 |
| `outputs/english_variant_counts` | 4 |
| `outputs/english_variant_review` | 10 |
| `outputs/english_words` | 7 |
| `outputs/evidence_places` | 11 |
| `outputs/example_records_proposed` | 13 |
| `outputs/example_summary` | 4 |
| `outputs/excluded_matches` | 10 |
| `outputs/excluded_page_furniture` | 6 |
| `outputs/exclusions` | 10 |
| `outputs/expression_and_span_links` | 8 |
| `outputs/extraction_doubts` | 8 |
| `outputs/extraction_report` | 15 |
| `outputs/extraction_statistics` | 15 |
| `outputs/extraction_uncertainties` | 8 |
| `outputs/false_positive_review_candidates` | 14 |
| `outputs/figurative_spans` | 17 |
| `outputs/integrity_originals` | 9 |
| `outputs/jsj_pdf_and_v2_differences` | 13 |
| `outputs/keyword_by_scene` | 9 |
| `outputs/keyword_by_source` | 7 |
| `outputs/keyword_forms_by_source` | 8 |
| `outputs/keyword_matches` | 16 |
| `outputs/keywords_en_per_words` | 16 |
| `outputs/keywords_zh_per_characters` | 16 |
| `outputs/keywords_zh_per_words` | 16 |
| `outputs/madness_evidence` | 6 |
| `outputs/marking_inventory` | 22 |
| `outputs/marking_links` | 5 |
| `outputs/marking_passage_links` | 5 |
| `outputs/marking_segment_links` | 5 |
| `outputs/marking_validation` | 27 |
| `outputs/marking_validation_summary` | 6 |
| `outputs/match_details` | 8 |
| `outputs/match_types` | 7 |
| `outputs/matches_by_category` | 5 |
| `outputs/matches_by_group` | 5 |
| `outputs/name_variant_effect` | 7 |
| `outputs/name_variant_groups` | 2 |
| `outputs/name_variant_normalisation` | 13 |
| `outputs/name_variant_places` | 5 |
| `outputs/name_variant_review` | 13 |
| `outputs/normalisation_log` | 8 |
| `outputs/other_name_forms` | 7 |
| `outputs/overlap_review` | 11 |
| `outputs/passage_inventory` | 21 |
| `outputs/pdf_chapter_mapping` | 8 |
| `outputs/proposed_search_terms` | 18 |
| `outputs/quotations_in_files` | 10 |
| `outputs/raw_matches` | 36 |
| `outputs/refused_paragraph_breaks` | 7 |
| `outputs/run_differences` | 15 |
| `outputs/sample_keyword_forms_en` | 11 |
| `outputs/sample_keyword_forms_zh` | 11 |
| `outputs/sample_keywords_by_scene_en` | 12 |
| `outputs/sample_keywords_by_scene_zh` | 12 |
| `outputs/sample_keywords_en` | 10 |
| `outputs/sample_keywords_zh` | 10 |
| `outputs/sample_passage_links` | 11 |
| `outputs/sample_words_en` | 7 |
| `outputs/sample_words_zh` | 7 |
| `outputs/scene_mapping` | 7 |
| `outputs/search_dictionary_evidence` | 11 |
| `outputs/search_dictionary_for_decision` | 18 |
| `outputs/segment_inventory` | 7 |
| `outputs/segmentation_checks` | 5 |
| `outputs/signs_not_counted` | 5 |
| `outputs/single_word_evidence` | 10 |
| `outputs/source_eligibility` | 12 |
| `outputs/source_exclusions` | 10 |
| `outputs/source_inventory` | 13 |
| `outputs/source_inventory_full` | 17 |
| `outputs/source_processing_status` | 10 |
| `outputs/source_quality_issues` | 10 |
| `outputs/source_segmentation_statistics` | 20 |
| `outputs/term_frequency_by_source` | 17 |
| `outputs/term_frequency_by_version` | 15 |
| `outputs/terms_not_proposed` | 4 |
| `outputs/track_a_import_report` | 5 |
| `outputs/track_a_new_records` | 7 |
| `outputs/unresolved_cases` | 6 |
| `outputs/unresolved_dissertation_examples` | 7 |
| `outputs/unresolved_source_risks` | 6 |
| `outputs/variant_effects` | 9 |
| `outputs/variant_places` | 11 |
| `outputs/variant_rules` | 8 |
| `outputs/verified_metaphor_counts` | 9 |
| `outputs/version_alignment` | 14 |
| `outputs/word_chapter_mapping` | 8 |
| `outputs/word_frequency` | 6 |
| `outputs/yuannu_by_chapter` | 13 |
| `outputs/yuannu_character_pairs` | 4 |
| `outputs/yuannu_differences` | 16 |
