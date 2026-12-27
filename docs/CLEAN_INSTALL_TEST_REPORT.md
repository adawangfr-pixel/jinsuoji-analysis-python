# Clean-install test report

- Date: 2026-12-27
- Package tested: `jinsuoji_v1.0.0.zip`
- Python: 3.13.18
- System: Linux x86_64
- The project was unpacked into an empty folder and installed in a new Python environment.
- The programme's own author ran these tests. They show that the results can be repeated here. They are not an independent validation.

## Result

| Test run | Passed | Skipped | Failed | Errors |
| --- | --- | --- | --- | --- |
| Without the original files | 149 | 142 | 0 | 0 |
| With the original files | 291 | 0 | 0 | 0 |

Reason for every skipped test: original files are not installed; see README, step 2

In the second run a skipped test counts as a failure, so nothing can be left out silently.

## Language tests

Chinese segmentation tests that run even without your files (6 passed):

- `test_counting_units`: passed
- `test_names_stay_whole_and_text_is_preserved`: passed
- `test_variant_forms_match_without_changing_the_text`: passed
- `test_chinese_segmentation_of_the_stored_passages`: passed
- `test_fixed_chinese_sentence_is_segmented_as_recorded`: passed
- `test_stored_passages_give_the_32_reviewed_matches`: passed

All language and frequency tests with your files: 16 passed of 16.

## Installed versions

```
contourpy==1.4.0
cycler==0.12.1
et_xmlfile==2.0.0
flatbuffers==26.12.11
fonttools==4.69.1
iniconfig==2.3.1
jieba==0.42.1
jinsuoji==1.0.0
kiwisolver==1.5.1
lxml==6.2.1
matplotlib==3.11.2
networkx==3.7
numpy==2.5.5
onnxruntime==1.32.0
openpyxl==3.1.5
packaging==26.4
pillow==13.0.0
pluggy==1.7.0
protobuf==7.37.1
psutil==7.2.2
Pygments==2.21.1
pymupdf==2.3
pymupdf4llm==2.3
pymupdf_layout==2.3
pyparsing==3.3.4
pytest==9.1.1
python-dateutil==4.0.0
python-docx==1.2.0
PyYAML==6.0.5
setuptools==84.2.1
striprtf==0.0.35
tabulate==0.10.0
typing_extensions==4.16.0
tzdata==2026.6
```

## Commands

```
python -m venv venv
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pytest -v -rs
python run.py setup "8. 金锁记文本.zip" --dissertation "03_03_Dissertation_details.pdf"
python -m jinsuoji verify
python -m pytest -v -rs --no-skips
python -m jinsuoji check-schema
python run.py all
python run.py status
```

The package `setuptools` is installed because `jieba` needs it on recent Python versions.

## Verification

```
23 files added
Texts: rebuilt; identical to the approved passages
TEST_FOLDER/jinsuoji_analysis/local/RUN-C002/passages.csv
Original files: 23 of 23 unchanged
Track A: 8 of 8 unchanged
Decision history: 13 of 13 unchanged
After the tests:
Original files: 23 of 23 unchanged
Track A: 8 of 8 unchanged
Decision history: 13 of 13 unchanged
No violations
```

## Complete workflow on the new installation

```
Finished: TEST_FOLDER/jinsuoji_analysis/outputs/RUN-V002
Tables: 11. Problems: 0
Finished: TEST_FOLDER/jinsuoji_analysis/outputs/RUN-R002
Tables: 14. Problems: 0
passed   Source integrity: Originals match their registered fingerprints (23)
passed   Source integrity: Protected runs, dictionaries, reviews and derived tables are unchanged (332)
passed   Source integrity: Earlier decisions are unchanged (13)
passed   Source integrity: Local texts are the approved passages (14581)
passed   Stable IDs: Units are the same when they are built again from RUN-C008 (1384)
passed   Stable IDs: Passage IDs still name the same text (14581)
passed   Missing records: Every match of RUN-C008 belongs to a unit (1680)
passed   Duplicate records: No match belongs to two units (1680)
passed   Duplicate records: Unit, passage, link and dictionary IDs occur once (4)
passed   Duplicate records: Only JSJ-PDF and JSJ-RTF hold the same text (6)
passed   Offsets: The offsets of every unit lead to its words (1384)
passed   Dictionary: Dictionary V1.2 is valid and follows from the recorded decisions (168)
passed   Dictionary: RUN-C008 used exactly this dictionary (1)
passed   Annotation: Decisions follow the rules, and the history is complete (0)
passed   Annotation: Keys, references and values of the project tables (9)
passed   Cross-version links: RUN-V002: every sentence ID is registered (5469)
passed   Cross-version links: RUN-V002: a same form is found from both sides (1058)
passed   Cross-version links: RUN-V002: result files are unchanged (12)
passed   Reproducible statistics: The accepted derived tables come out the same again (7)
passed   Track A and Track B: Track A is unchanged (8)
passed   Track A and Track B: Every record stands in the folder of its track (29)
passed   Track A and Track B: No annotation refers to a Track A record (0)
22 checks, 0 failed, 0 not run

Originals:      23 of 23 installed and unchanged
Local texts:    ready
Protected data: 0 changes
Places:         not_reviewed 1272
IMP-002:        waiting for your answers
Versions:       RUN-V002
Report:         RUN-R002
```

The comparison tables made here are identical to the delivered RUN-V001, byte for byte.

## Complete output

### Tests without the original files (exit code 0)

```
============================= test session starts ==============================
platform linux -- Python 3.13.18, pytest-9.1.1, pluggy-1.7.0 -- TEST_FOLDER/venv/bin/python
rootdir: TEST_FOLDER/jinsuoji_analysis
configfile: pyproject.toml
testpaths: tests
collecting ... collected 291 items

tests/test_01_sources.py::test_originals_match_registered_fingerprints SKIPPED [  0%]
tests/test_01_sources.py::test_originals_unchanged_after_a_full_run SKIPPED [  0%]
tests/test_01_sources.py::test_changed_original_stops_the_run SKIPPED    [  1%]
tests/test_01_sources.py::test_identical_text_keeps_both_source_records SKIPPED [  1%]
tests/test_01_sources.py::test_track_a_cannot_be_written PASSED          [  1%]
tests/test_01_sources.py::test_changed_track_a_is_detected PASSED        [  2%]
tests/test_01_sources.py::test_edited_history_is_detected_but_growth_is_allowed PASSED [  2%]
tests/test_01_sources.py::test_full_corpus_scope_is_refused PASSED       [  2%]
tests/test_02_extraction.py::test_chinese_normalisation_removes_only_whitespace PASSED [  3%]
tests/test_02_extraction.py::test_english_normalisation_keeps_case_and_punctuation PASSED [  3%]
tests/test_02_extraction.py::test_nothing_is_lost_except_whitespace_and_declared_furniture SKIPPED [  3%]
tests/test_02_extraction.py::test_every_position_leads_back_to_the_same_character SKIPPED [  4%]
tests/test_02_extraction.py::test_position_map_rebuilds_all_positions SKIPPED [  4%]
tests/test_02_extraction.py::test_extraction_is_reproducible SKIPPED     [  4%]
tests/test_02_extraction.py::test_page_notes_stay_out_of_the_text SKIPPED [  5%]
tests/test_02_extraction.py::test_later_comment_is_outside_the_literary_text SKIPPED [  5%]
tests/test_02_extraction.py::test_known_problems_are_located_and_not_repaired SKIPPED [  5%]
tests/test_02_extraction.py::test_plain_text_in_two_encodings PASSED     [  6%]
tests/test_02_extraction.py::test_unreadable_text_is_an_error_not_a_guess PASSED [  6%]
tests/test_03_passages_markings.py::test_all_passages_reproduce_the_stored_text SKIPPED [  6%]
tests/test_03_passages_markings.py::test_original_text_differs_from_normalised_text_only_in_whitespace SKIPPED [  7%]
tests/test_03_passages_markings.py::test_passages_name_file_page_and_paragraph SKIPPED [  7%]
tests/test_03_passages_markings.py::test_segments_cover_the_passages SKIPPED [  7%]
tests/test_03_passages_markings.py::test_register_of_304_markings_is_unchanged SKIPPED [  8%]
tests/test_03_passages_markings.py::test_text_match_never_hides_what_the_register_lacks SKIPPED [  8%]
tests/test_03_passages_markings.py::test_locations_and_the_nine_open_ones SKIPPED [  8%]
tests/test_03_passages_markings.py::test_text_comparison_labels PASSED   [  9%]
tests/test_03_passages_markings.py::test_a_changed_mark_is_reported_field_by_field PASSED [  9%]
tests/test_03_passages_markings.py::test_one_marking_links_to_several_passages SKIPPED [  9%]
tests/test_03_passages_markings.py::test_one_passage_links_to_several_markings_and_partial_overlap_is_kept PASSED [ 10%]
tests/test_03_passages_markings.py::test_real_partial_overlap SKIPPED    [ 10%]
tests/test_04_language_frequency.py::test_counting_units PASSED          [ 10%]
tests/test_04_language_frequency.py::test_names_stay_whole_and_text_is_preserved PASSED [ 11%]
tests/test_04_language_frequency.py::test_variant_forms_match_without_changing_the_text PASSED [ 11%]
tests/test_04_language_frequency.py::test_longest_form_wins_and_whole_english_words_only PASSED [ 12%]
tests/test_04_language_frequency.py::test_sample_matches_equal_the_reviewed_expressions SKIPPED [ 12%]
tests/test_04_language_frequency.py::test_manual_entries_are_not_in_group_counts SKIPPED [ 12%]
tests/test_04_language_frequency.py::test_rate_uses_the_right_unit PASSED [ 13%]
tests/test_04_language_frequency.py::test_overlapping_passages_are_refused PASSED [ 13%]
tests/test_04_language_frequency.py::test_sources_are_counted_separately SKIPPED [ 13%]
tests/test_04_language_frequency.py::test_concordance_points_to_the_word SKIPPED [ 14%]
tests/test_04_language_frequency.py::test_every_frequency_row_names_its_denominator SKIPPED [ 14%]
tests/test_04_language_frequency.py::test_chinese_and_english_never_share_a_table SKIPPED [ 14%]
tests/test_04_language_frequency.py::test_raw_counts_are_the_same_as_in_the_stage_4_run SKIPPED [ 15%]
tests/test_04_language_frequency.py::test_chinese_segmentation_of_the_stored_passages PASSED [ 15%]
tests/test_04_language_frequency.py::test_fixed_chinese_sentence_is_segmented_as_recorded PASSED [ 15%]
tests/test_04_language_frequency.py::test_stored_passages_give_the_32_reviewed_matches PASSED [ 16%]
tests/test_05_comparison.py::test_neutral_labels[\uff0c-\u3002-punctuation] PASSED [ 16%]
tests/test_05_comparison.py::test_neutral_labels[-\uff0c-punctuation] PASSED [ 16%]
tests/test_05_comparison.py::test_neutral_labels[\u967d-\u9633-orthographic_variant] PASSED [ 17%]
tests/test_05_comparison.py::test_neutral_labels[-\u592a\u592a-only_in_b] PASSED [ 17%]
tests/test_05_comparison.py::test_neutral_labels[\u592a\u592a--only_in_a] PASSED [ 17%]
tests/test_05_comparison.py::test_neutral_labels[\u6708-\u65e5-wording] PASSED [ 18%]
tests/test_05_comparison.py::test_neutral_labels[\u4eba-\u4eba\u90fd\u9f50\u4e86\u5427-longer_in_b] PASSED [ 18%]
tests/test_05_comparison.py::test_neutral_labels[\u4eba\u90fd\u9f50\u4e86\u5427-\u4eba-longer_in_a] PASSED [ 18%]
tests/test_05_comparison.py::test_spelling_difference_in_the_full_moon_passage SKIPPED [ 19%]
tests/test_05_comparison.py::test_known_gap_is_not_called_an_omission SKIPPED [ 19%]
tests/test_05_comparison.py::test_no_label_names_a_strategy_or_intention SKIPPED [ 19%]
tests/test_05_comparison.py::test_character_comparison_needs_one_language SKIPPED [ 20%]
tests/test_05_comparison.py::test_unconfirmed_alignments_stay_unresolved SKIPPED [ 20%]
tests/test_06_annotations.py::test_dimensions_are_separate_tables PASSED [ 20%]
tests/test_06_annotations.py::test_literal_word_can_carry_a_category_and_a_word_can_have_several PASSED [ 21%]
tests/test_06_annotations.py::test_events_show_previous_decision_reviewer_and_batch PASSED [ 21%]
tests/test_06_annotations.py::test_provisional_decisions_are_not_verified_results PASSED [ 21%]
tests/test_06_annotations.py::test_waiting_workbook_is_not_imported PASSED [ 22%]
tests/test_06_annotations.py::test_first_review_import_can_be_repeated_exactly PASSED [ 22%]
tests/test_06_annotations.py::test_same_workbook_twice_adds_nothing PASSED [ 23%]
tests/test_06_annotations.py::test_revision_appends_and_keeps_history PASSED [ 23%]
tests/test_06_annotations.py::test_resaved_copy_adds_nothing_new PASSED  [ 23%]
tests/test_06_annotations.py::test_verified_only_after_an_explicit_decision PASSED [ 24%]
tests/test_06_annotations.py::test_incomplete_and_invalid_rows_are_reported PASSED [ 24%]
tests/test_06_annotations.py::test_evidence_is_stored_with_the_event PASSED [ 24%]
tests/test_06_annotations.py::test_history_refuses_duplicate_and_orphan_events PASSED [ 25%]
tests/test_07_spans.py::test_spans_fit_their_passages_and_expressions SKIPPED [ 25%]
tests/test_07_spans.py::test_wrong_span_is_caught SKIPPED (original ...) [ 25%]
tests/test_07_spans.py::test_word_can_be_literal_inside_a_figurative_span PASSED [ 26%]
tests/test_07_spans.py::test_span_history_is_append_only PASSED          [ 26%]
tests/test_07_spans.py::test_span_decision_needs_a_reason PASSED         [ 26%]
tests/test_07_spans.py::test_all_spans_await_a_human_decision SKIPPED    [ 27%]
tests/test_07_spans.py::test_expression_ids_are_unchanged SKIPPED (o...) [ 27%]
tests/test_08_pipeline.py::test_earlier_runs_are_as_delivered PASSED     [ 27%]
tests/test_08_pipeline.py::test_run_finishes_without_problems SKIPPED    [ 28%]
tests/test_08_pipeline.py::test_all_required_reports_exist SKIPPED (...) [ 28%]
tests/test_08_pipeline.py::test_two_runs_give_identical_outputs SKIPPED  [ 28%]
tests/test_08_pipeline.py::test_run_records_tools_and_settings SKIPPED   [ 29%]
tests/test_08_pipeline.py::test_a_run_never_changes_track_a_or_decisions SKIPPED [ 29%]
tests/test_08_pipeline.py::test_tracks_stay_distinguishable SKIPPED      [ 29%]
tests/test_08_pipeline.py::test_yuannu_never_enters_the_dissertation_scope SKIPPED [ 30%]
tests/test_08_pipeline.py::test_unresolved_list_covers_every_open_decision SKIPPED [ 30%]
tests/test_09_review_sheets.py::test_span_workbook_has_the_ten_spans_and_no_answers SKIPPED [ 30%]
tests/test_09_review_sheets.py::test_span_positions_and_context_in_the_workbook SKIPPED [ 31%]
tests/test_09_review_sheets.py::test_alignment_workbook_shows_both_complete_texts SKIPPED [ 31%]
tests/test_09_review_sheets.py::test_result_and_source_condition_are_separate_lists PASSED [ 31%]
tests/test_09_review_sheets.py::test_building_the_workbooks_records_nothing SKIPPED [ 32%]
tests/test_10_schema.py::test_new_tables_match_the_migration_and_hold_no_violation PASSED [ 32%]
tests/test_10_schema.py::test_only_the_expected_tables_are_filled PASSED [ 32%]
tests/test_10_schema.py::test_migration_never_rewrites_a_table PASSED    [ 33%]
tests/test_10_schema.py::test_migration_only_creates_new_tables PASSED   [ 33%]
tests/test_10_schema.py::test_wrong_rows_are_found PASSED                [ 34%]
tests/test_10_schema.py::test_later_stages_are_closed PASSED             [ 34%]
tests/test_11_corpus.py::test_preparation_finishes_without_problems SKIPPED [ 34%]
tests/test_11_corpus.py::test_every_registered_file_is_in_the_inventory SKIPPED [ 35%]
tests/test_11_corpus.py::test_every_character_is_used_or_listed_as_excluded SKIPPED [ 35%]
tests/test_11_corpus.py::test_later_comment_and_other_works_are_excluded SKIPPED [ 35%]
tests/test_11_corpus.py::test_pdf_and_rtf_hold_one_text_but_stay_two_records SKIPPED [ 36%]
tests/test_11_corpus.py::test_the_two_yuannu_copies_are_not_merged SKIPPED [ 36%]
tests/test_11_corpus.py::test_misread_name_is_left_as_it_is SKIPPED      [ 36%]
tests/test_11_corpus.py::test_differences_point_to_the_stored_text SKIPPED [ 37%]
tests/test_11_corpus.py::test_comparison_accounts_for_all_characters PASSED [ 37%]
tests/test_11_corpus.py::test_preparation_can_be_repeated SKIPPED (o...) [ 37%]
tests/test_11_corpus.py::test_preparation_changes_no_record SKIPPED      [ 38%]
tests/test_12_segmentation.py::test_segmentation_finishes_without_problems SKIPPED [ 38%]
tests/test_12_segmentation.py::test_all_sources_are_covered_and_add_up SKIPPED [ 38%]
tests/test_12_segmentation.py::test_sentences_give_back_the_literary_text SKIPPED [ 39%]
tests/test_12_segmentation.py::test_ids_are_unique_permanent_and_never_a_sample_id SKIPPED [ 39%]
tests/test_12_segmentation.py::test_a_second_run_gives_the_same_ids_and_adds_none SKIPPED [ 39%]
tests/test_12_segmentation.py::test_new_text_gets_a_new_number PASSED    [ 40%]
tests/test_12_segmentation.py::test_sample_records_stay_traceable_and_unchanged SKIPPED [ 40%]
tests/test_12_segmentation.py::test_original_records_have_not_changed SKIPPED [ 40%]
tests/test_12_segmentation.py::test_scenes_follow_the_word_folders SKIPPED [ 41%]
tests/test_12_segmentation.py::test_the_two_open_questions_are_documented SKIPPED [ 41%]
tests/test_12_segmentation.py::test_sentence_rules PASSED                [ 41%]
tests/test_13_frequency.py::test_frequency_finishes_without_problems SKIPPED [ 42%]
tests/test_13_frequency.py::test_characters_recounted_from_the_file[JSJ-PDF] SKIPPED [ 42%]
tests/test_13_frequency.py::test_characters_recounted_from_the_file[JSJ-RTF] SKIPPED [ 42%]
tests/test_13_frequency.py::test_characters_recounted_from_the_file[JSJ-V2] SKIPPED [ 43%]
tests/test_13_frequency.py::test_characters_recounted_from_the_file[YN-DOCX] SKIPPED [ 43%]
tests/test_13_frequency.py::test_characters_recounted_from_the_file[YN-PDF] SKIPPED [ 43%]
tests/test_13_frequency.py::test_english_recounted_from_the_file SKIPPED [ 44%]
tests/test_13_frequency.py::test_keywords_recounted_from_the_file[JSJ-PDF] SKIPPED [ 44%]
tests/test_13_frequency.py::test_keywords_recounted_from_the_file[JSJ-RTF] SKIPPED [ 45%]
tests/test_13_frequency.py::test_keywords_recounted_from_the_file[JSJ-V2] SKIPPED [ 45%]
tests/test_13_frequency.py::test_keywords_recounted_from_the_file[YN-DOCX] SKIPPED [ 45%]
tests/test_13_frequency.py::test_keywords_recounted_from_the_file[YN-PDF] SKIPPED [ 46%]
tests/test_13_frequency.py::test_keywords_recounted_from_the_file[GC-PDF] SKIPPED [ 46%]
tests/test_13_frequency.py::test_tokens_give_back_every_sentence SKIPPED [ 46%]
tests/test_13_frequency.py::test_units_never_mix SKIPPED (original f...) [ 47%]
tests/test_13_frequency.py::test_identical_text_counts_once SKIPPED      [ 47%]
tests/test_13_frequency.py::test_every_normalised_place_leads_back_to_the_raw_text SKIPPED [ 47%]
tests/test_13_frequency.py::test_normalised_counts_change_only_by_the_listed_rules SKIPPED [ 48%]
tests/test_13_frequency.py::test_misread_english_forms_keep_their_raw_count SKIPPED [ 48%]
tests/test_13_frequency.py::test_only_the_existing_dictionary_is_used SKIPPED [ 48%]
tests/test_13_frequency.py::test_a_second_count_is_identical SKIPPED     [ 49%]
tests/test_13_frequency.py::test_changed_passages_are_refused SKIPPED    [ 49%]
tests/test_13_frequency.py::test_the_next_stage_is_still_closed SKIPPED  [ 49%]
tests/test_14_dissertation.py::test_stage_5g_finishes_without_problems SKIPPED [ 50%]
tests/test_14_dissertation.py::test_all_32_examples_are_there_once SKIPPED [ 50%]
tests/test_14_dissertation.py::test_every_wording_stands_on_the_stated_page SKIPPED [ 50%]
tests/test_14_dissertation.py::test_numbers_and_references_agree_with_the_pdf SKIPPED [ 51%]
tests/test_14_dissertation.py::test_statuses SKIPPED (original files...) [ 51%]
tests/test_14_dissertation.py::test_the_harbin_edition_is_never_claimed SKIPPED [ 51%]
tests/test_14_dissertation.py::test_earlier_track_a_records_agree_with_the_reconstruction SKIPPED [ 52%]
tests/test_14_dissertation.py::test_stage_5g_adds_nothing_to_track_a_or_the_dictionary SKIPPED [ 52%]
tests/test_14_dissertation.py::test_dictionary_rules SKIPPED (origin...) [ 52%]
tests/test_14_dissertation.py::test_quoted_terms_stand_in_a_quotation_and_new_ones_are_marked SKIPPED [ 53%]
tests/test_14_dissertation.py::test_the_review_list_of_stage_5g_marks_candidates SKIPPED [ 53%]
tests/test_14_dissertation.py::test_source_warning_is_visible SKIPPED    [ 53%]
tests/test_15_gate4.py::test_the_import_adds_32_records_and_changes_nothing_else PASSED [ 54%]
tests/test_15_gate4.py::test_an_import_needs_approval_and_happens_once PASSED [ 54%]
tests/test_15_gate4.py::test_a_changed_track_a_stops_the_import PASSED   [ 54%]
tests/test_15_gate4.py::test_records_keep_the_wording_and_the_open_case PASSED [ 55%]
tests/test_15_gate4.py::test_dictionary_keeps_all_entries_and_activates_none PASSED [ 55%]
tests/test_15_gate4.py::test_the_draft_search_configuration_is_read_by_nothing PASSED [ 56%]
tests/test_15_gate4.py::test_the_run_finishes_without_problems SKIPPED   [ 56%]
tests/test_15_gate4.py::test_every_name_place_is_listed_with_its_original_form SKIPPED [ 56%]
tests/test_15_gate4.py::test_new_normalised_counts_agree_with_a_plain_count SKIPPED [ 57%]
tests/test_15_gate4.py::test_madness_wording_stands_in_the_dissertation SKIPPED [ 57%]
tests/test_15_gate4.py::test_single_images_of_example_3_are_kept_apart SKIPPED [ 57%]
tests/test_15_gate4.py::test_the_workbook_is_blank_and_complete SKIPPED  [ 58%]
tests/test_15_gate4.py::test_the_source_warning_stays_visible SKIPPED    [ 58%]
tests/test_16_candidates.py::test_01_chinese_is_matched_exactly_and_not_by_words PASSED [ 58%]
tests/test_16_candidates.py::test_02_capitals_count_only_where_approved PASSED [ 59%]
tests/test_16_candidates.py::test_03_listed_variants_are_found_with_their_role PASSED [ 59%]
tests/test_16_candidates.py::test_04_and_05_no_stemming_and_no_automatic_plural PASSED [ 59%]
tests/test_16_candidates.py::test_06_a_listed_compound_is_kept_apart PASSED [ 60%]
tests/test_16_candidates.py::test_07_to_09_longest_form_first_and_the_shorter_is_kept PASSED [ 60%]
tests/test_16_candidates.py::test_08b_neighbours_and_crossing_forms_both_count PASSED [ 60%]
tests/test_16_candidates.py::test_08c_one_form_under_two_entries_is_one_match PASSED [ 61%]
tests/test_16_candidates.py::test_10_only_approved_normalisation_and_both_forms_are_shown PASSED [ 61%]
tests/test_16_candidates.py::test_10b_phrases_allow_space_and_hyphen_but_no_other_sign PASSED [ 61%]
tests/test_16_candidates.py::test_a_needed_word_and_a_source_limit_are_respected PASSED [ 62%]
tests/test_16_candidates.py::test_dictionary_is_valid_and_agrees_with_the_stored_one PASSED [ 62%]
tests/test_16_candidates.py::test_15_and_16_rejected_register_and_held_entries_have_no_search_form PASSED [ 62%]
tests/test_16_candidates.py::test_17_legacy_keywords_are_a_group_of_their_own PASSED [ 63%]
tests/test_16_candidates.py::test_a_form_outside_the_approved_text_is_refused PASSED [ 63%]
tests/test_16_candidates.py::test_the_run_has_no_problem_and_covers_six_sources SKIPPED [ 63%]
tests/test_16_candidates.py::test_11_to_14_text_offsets_links_and_fingerprints SKIPPED [ 64%]
tests/test_16_candidates.py::test_a_second_method_finds_the_same_places SKIPPED [ 64%]
tests/test_16_candidates.py::test_old_keywords_agree_with_stage_5c SKIPPED [ 64%]
tests/test_16_candidates.py::test_18_every_match_is_a_raw_match_and_nothing_is_decided SKIPPED [ 65%]
tests/test_16_candidates.py::test_19_the_same_text_counts_once SKIPPED   [ 65%]
tests/test_16_candidates.py::test_counts_add_up_and_units_stay_apart SKIPPED [ 65%]
tests/test_16_candidates.py::test_20_a_second_run_gives_the_same_files SKIPPED [ 66%]
tests/test_16_candidates.py::test_a_missing_source_or_a_changed_dictionary_stops_the_run SKIPPED [ 66%]
tests/test_17_dictionary_v11.py::test_the_stored_file_is_what_the_decisions_give PASSED [ 67%]
tests/test_17_dictionary_v11.py::test_version_1_is_still_the_default_and_unchanged PASSED [ 67%]
tests/test_17_dictionary_v11.py::test_all_ids_and_the_history_stay PASSED [ 67%]
tests/test_17_dictionary_v11.py::test_counts_of_the_dictionary PASSED    [ 68%]
tests/test_17_dictionary_v11.py::test_every_active_rule_finds_its_own_form PASSED [ 68%]
tests/test_17_dictionary_v11.py::test_rq01_laughing_verb_after_a_modifier PASSED [ 68%]
tests/test_17_dictionary_v11.py::test_rq03_glasses_is_out_only_at_listed_places PASSED [ 69%]
tests/test_17_dictionary_v11.py::test_rq05_closed_list_for_hate PASSED   [ 69%]
tests/test_17_dictionary_v11.py::test_rq06_cases PASSED                  [ 69%]
tests/test_17_dictionary_v11.py::test_rq06_miss_and_girl_are_apart PASSED [ 70%]
tests/test_17_dictionary_v11.py::test_rq06_the_pending_word_is_not_searched PASSED [ 70%]
tests/test_17_dictionary_v11.py::test_two_forms_of_one_entry_count_once PASSED [ 70%]
tests/test_17_dictionary_v11.py::test_a_wrong_change_is_refused[change0-does not stand in the author's decisions] PASSED [ 71%]
tests/test_17_dictionary_v11.py::test_a_wrong_change_is_refused[change1-the workbook says reject] PASSED [ 71%]
tests/test_17_dictionary_v11.py::test_a_wrong_change_is_refused[change2-may not be searched alone] PASSED [ 71%]
tests/test_17_dictionary_v11.py::test_the_stored_run_can_be_checked_place_by_place PASSED [ 72%]
tests/test_17_dictionary_v11.py::test_every_match_is_raw_and_nothing_is_decided PASSED [ 72%]
tests/test_17_dictionary_v11.py::test_rq01_rq02_and_rq04_are_recorded_for_every_place PASSED [ 72%]
tests/test_17_dictionary_v11.py::test_rq07_damaged_text_is_reported_and_the_match_stays PASSED [ 73%]
tests/test_17_dictionary_v11.py::test_run_c006_is_byte_identical PASSED  [ 73%]
tests/test_17_dictionary_v11.py::test_a_new_run_gives_the_stored_result SKIPPED [ 73%]
tests/test_18_dictionary_v12.py::test_the_stored_dictionary_is_valid PASSED [ 74%]
tests/test_18_dictionary_v12.py::test_only_two_entries_differ_from_v11 PASSED [ 74%]
tests/test_18_dictionary_v12.py::test_every_active_rule_finds_its_own_form PASSED [ 74%]
tests/test_18_dictionary_v12.py::test_jiji_is_approved_without_a_category PASSED [ 75%]
tests/test_18_dictionary_v12.py::test_jiji_stands_at_its_original_places_with_its_original_ids PASSED [ 75%]
tests/test_18_dictionary_v12.py::test_all_16_places_in_henbude_stay_and_do_not_count PASSED [ 75%]
tests/test_18_dictionary_v12.py::test_the_three_kinds_of_hate_add_up PASSED [ 76%]
tests/test_18_dictionary_v12.py::test_no_raw_match_was_lost_and_nothing_is_decided PASSED [ 76%]
tests/test_18_dictionary_v12.py::test_earlier_runs_are_unchanged[RUN-C006-332f1a5778ca04798b3b17727b5ad7777600a804775db64ddeaa941393da8852] PASSED [ 76%]
tests/test_18_dictionary_v12.py::test_earlier_runs_are_unchanged[RUN-C007-27961bb76e2c5104878b3f3e91459911b9c30d17ab51844e90d485511435d136] PASSED [ 77%]
tests/test_18_dictionary_v12.py::test_a_wrong_record_is_refused[dictionary_v1_2_changes.csv-change0-category must stay undecided] PASSED [ 77%]
tests/test_18_dictionary_v12.py::test_a_wrong_record_is_refused[evidence_places_v1_2.csv-change1-printed edition] PASSED [ 78%]
tests/test_18_dictionary_v12.py::test_a_wrong_record_is_refused[dictionary_decision_log.csv-change2-decision log] PASSED [ 78%]
tests/test_18_dictionary_v12.py::test_a_new_run_gives_the_stored_result SKIPPED [ 78%]
tests/test_19_derived_statistics.py::test_a_new_calculation_gives_the_stored_tables PASSED [ 79%]
tests/test_19_derived_statistics.py::test_the_two_files_of_one_text_are_linked PASSED [ 79%]
tests/test_19_derived_statistics.py::test_a_pair_that_disagrees_is_not_forced[surface_form-\u5bc2\u9759] PASSED [ 79%]
tests/test_19_derived_statistics.py::test_a_pair_that_disagrees_is_not_forced[term_id-ST-001] PASSED [ 80%]
tests/test_19_derived_statistics.py::test_a_pair_that_disagrees_is_not_forced[overlap_status-contained] PASSED [ 80%]
tests/test_19_derived_statistics.py::test_a_missing_partner_and_another_version_stay_apart PASSED [ 80%]
tests/test_19_derived_statistics.py::test_other_files_are_never_linked PASSED [ 81%]
tests/test_19_derived_statistics.py::test_contradicting_records_are_reported PASSED [ 81%]
tests/test_19_derived_statistics.py::test_run_folders_are_protected PASSED [ 81%]
tests/test_20_units_and_text.py::test_texts_are_rebuilt_byte_for_byte SKIPPED [ 82%]
tests/test_20_units_and_text.py::test_a_place_is_found_by_position_and_by_id SKIPPED [ 82%]
tests/test_20_units_and_text.py::test_units_are_the_positions_of_run_c008 PASSED [ 82%]
tests/test_20_units_and_text.py::test_a_store_is_never_created_twice PASSED [ 83%]
tests/test_20_units_and_text.py::test_a_new_store_holds_no_decision PASSED [ 83%]
tests/test_20_units_and_text.py::test_history_of_a_decision PASSED       [ 83%]
tests/test_20_units_and_text.py::test_a_rejected_candidate PASSED        [ 84%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes0-needs lexical_validation] PASSED [ 84%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes1-needs literal_figurative] PASSED [ 84%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes2-needs literal_figurative] PASSED [ 85%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes3-not an allowed value] PASSED [ 85%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes4-needs a note] PASSED [ 85%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes5-needs a note] PASSED [ 86%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes6-no decision to withdraw|needs a note] PASSED [ 86%]
tests/test_20_units_and_text.py::test_a_later_step_is_never_more_certain_than_the_first PASSED [ 86%]
tests/test_20_units_and_text.py::test_a_category_is_independent_of_the_mechanism PASSED [ 87%]
tests/test_20_units_and_text.py::test_only_a_registered_reviewer_decides PASSED [ 87%]
tests/test_20_units_and_text.py::test_a_changed_history_is_found PASSED  [ 87%]
tests/test_20_units_and_text.py::test_a_row_added_by_hand_is_found PASSED [ 88%]
tests/test_20_units_and_text.py::test_protected_files PASSED             [ 88%]
tests/test_20_units_and_text.py::test_shared_blocks_of_one_language PASSED [ 89%]
tests/test_20_units_and_text.py::test_sentences_of_two_languages PASSED  [ 89%]
tests/test_21_workbooks_and_reports.py::test_an_export_records_nothing_and_shows_no_decision SKIPPED [ 89%]
tests/test_21_workbooks_and_reports.py::test_english_places_show_the_chinese_side SKIPPED [ 90%]
tests/test_21_workbooks_and_reports.py::test_dry_run_import_and_second_import SKIPPED [ 90%]
tests/test_21_workbooks_and_reports.py::test_a_revision_is_a_new_event_and_old_workbooks_are_refused SKIPPED [ 90%]
tests/test_21_workbooks_and_reports.py::test_wrong_rows_are_reported_and_good_rows_are_kept SKIPPED [ 91%]
tests/test_21_workbooks_and_reports.py::test_no_import_without_name_and_approval[answers0-not approved] SKIPPED [ 91%]
tests/test_21_workbooks_and_reports.py::test_no_import_without_name_and_approval[answers1-not approved] SKIPPED [ 91%]
tests/test_21_workbooks_and_reports.py::test_no_import_without_name_and_approval[answers2-not listed] SKIPPED [ 92%]
tests/test_21_workbooks_and_reports.py::test_no_import_without_name_and_approval[answers3-not listed] SKIPPED [ 92%]
tests/test_21_workbooks_and_reports.py::test_a_new_place_is_added_and_can_be_annotated SKIPPED [ 92%]
tests/test_21_workbooks_and_reports.py::test_the_waiting_workbook_is_mapped_and_not_imported PASSED [ 93%]
tests/test_21_workbooks_and_reports.py::test_a_returned_imp002_can_be_imported PASSED [ 93%]
tests/test_21_workbooks_and_reports.py::test_a_changed_or_unapproved_imp002_is_refused[None-None-not approved] PASSED [ 93%]
tests/test_21_workbooks_and_reports.py::test_a_changed_or_unapproved_imp002_is_refused[yes-<lambda>-differs0] PASSED [ 94%]
tests/test_21_workbooks_and_reports.py::test_a_changed_or_unapproved_imp002_is_refused[yes-<lambda>-differs1] PASSED [ 94%]
tests/test_21_workbooks_and_reports.py::test_a_changed_or_unapproved_imp002_is_refused[yes-<lambda>-differs2] PASSED [ 94%]
tests/test_21_workbooks_and_reports.py::test_unknown_columns_are_reported_and_kept PASSED [ 95%]
tests/test_21_workbooks_and_reports.py::test_span_and_alignment_reviews PASSED [ 95%]
tests/test_21_workbooks_and_reports.py::test_runs_have_no_problem_and_change_nothing SKIPPED [ 95%]
tests/test_21_workbooks_and_reports.py::test_every_position_has_one_result_in_the_other_chinese_text SKIPPED [ 96%]
tests/test_21_workbooks_and_reports.py::test_no_correspondence_is_claimed_without_evidence SKIPPED [ 96%]
tests/test_21_workbooks_and_reports.py::test_statistics_count_decisions_and_nothing_else SKIPPED [ 96%]
tests/test_21_workbooks_and_reports.py::test_every_statistic_names_its_unit_and_population SKIPPED [ 97%]
tests/test_21_workbooks_and_reports.py::test_lexical_table_repeats_the_accepted_run SKIPPED [ 97%]
tests/test_21_workbooks_and_reports.py::test_reports_are_repeatable SKIPPED [ 97%]
tests/test_21_workbooks_and_reports.py::test_all_checks_pass_and_failures_are_seen SKIPPED [ 98%]
tests/test_21_workbooks_and_reports.py::test_checks_say_what_they_could_not_test PASSED [ 98%]
tests/test_21_workbooks_and_reports.py::test_the_command_line_import_keeps_a_copy SKIPPED [ 98%]
tests/test_21_workbooks_and_reports.py::test_one_entry_point PASSED      [ 99%]
tests/test_22_publication.py::test_no_package_holds_originals_or_complete_texts PASSED [ 99%]
tests/test_22_publication.py::test_the_public_package_holds_no_passage_of_the_texts SKIPPED [100%]

=========================== short test summary info ============================
SKIPPED [6] tests/conftest.py:53: original files are not installed; see README, step 2
SKIPPED [1] tests/test_01_sources.py:14: original files are not installed; see README, step 2
SKIPPED [1] tests/test_01_sources.py:29: original files are not installed; see README, step 2
SKIPPED [1] tests/test_02_extraction.py:20: original files are not installed; see README, step 2
SKIPPED [1] tests/test_02_extraction.py:31: original files are not installed; see README, step 2
SKIPPED [1] tests/test_02_extraction.py:37: original files are not installed; see README, step 2
SKIPPED [1] tests/test_02_extraction.py:43: original files are not installed; see README, step 2
SKIPPED [1] tests/test_02_extraction.py:51: original files are not installed; see README, step 2
SKIPPED [1] tests/test_02_extraction.py:56: original files are not installed; see README, step 2
SKIPPED [1] tests/test_02_extraction.py:62: original files are not installed; see README, step 2
SKIPPED [1] tests/test_03_passages_markings.py:6: original files are not installed; see README, step 2
SKIPPED [1] tests/test_03_passages_markings.py:12: original files are not installed; see README, step 2
SKIPPED [1] tests/test_03_passages_markings.py:17: original files are not installed; see README, step 2
SKIPPED [1] tests/test_03_passages_markings.py:23: original files are not installed; see README, step 2
SKIPPED [1] tests/test_03_passages_markings.py:31: original files are not installed; see README, step 2
SKIPPED [1] tests/test_03_passages_markings.py:37: original files are not installed; see README, step 2
SKIPPED [1] tests/test_03_passages_markings.py:44: original files are not installed; see README, step 2
SKIPPED [1] tests/test_03_passages_markings.py:63: original files are not installed; see README, step 2
SKIPPED [1] tests/test_03_passages_markings.py:74: original files are not installed; see README, step 2
SKIPPED [1] tests/test_04_language_frequency.py:37: original files are not installed; see README, step 2
SKIPPED [1] tests/test_04_language_frequency.py:43: original files are not installed; see README, step 2
SKIPPED [1] tests/test_04_language_frequency.py:61: original files are not installed; see README, step 2
SKIPPED [1] tests/test_04_language_frequency.py:66: original files are not installed; see README, step 2
SKIPPED [1] tests/test_04_language_frequency.py:77: original files are not installed; see README, step 2
SKIPPED [1] tests/test_04_language_frequency.py:85: original files are not installed; see README, step 2
SKIPPED [1] tests/test_04_language_frequency.py:90: original files are not installed; see README, step 2
SKIPPED [1] tests/test_05_comparison.py:13: original files are not installed; see README, step 2
SKIPPED [1] tests/test_05_comparison.py:18: original files are not installed; see README, step 2
SKIPPED [1] tests/test_05_comparison.py:23: original files are not installed; see README, step 2
SKIPPED [1] tests/test_05_comparison.py:28: original files are not installed; see README, step 2
SKIPPED [1] tests/test_05_comparison.py:34: original files are not installed; see README, step 2
SKIPPED [1] tests/test_07_spans.py:6: original files are not installed; see README, step 2
SKIPPED [1] tests/test_07_spans.py:11: original files are not installed; see README, step 2
SKIPPED [1] tests/test_07_spans.py:41: original files are not installed; see README, step 2
SKIPPED [1] tests/test_07_spans.py:45: original files are not installed; see README, step 2
SKIPPED [1] tests/test_08_pipeline.py:21: original files are not installed; see README, step 2
SKIPPED [1] tests/test_08_pipeline.py:25: original files are not installed; see README, step 2
SKIPPED [1] tests/test_08_pipeline.py:32: original files are not installed; see README, step 2
SKIPPED [1] tests/test_08_pipeline.py:40: original files are not installed; see README, step 2
SKIPPED [1] tests/test_08_pipeline.py:47: original files are not installed; see README, step 2
SKIPPED [1] tests/test_08_pipeline.py:53: original files are not installed; see README, step 2
SKIPPED [1] tests/test_08_pipeline.py:60: original files are not installed; see README, step 2
SKIPPED [1] tests/test_08_pipeline.py:65: original files are not installed; see README, step 2
SKIPPED [1] tests/test_09_review_sheets.py:12: original files are not installed; see README, step 2
SKIPPED [1] tests/test_09_review_sheets.py:19: original files are not installed; see README, step 2
SKIPPED [1] tests/test_09_review_sheets.py:26: original files are not installed; see README, step 2
SKIPPED [1] tests/test_09_review_sheets.py:37: original files are not installed; see README, step 2
SKIPPED [1] tests/test_11_corpus.py:7: original files are not installed; see README, step 2
SKIPPED [1] tests/test_11_corpus.py:11: original files are not installed; see README, step 2
SKIPPED [1] tests/test_11_corpus.py:18: original files are not installed; see README, step 2
SKIPPED [1] tests/test_11_corpus.py:22: original files are not installed; see README, step 2
SKIPPED [1] tests/test_11_corpus.py:30: original files are not installed; see README, step 2
SKIPPED [1] tests/test_11_corpus.py:36: original files are not installed; see README, step 2
SKIPPED [1] tests/test_11_corpus.py:45: original files are not installed; see README, step 2
SKIPPED [1] tests/test_11_corpus.py:50: original files are not installed; see README, step 2
SKIPPED [1] tests/test_11_corpus.py:65: original files are not installed; see README, step 2
SKIPPED [1] tests/test_11_corpus.py:72: original files are not installed; see README, step 2
SKIPPED [1] tests/test_12_segmentation.py:10: original files are not installed; see README, step 2
SKIPPED [1] tests/test_12_segmentation.py:14: original files are not installed; see README, step 2
SKIPPED [1] tests/test_12_segmentation.py:23: original files are not installed; see README, step 2
SKIPPED [1] tests/test_12_segmentation.py:34: original files are not installed; see README, step 2
SKIPPED [1] tests/test_12_segmentation.py:42: original files are not installed; see README, step 2
SKIPPED [1] tests/test_12_segmentation.py:60: original files are not installed; see README, step 2
SKIPPED [1] tests/test_12_segmentation.py:74: original files are not installed; see README, step 2
SKIPPED [1] tests/test_12_segmentation.py:80: original files are not installed; see README, step 2
SKIPPED [1] tests/test_12_segmentation.py:88: original files are not installed; see README, step 2
SKIPPED [1] tests/test_13_frequency.py:27: original files are not installed; see README, step 2
SKIPPED [5] tests/test_13_frequency.py:31: original files are not installed; see README, step 2
SKIPPED [1] tests/test_13_frequency.py:41: original files are not installed; see README, step 2
SKIPPED [6] tests/test_13_frequency.py:54: original files are not installed; see README, step 2
SKIPPED [1] tests/test_13_frequency.py:66: original files are not installed; see README, step 2
SKIPPED [1] tests/test_13_frequency.py:72: original files are not installed; see README, step 2
SKIPPED [1] tests/test_13_frequency.py:79: original files are not installed; see README, step 2
SKIPPED [1] tests/test_13_frequency.py:87: original files are not installed; see README, step 2
SKIPPED [1] tests/test_13_frequency.py:98: original files are not installed; see README, step 2
SKIPPED [1] tests/test_13_frequency.py:107: original files are not installed; see README, step 2
SKIPPED [1] tests/test_13_frequency.py:114: original files are not installed; see README, step 2
SKIPPED [1] tests/test_13_frequency.py:120: original files are not installed; see README, step 2
SKIPPED [1] tests/test_13_frequency.py:127: original files are not installed; see README, step 2
SKIPPED [1] tests/test_13_frequency.py:138: original files are not installed; see README, step 2
SKIPPED [1] tests/test_14_dissertation.py:32: original files are not installed; see README, step 2
SKIPPED [1] tests/test_14_dissertation.py:36: original files are not installed; see README, step 2
SKIPPED [1] tests/test_14_dissertation.py:42: original files are not installed; see README, step 2
SKIPPED [1] tests/test_14_dissertation.py:49: original files are not installed; see README, step 2
SKIPPED [1] tests/test_14_dissertation.py:56: original files are not installed; see README, step 2
SKIPPED [1] tests/test_14_dissertation.py:63: original files are not installed; see README, step 2
SKIPPED [1] tests/test_14_dissertation.py:68: original files are not installed; see README, step 2
SKIPPED [1] tests/test_14_dissertation.py:74: original files are not installed; see README, step 2
SKIPPED [1] tests/test_14_dissertation.py:83: original files are not installed; see README, step 2
SKIPPED [1] tests/test_14_dissertation.py:92: original files are not installed; see README, step 2
SKIPPED [1] tests/test_14_dissertation.py:101: original files are not installed; see README, step 2
SKIPPED [1] tests/test_14_dissertation.py:108: original files are not installed; see README, step 2
SKIPPED [1] tests/test_15_gate4.py:104: original files are not installed; see README, step 2
SKIPPED [1] tests/test_15_gate4.py:108: original files are not installed; see README, step 2
SKIPPED [1] tests/test_15_gate4.py:122: original files are not installed; see README, step 2
SKIPPED [1] tests/test_15_gate4.py:132: original files are not installed; see README, step 2
SKIPPED [1] tests/test_15_gate4.py:141: original files are not installed; see README, step 2
SKIPPED [1] tests/test_15_gate4.py:147: original files are not installed; see README, step 2
SKIPPED [1] tests/test_15_gate4.py:156: original files are not installed; see README, step 2
SKIPPED [1] tests/test_16_candidates.py:163: original files are not installed; see README, step 2
SKIPPED [1] tests/test_16_candidates.py:169: original files are not installed; see README, step 2
SKIPPED [1] tests/test_16_candidates.py:183: original files are not installed; see README, step 2
SKIPPED [1] tests/test_16_candidates.py:213: original files are not installed; see README, step 2
SKIPPED [1] tests/test_16_candidates.py:221: original files are not installed; see README, step 2
SKIPPED [1] tests/test_16_candidates.py:231: original files are not installed; see README, step 2
SKIPPED [1] tests/test_16_candidates.py:240: original files are not installed; see README, step 2
SKIPPED [1] tests/test_16_candidates.py:250: original files are not installed; see README, step 2
SKIPPED [1] tests/test_16_candidates.py:257: original files are not installed; see README, step 2
SKIPPED [1] tests/test_17_dictionary_v11.py:166: original files are not installed; see README, step 2
SKIPPED [1] tests/test_18_dictionary_v12.py:100: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:52: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:74: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:85: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:101: original files are not installed; see README, step 2
SKIPPED [4] tests/test_21_workbooks_and_reports.py:110: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:116: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:223: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:230: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:239: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:249: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:261: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:267: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:272: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:282: original files are not installed; see README, step 2
SKIPPED [1] tests/test_21_workbooks_and_reports.py:299: original files are not installed; see README, step 2
====================== 149 passed, 142 skipped in 32.54s =======================
```

### Tests with the original files; a skip counts as a failure (exit code 0)

```
============================= test session starts ==============================
platform linux -- Python 3.13.18, pytest-9.1.1, pluggy-1.7.0 -- TEST_FOLDER/venv/bin/python
rootdir: TEST_FOLDER/jinsuoji_analysis
configfile: pyproject.toml
testpaths: tests
collecting ... collected 291 items

tests/test_01_sources.py::test_originals_match_registered_fingerprints PASSED [  0%]
tests/test_01_sources.py::test_originals_unchanged_after_a_full_run PASSED [  0%]
tests/test_01_sources.py::test_changed_original_stops_the_run PASSED     [  1%]
tests/test_01_sources.py::test_identical_text_keeps_both_source_records PASSED [  1%]
tests/test_01_sources.py::test_track_a_cannot_be_written PASSED          [  1%]
tests/test_01_sources.py::test_changed_track_a_is_detected PASSED        [  2%]
tests/test_01_sources.py::test_edited_history_is_detected_but_growth_is_allowed PASSED [  2%]
tests/test_01_sources.py::test_full_corpus_scope_is_refused PASSED       [  2%]
tests/test_02_extraction.py::test_chinese_normalisation_removes_only_whitespace PASSED [  3%]
tests/test_02_extraction.py::test_english_normalisation_keeps_case_and_punctuation PASSED [  3%]
tests/test_02_extraction.py::test_nothing_is_lost_except_whitespace_and_declared_furniture PASSED [  3%]
tests/test_02_extraction.py::test_every_position_leads_back_to_the_same_character PASSED [  4%]
tests/test_02_extraction.py::test_position_map_rebuilds_all_positions PASSED [  4%]
tests/test_02_extraction.py::test_extraction_is_reproducible PASSED      [  4%]
tests/test_02_extraction.py::test_page_notes_stay_out_of_the_text PASSED [  5%]
tests/test_02_extraction.py::test_later_comment_is_outside_the_literary_text PASSED [  5%]
tests/test_02_extraction.py::test_known_problems_are_located_and_not_repaired PASSED [  5%]
tests/test_02_extraction.py::test_plain_text_in_two_encodings PASSED     [  6%]
tests/test_02_extraction.py::test_unreadable_text_is_an_error_not_a_guess PASSED [  6%]
tests/test_03_passages_markings.py::test_all_passages_reproduce_the_stored_text PASSED [  6%]
tests/test_03_passages_markings.py::test_original_text_differs_from_normalised_text_only_in_whitespace PASSED [  7%]
tests/test_03_passages_markings.py::test_passages_name_file_page_and_paragraph PASSED [  7%]
tests/test_03_passages_markings.py::test_segments_cover_the_passages PASSED [  7%]
tests/test_03_passages_markings.py::test_register_of_304_markings_is_unchanged PASSED [  8%]
tests/test_03_passages_markings.py::test_text_match_never_hides_what_the_register_lacks PASSED [  8%]
tests/test_03_passages_markings.py::test_locations_and_the_nine_open_ones PASSED [  8%]
tests/test_03_passages_markings.py::test_text_comparison_labels PASSED   [  9%]
tests/test_03_passages_markings.py::test_a_changed_mark_is_reported_field_by_field PASSED [  9%]
tests/test_03_passages_markings.py::test_one_marking_links_to_several_passages PASSED [  9%]
tests/test_03_passages_markings.py::test_one_passage_links_to_several_markings_and_partial_overlap_is_kept PASSED [ 10%]
tests/test_03_passages_markings.py::test_real_partial_overlap PASSED     [ 10%]
tests/test_04_language_frequency.py::test_counting_units PASSED          [ 10%]
tests/test_04_language_frequency.py::test_names_stay_whole_and_text_is_preserved PASSED [ 11%]
tests/test_04_language_frequency.py::test_variant_forms_match_without_changing_the_text PASSED [ 11%]
tests/test_04_language_frequency.py::test_longest_form_wins_and_whole_english_words_only PASSED [ 12%]
tests/test_04_language_frequency.py::test_sample_matches_equal_the_reviewed_expressions PASSED [ 12%]
tests/test_04_language_frequency.py::test_manual_entries_are_not_in_group_counts PASSED [ 12%]
tests/test_04_language_frequency.py::test_rate_uses_the_right_unit PASSED [ 13%]
tests/test_04_language_frequency.py::test_overlapping_passages_are_refused PASSED [ 13%]
tests/test_04_language_frequency.py::test_sources_are_counted_separately PASSED [ 13%]
tests/test_04_language_frequency.py::test_concordance_points_to_the_word PASSED [ 14%]
tests/test_04_language_frequency.py::test_every_frequency_row_names_its_denominator PASSED [ 14%]
tests/test_04_language_frequency.py::test_chinese_and_english_never_share_a_table PASSED [ 14%]
tests/test_04_language_frequency.py::test_raw_counts_are_the_same_as_in_the_stage_4_run PASSED [ 15%]
tests/test_04_language_frequency.py::test_chinese_segmentation_of_the_stored_passages PASSED [ 15%]
tests/test_04_language_frequency.py::test_fixed_chinese_sentence_is_segmented_as_recorded PASSED [ 15%]
tests/test_04_language_frequency.py::test_stored_passages_give_the_32_reviewed_matches PASSED [ 16%]
tests/test_05_comparison.py::test_neutral_labels[\uff0c-\u3002-punctuation] PASSED [ 16%]
tests/test_05_comparison.py::test_neutral_labels[-\uff0c-punctuation] PASSED [ 16%]
tests/test_05_comparison.py::test_neutral_labels[\u967d-\u9633-orthographic_variant] PASSED [ 17%]
tests/test_05_comparison.py::test_neutral_labels[-\u592a\u592a-only_in_b] PASSED [ 17%]
tests/test_05_comparison.py::test_neutral_labels[\u592a\u592a--only_in_a] PASSED [ 17%]
tests/test_05_comparison.py::test_neutral_labels[\u6708-\u65e5-wording] PASSED [ 18%]
tests/test_05_comparison.py::test_neutral_labels[\u4eba-\u4eba\u90fd\u9f50\u4e86\u5427-longer_in_b] PASSED [ 18%]
tests/test_05_comparison.py::test_neutral_labels[\u4eba\u90fd\u9f50\u4e86\u5427-\u4eba-longer_in_a] PASSED [ 18%]
tests/test_05_comparison.py::test_spelling_difference_in_the_full_moon_passage PASSED [ 19%]
tests/test_05_comparison.py::test_known_gap_is_not_called_an_omission PASSED [ 19%]
tests/test_05_comparison.py::test_no_label_names_a_strategy_or_intention PASSED [ 19%]
tests/test_05_comparison.py::test_character_comparison_needs_one_language PASSED [ 20%]
tests/test_05_comparison.py::test_unconfirmed_alignments_stay_unresolved PASSED [ 20%]
tests/test_06_annotations.py::test_dimensions_are_separate_tables PASSED [ 20%]
tests/test_06_annotations.py::test_literal_word_can_carry_a_category_and_a_word_can_have_several PASSED [ 21%]
tests/test_06_annotations.py::test_events_show_previous_decision_reviewer_and_batch PASSED [ 21%]
tests/test_06_annotations.py::test_provisional_decisions_are_not_verified_results PASSED [ 21%]
tests/test_06_annotations.py::test_waiting_workbook_is_not_imported PASSED [ 22%]
tests/test_06_annotations.py::test_first_review_import_can_be_repeated_exactly PASSED [ 22%]
tests/test_06_annotations.py::test_same_workbook_twice_adds_nothing PASSED [ 23%]
tests/test_06_annotations.py::test_revision_appends_and_keeps_history PASSED [ 23%]
tests/test_06_annotations.py::test_resaved_copy_adds_nothing_new PASSED  [ 23%]
tests/test_06_annotations.py::test_verified_only_after_an_explicit_decision PASSED [ 24%]
tests/test_06_annotations.py::test_incomplete_and_invalid_rows_are_reported PASSED [ 24%]
tests/test_06_annotations.py::test_evidence_is_stored_with_the_event PASSED [ 24%]
tests/test_06_annotations.py::test_history_refuses_duplicate_and_orphan_events PASSED [ 25%]
tests/test_07_spans.py::test_spans_fit_their_passages_and_expressions PASSED [ 25%]
tests/test_07_spans.py::test_wrong_span_is_caught PASSED                 [ 25%]
tests/test_07_spans.py::test_word_can_be_literal_inside_a_figurative_span PASSED [ 26%]
tests/test_07_spans.py::test_span_history_is_append_only PASSED          [ 26%]
tests/test_07_spans.py::test_span_decision_needs_a_reason PASSED         [ 26%]
tests/test_07_spans.py::test_all_spans_await_a_human_decision PASSED     [ 27%]
tests/test_07_spans.py::test_expression_ids_are_unchanged PASSED         [ 27%]
tests/test_08_pipeline.py::test_earlier_runs_are_as_delivered PASSED     [ 27%]
tests/test_08_pipeline.py::test_run_finishes_without_problems PASSED     [ 28%]
tests/test_08_pipeline.py::test_all_required_reports_exist PASSED        [ 28%]
tests/test_08_pipeline.py::test_two_runs_give_identical_outputs PASSED   [ 28%]
tests/test_08_pipeline.py::test_run_records_tools_and_settings PASSED    [ 29%]
tests/test_08_pipeline.py::test_a_run_never_changes_track_a_or_decisions PASSED [ 29%]
tests/test_08_pipeline.py::test_tracks_stay_distinguishable PASSED       [ 29%]
tests/test_08_pipeline.py::test_yuannu_never_enters_the_dissertation_scope PASSED [ 30%]
tests/test_08_pipeline.py::test_unresolved_list_covers_every_open_decision PASSED [ 30%]
tests/test_09_review_sheets.py::test_span_workbook_has_the_ten_spans_and_no_answers PASSED [ 30%]
tests/test_09_review_sheets.py::test_span_positions_and_context_in_the_workbook PASSED [ 31%]
tests/test_09_review_sheets.py::test_alignment_workbook_shows_both_complete_texts PASSED [ 31%]
tests/test_09_review_sheets.py::test_result_and_source_condition_are_separate_lists PASSED [ 31%]
tests/test_09_review_sheets.py::test_building_the_workbooks_records_nothing PASSED [ 32%]
tests/test_10_schema.py::test_new_tables_match_the_migration_and_hold_no_violation PASSED [ 32%]
tests/test_10_schema.py::test_only_the_expected_tables_are_filled PASSED [ 32%]
tests/test_10_schema.py::test_migration_never_rewrites_a_table PASSED    [ 33%]
tests/test_10_schema.py::test_migration_only_creates_new_tables PASSED   [ 33%]
tests/test_10_schema.py::test_wrong_rows_are_found PASSED                [ 34%]
tests/test_10_schema.py::test_later_stages_are_closed PASSED             [ 34%]
tests/test_11_corpus.py::test_preparation_finishes_without_problems PASSED [ 34%]
tests/test_11_corpus.py::test_every_registered_file_is_in_the_inventory PASSED [ 35%]
tests/test_11_corpus.py::test_every_character_is_used_or_listed_as_excluded PASSED [ 35%]
tests/test_11_corpus.py::test_later_comment_and_other_works_are_excluded PASSED [ 35%]
tests/test_11_corpus.py::test_pdf_and_rtf_hold_one_text_but_stay_two_records PASSED [ 36%]
tests/test_11_corpus.py::test_the_two_yuannu_copies_are_not_merged PASSED [ 36%]
tests/test_11_corpus.py::test_misread_name_is_left_as_it_is PASSED       [ 36%]
tests/test_11_corpus.py::test_differences_point_to_the_stored_text PASSED [ 37%]
tests/test_11_corpus.py::test_comparison_accounts_for_all_characters PASSED [ 37%]
tests/test_11_corpus.py::test_preparation_can_be_repeated PASSED         [ 37%]
tests/test_11_corpus.py::test_preparation_changes_no_record PASSED       [ 38%]
tests/test_12_segmentation.py::test_segmentation_finishes_without_problems PASSED [ 38%]
tests/test_12_segmentation.py::test_all_sources_are_covered_and_add_up PASSED [ 38%]
tests/test_12_segmentation.py::test_sentences_give_back_the_literary_text PASSED [ 39%]
tests/test_12_segmentation.py::test_ids_are_unique_permanent_and_never_a_sample_id PASSED [ 39%]
tests/test_12_segmentation.py::test_a_second_run_gives_the_same_ids_and_adds_none PASSED [ 39%]
tests/test_12_segmentation.py::test_new_text_gets_a_new_number PASSED    [ 40%]
tests/test_12_segmentation.py::test_sample_records_stay_traceable_and_unchanged PASSED [ 40%]
tests/test_12_segmentation.py::test_original_records_have_not_changed PASSED [ 40%]
tests/test_12_segmentation.py::test_scenes_follow_the_word_folders PASSED [ 41%]
tests/test_12_segmentation.py::test_the_two_open_questions_are_documented PASSED [ 41%]
tests/test_12_segmentation.py::test_sentence_rules PASSED                [ 41%]
tests/test_13_frequency.py::test_frequency_finishes_without_problems PASSED [ 42%]
tests/test_13_frequency.py::test_characters_recounted_from_the_file[JSJ-PDF] PASSED [ 42%]
tests/test_13_frequency.py::test_characters_recounted_from_the_file[JSJ-RTF] PASSED [ 42%]
tests/test_13_frequency.py::test_characters_recounted_from_the_file[JSJ-V2] PASSED [ 43%]
tests/test_13_frequency.py::test_characters_recounted_from_the_file[YN-DOCX] PASSED [ 43%]
tests/test_13_frequency.py::test_characters_recounted_from_the_file[YN-PDF] PASSED [ 43%]
tests/test_13_frequency.py::test_english_recounted_from_the_file PASSED  [ 44%]
tests/test_13_frequency.py::test_keywords_recounted_from_the_file[JSJ-PDF] PASSED [ 44%]
tests/test_13_frequency.py::test_keywords_recounted_from_the_file[JSJ-RTF] PASSED [ 45%]
tests/test_13_frequency.py::test_keywords_recounted_from_the_file[JSJ-V2] PASSED [ 45%]
tests/test_13_frequency.py::test_keywords_recounted_from_the_file[YN-DOCX] PASSED [ 45%]
tests/test_13_frequency.py::test_keywords_recounted_from_the_file[YN-PDF] PASSED [ 46%]
tests/test_13_frequency.py::test_keywords_recounted_from_the_file[GC-PDF] PASSED [ 46%]
tests/test_13_frequency.py::test_tokens_give_back_every_sentence PASSED  [ 46%]
tests/test_13_frequency.py::test_units_never_mix PASSED                  [ 47%]
tests/test_13_frequency.py::test_identical_text_counts_once PASSED       [ 47%]
tests/test_13_frequency.py::test_every_normalised_place_leads_back_to_the_raw_text PASSED [ 47%]
tests/test_13_frequency.py::test_normalised_counts_change_only_by_the_listed_rules PASSED [ 48%]
tests/test_13_frequency.py::test_misread_english_forms_keep_their_raw_count PASSED [ 48%]
tests/test_13_frequency.py::test_only_the_existing_dictionary_is_used PASSED [ 48%]
tests/test_13_frequency.py::test_a_second_count_is_identical PASSED      [ 49%]
tests/test_13_frequency.py::test_changed_passages_are_refused PASSED     [ 49%]
tests/test_13_frequency.py::test_the_next_stage_is_still_closed PASSED   [ 49%]
tests/test_14_dissertation.py::test_stage_5g_finishes_without_problems PASSED [ 50%]
tests/test_14_dissertation.py::test_all_32_examples_are_there_once PASSED [ 50%]
tests/test_14_dissertation.py::test_every_wording_stands_on_the_stated_page PASSED [ 50%]
tests/test_14_dissertation.py::test_numbers_and_references_agree_with_the_pdf PASSED [ 51%]
tests/test_14_dissertation.py::test_statuses PASSED                      [ 51%]
tests/test_14_dissertation.py::test_the_harbin_edition_is_never_claimed PASSED [ 51%]
tests/test_14_dissertation.py::test_earlier_track_a_records_agree_with_the_reconstruction PASSED [ 52%]
tests/test_14_dissertation.py::test_stage_5g_adds_nothing_to_track_a_or_the_dictionary PASSED [ 52%]
tests/test_14_dissertation.py::test_dictionary_rules PASSED              [ 52%]
tests/test_14_dissertation.py::test_quoted_terms_stand_in_a_quotation_and_new_ones_are_marked PASSED [ 53%]
tests/test_14_dissertation.py::test_the_review_list_of_stage_5g_marks_candidates PASSED [ 53%]
tests/test_14_dissertation.py::test_source_warning_is_visible PASSED     [ 53%]
tests/test_15_gate4.py::test_the_import_adds_32_records_and_changes_nothing_else PASSED [ 54%]
tests/test_15_gate4.py::test_an_import_needs_approval_and_happens_once PASSED [ 54%]
tests/test_15_gate4.py::test_a_changed_track_a_stops_the_import PASSED   [ 54%]
tests/test_15_gate4.py::test_records_keep_the_wording_and_the_open_case PASSED [ 55%]
tests/test_15_gate4.py::test_dictionary_keeps_all_entries_and_activates_none PASSED [ 55%]
tests/test_15_gate4.py::test_the_draft_search_configuration_is_read_by_nothing PASSED [ 56%]
tests/test_15_gate4.py::test_the_run_finishes_without_problems PASSED    [ 56%]
tests/test_15_gate4.py::test_every_name_place_is_listed_with_its_original_form PASSED [ 56%]
tests/test_15_gate4.py::test_new_normalised_counts_agree_with_a_plain_count PASSED [ 57%]
tests/test_15_gate4.py::test_madness_wording_stands_in_the_dissertation PASSED [ 57%]
tests/test_15_gate4.py::test_single_images_of_example_3_are_kept_apart PASSED [ 57%]
tests/test_15_gate4.py::test_the_workbook_is_blank_and_complete PASSED   [ 58%]
tests/test_15_gate4.py::test_the_source_warning_stays_visible PASSED     [ 58%]
tests/test_16_candidates.py::test_01_chinese_is_matched_exactly_and_not_by_words PASSED [ 58%]
tests/test_16_candidates.py::test_02_capitals_count_only_where_approved PASSED [ 59%]
tests/test_16_candidates.py::test_03_listed_variants_are_found_with_their_role PASSED [ 59%]
tests/test_16_candidates.py::test_04_and_05_no_stemming_and_no_automatic_plural PASSED [ 59%]
tests/test_16_candidates.py::test_06_a_listed_compound_is_kept_apart PASSED [ 60%]
tests/test_16_candidates.py::test_07_to_09_longest_form_first_and_the_shorter_is_kept PASSED [ 60%]
tests/test_16_candidates.py::test_08b_neighbours_and_crossing_forms_both_count PASSED [ 60%]
tests/test_16_candidates.py::test_08c_one_form_under_two_entries_is_one_match PASSED [ 61%]
tests/test_16_candidates.py::test_10_only_approved_normalisation_and_both_forms_are_shown PASSED [ 61%]
tests/test_16_candidates.py::test_10b_phrases_allow_space_and_hyphen_but_no_other_sign PASSED [ 61%]
tests/test_16_candidates.py::test_a_needed_word_and_a_source_limit_are_respected PASSED [ 62%]
tests/test_16_candidates.py::test_dictionary_is_valid_and_agrees_with_the_stored_one PASSED [ 62%]
tests/test_16_candidates.py::test_15_and_16_rejected_register_and_held_entries_have_no_search_form PASSED [ 62%]
tests/test_16_candidates.py::test_17_legacy_keywords_are_a_group_of_their_own PASSED [ 63%]
tests/test_16_candidates.py::test_a_form_outside_the_approved_text_is_refused PASSED [ 63%]
tests/test_16_candidates.py::test_the_run_has_no_problem_and_covers_six_sources PASSED [ 63%]
tests/test_16_candidates.py::test_11_to_14_text_offsets_links_and_fingerprints PASSED [ 64%]
tests/test_16_candidates.py::test_a_second_method_finds_the_same_places PASSED [ 64%]
tests/test_16_candidates.py::test_old_keywords_agree_with_stage_5c PASSED [ 64%]
tests/test_16_candidates.py::test_18_every_match_is_a_raw_match_and_nothing_is_decided PASSED [ 65%]
tests/test_16_candidates.py::test_19_the_same_text_counts_once PASSED    [ 65%]
tests/test_16_candidates.py::test_counts_add_up_and_units_stay_apart PASSED [ 65%]
tests/test_16_candidates.py::test_20_a_second_run_gives_the_same_files PASSED [ 66%]
tests/test_16_candidates.py::test_a_missing_source_or_a_changed_dictionary_stops_the_run PASSED [ 66%]
tests/test_17_dictionary_v11.py::test_the_stored_file_is_what_the_decisions_give PASSED [ 67%]
tests/test_17_dictionary_v11.py::test_version_1_is_still_the_default_and_unchanged PASSED [ 67%]
tests/test_17_dictionary_v11.py::test_all_ids_and_the_history_stay PASSED [ 67%]
tests/test_17_dictionary_v11.py::test_counts_of_the_dictionary PASSED    [ 68%]
tests/test_17_dictionary_v11.py::test_every_active_rule_finds_its_own_form PASSED [ 68%]
tests/test_17_dictionary_v11.py::test_rq01_laughing_verb_after_a_modifier PASSED [ 68%]
tests/test_17_dictionary_v11.py::test_rq03_glasses_is_out_only_at_listed_places PASSED [ 69%]
tests/test_17_dictionary_v11.py::test_rq05_closed_list_for_hate PASSED   [ 69%]
tests/test_17_dictionary_v11.py::test_rq06_cases PASSED                  [ 69%]
tests/test_17_dictionary_v11.py::test_rq06_miss_and_girl_are_apart PASSED [ 70%]
tests/test_17_dictionary_v11.py::test_rq06_the_pending_word_is_not_searched PASSED [ 70%]
tests/test_17_dictionary_v11.py::test_two_forms_of_one_entry_count_once PASSED [ 70%]
tests/test_17_dictionary_v11.py::test_a_wrong_change_is_refused[change0-does not stand in the author's decisions] PASSED [ 71%]
tests/test_17_dictionary_v11.py::test_a_wrong_change_is_refused[change1-the workbook says reject] PASSED [ 71%]
tests/test_17_dictionary_v11.py::test_a_wrong_change_is_refused[change2-may not be searched alone] PASSED [ 71%]
tests/test_17_dictionary_v11.py::test_the_stored_run_can_be_checked_place_by_place PASSED [ 72%]
tests/test_17_dictionary_v11.py::test_every_match_is_raw_and_nothing_is_decided PASSED [ 72%]
tests/test_17_dictionary_v11.py::test_rq01_rq02_and_rq04_are_recorded_for_every_place PASSED [ 72%]
tests/test_17_dictionary_v11.py::test_rq07_damaged_text_is_reported_and_the_match_stays PASSED [ 73%]
tests/test_17_dictionary_v11.py::test_run_c006_is_byte_identical PASSED  [ 73%]
tests/test_17_dictionary_v11.py::test_a_new_run_gives_the_stored_result PASSED [ 73%]
tests/test_18_dictionary_v12.py::test_the_stored_dictionary_is_valid PASSED [ 74%]
tests/test_18_dictionary_v12.py::test_only_two_entries_differ_from_v11 PASSED [ 74%]
tests/test_18_dictionary_v12.py::test_every_active_rule_finds_its_own_form PASSED [ 74%]
tests/test_18_dictionary_v12.py::test_jiji_is_approved_without_a_category PASSED [ 75%]
tests/test_18_dictionary_v12.py::test_jiji_stands_at_its_original_places_with_its_original_ids PASSED [ 75%]
tests/test_18_dictionary_v12.py::test_all_16_places_in_henbude_stay_and_do_not_count PASSED [ 75%]
tests/test_18_dictionary_v12.py::test_the_three_kinds_of_hate_add_up PASSED [ 76%]
tests/test_18_dictionary_v12.py::test_no_raw_match_was_lost_and_nothing_is_decided PASSED [ 76%]
tests/test_18_dictionary_v12.py::test_earlier_runs_are_unchanged[RUN-C006-332f1a5778ca04798b3b17727b5ad7777600a804775db64ddeaa941393da8852] PASSED [ 76%]
tests/test_18_dictionary_v12.py::test_earlier_runs_are_unchanged[RUN-C007-27961bb76e2c5104878b3f3e91459911b9c30d17ab51844e90d485511435d136] PASSED [ 77%]
tests/test_18_dictionary_v12.py::test_a_wrong_record_is_refused[dictionary_v1_2_changes.csv-change0-category must stay undecided] PASSED [ 77%]
tests/test_18_dictionary_v12.py::test_a_wrong_record_is_refused[evidence_places_v1_2.csv-change1-printed edition] PASSED [ 78%]
tests/test_18_dictionary_v12.py::test_a_wrong_record_is_refused[dictionary_decision_log.csv-change2-decision log] PASSED [ 78%]
tests/test_18_dictionary_v12.py::test_a_new_run_gives_the_stored_result PASSED [ 78%]
tests/test_19_derived_statistics.py::test_a_new_calculation_gives_the_stored_tables PASSED [ 79%]
tests/test_19_derived_statistics.py::test_the_two_files_of_one_text_are_linked PASSED [ 79%]
tests/test_19_derived_statistics.py::test_a_pair_that_disagrees_is_not_forced[surface_form-\u5bc2\u9759] PASSED [ 79%]
tests/test_19_derived_statistics.py::test_a_pair_that_disagrees_is_not_forced[term_id-ST-001] PASSED [ 80%]
tests/test_19_derived_statistics.py::test_a_pair_that_disagrees_is_not_forced[overlap_status-contained] PASSED [ 80%]
tests/test_19_derived_statistics.py::test_a_missing_partner_and_another_version_stay_apart PASSED [ 80%]
tests/test_19_derived_statistics.py::test_other_files_are_never_linked PASSED [ 81%]
tests/test_19_derived_statistics.py::test_contradicting_records_are_reported PASSED [ 81%]
tests/test_19_derived_statistics.py::test_run_folders_are_protected PASSED [ 81%]
tests/test_20_units_and_text.py::test_texts_are_rebuilt_byte_for_byte PASSED [ 82%]
tests/test_20_units_and_text.py::test_a_place_is_found_by_position_and_by_id PASSED [ 82%]
tests/test_20_units_and_text.py::test_units_are_the_positions_of_run_c008 PASSED [ 82%]
tests/test_20_units_and_text.py::test_a_store_is_never_created_twice PASSED [ 83%]
tests/test_20_units_and_text.py::test_a_new_store_holds_no_decision PASSED [ 83%]
tests/test_20_units_and_text.py::test_history_of_a_decision PASSED       [ 83%]
tests/test_20_units_and_text.py::test_a_rejected_candidate PASSED        [ 84%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes0-needs lexical_validation] PASSED [ 84%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes1-needs literal_figurative] PASSED [ 84%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes2-needs literal_figurative] PASSED [ 85%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes3-not an allowed value] PASSED [ 85%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes4-needs a note] PASSED [ 85%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes5-needs a note] PASSED [ 86%]
tests/test_20_units_and_text.py::test_steps_need_the_step_before[changes6-no decision to withdraw|needs a note] PASSED [ 86%]
tests/test_20_units_and_text.py::test_a_later_step_is_never_more_certain_than_the_first PASSED [ 86%]
tests/test_20_units_and_text.py::test_a_category_is_independent_of_the_mechanism PASSED [ 87%]
tests/test_20_units_and_text.py::test_only_a_registered_reviewer_decides PASSED [ 87%]
tests/test_20_units_and_text.py::test_a_changed_history_is_found PASSED  [ 87%]
tests/test_20_units_and_text.py::test_a_row_added_by_hand_is_found PASSED [ 88%]
tests/test_20_units_and_text.py::test_protected_files PASSED             [ 88%]
tests/test_20_units_and_text.py::test_shared_blocks_of_one_language PASSED [ 89%]
tests/test_20_units_and_text.py::test_sentences_of_two_languages PASSED  [ 89%]
tests/test_21_workbooks_and_reports.py::test_an_export_records_nothing_and_shows_no_decision PASSED [ 89%]
tests/test_21_workbooks_and_reports.py::test_english_places_show_the_chinese_side PASSED [ 90%]
tests/test_21_workbooks_and_reports.py::test_dry_run_import_and_second_import PASSED [ 90%]
tests/test_21_workbooks_and_reports.py::test_a_revision_is_a_new_event_and_old_workbooks_are_refused PASSED [ 90%]
tests/test_21_workbooks_and_reports.py::test_wrong_rows_are_reported_and_good_rows_are_kept PASSED [ 91%]
tests/test_21_workbooks_and_reports.py::test_no_import_without_name_and_approval[answers0-not approved] PASSED [ 91%]
tests/test_21_workbooks_and_reports.py::test_no_import_without_name_and_approval[answers1-not approved] PASSED [ 91%]
tests/test_21_workbooks_and_reports.py::test_no_import_without_name_and_approval[answers2-not listed] PASSED [ 92%]
tests/test_21_workbooks_and_reports.py::test_no_import_without_name_and_approval[answers3-not listed] PASSED [ 92%]
tests/test_21_workbooks_and_reports.py::test_a_new_place_is_added_and_can_be_annotated PASSED [ 92%]
tests/test_21_workbooks_and_reports.py::test_the_waiting_workbook_is_mapped_and_not_imported PASSED [ 93%]
tests/test_21_workbooks_and_reports.py::test_a_returned_imp002_can_be_imported PASSED [ 93%]
tests/test_21_workbooks_and_reports.py::test_a_changed_or_unapproved_imp002_is_refused[None-None-not approved] PASSED [ 93%]
tests/test_21_workbooks_and_reports.py::test_a_changed_or_unapproved_imp002_is_refused[yes-<lambda>-differs0] PASSED [ 94%]
tests/test_21_workbooks_and_reports.py::test_a_changed_or_unapproved_imp002_is_refused[yes-<lambda>-differs1] PASSED [ 94%]
tests/test_21_workbooks_and_reports.py::test_a_changed_or_unapproved_imp002_is_refused[yes-<lambda>-differs2] PASSED [ 94%]
tests/test_21_workbooks_and_reports.py::test_unknown_columns_are_reported_and_kept PASSED [ 95%]
tests/test_21_workbooks_and_reports.py::test_span_and_alignment_reviews PASSED [ 95%]
tests/test_21_workbooks_and_reports.py::test_runs_have_no_problem_and_change_nothing PASSED [ 95%]
tests/test_21_workbooks_and_reports.py::test_every_position_has_one_result_in_the_other_chinese_text PASSED [ 96%]
tests/test_21_workbooks_and_reports.py::test_no_correspondence_is_claimed_without_evidence PASSED [ 96%]
tests/test_21_workbooks_and_reports.py::test_statistics_count_decisions_and_nothing_else PASSED [ 96%]
tests/test_21_workbooks_and_reports.py::test_every_statistic_names_its_unit_and_population PASSED [ 97%]
tests/test_21_workbooks_and_reports.py::test_lexical_table_repeats_the_accepted_run PASSED [ 97%]
tests/test_21_workbooks_and_reports.py::test_reports_are_repeatable PASSED [ 97%]
tests/test_21_workbooks_and_reports.py::test_all_checks_pass_and_failures_are_seen PASSED [ 98%]
tests/test_21_workbooks_and_reports.py::test_checks_say_what_they_could_not_test PASSED [ 98%]
tests/test_21_workbooks_and_reports.py::test_the_command_line_import_keeps_a_copy PASSED [ 98%]
tests/test_21_workbooks_and_reports.py::test_one_entry_point PASSED      [ 99%]
tests/test_22_publication.py::test_no_package_holds_originals_or_complete_texts PASSED [ 99%]
tests/test_22_publication.py::test_the_public_package_holds_no_passage_of_the_texts PASSED [100%]

======================= 291 passed in 615.49s (0:10:15) ========================
```
