from openpyxl import load_workbook
from jinsuoji import review_sheets
from jinsuoji.tables import read


def sheet(run, name, tab):
    s = load_workbook(run["folder"] / "review" / name)[tab]
    head = [c.value for c in s[3]]
    return head, [dict(zip(head, (c.value for c in r))) for r in s.iter_rows(min_row=4) if r[0].value]


def test_span_workbook_has_the_ten_spans_and_no_answers(run):
    head, rows = sheet(run, "figurative_span_review_workbook.xlsx", "Spans")
    assert [r["span_id"] for r in rows] == [f"FS-{n:03d}" for n in range(1, 11)] and head[-1] == "check"
    assert all(r[a] is None for r in rows for a in review_sheets.SPAN_ANSWERS)
    assert {(r["annotation_status"], r["verification_status"]) for r in rows} == {("undecided", "unverified")}


def test_span_positions_and_context_in_the_workbook(run):
    _, rows = sheet(run, "figurative_span_review_workbook.xlsx", "Spans")
    for r in rows:
        assert r["passage_text"][r["start_in_passage"]:r["end_in_passage"]] == r["span_text"] and f"【{r['span_text']}】" in r["context_in_source"]
    assert all("does not analyse" in r["origin_of_candidate"] for r in rows[7:]) and not any("does not analyse" in r["origin_of_candidate"] for r in rows[:7])


def test_alignment_workbook_shows_both_complete_texts(run):
    _, rows = sheet(run, "alignment_review_workbook.xlsx", "Alignments")
    text = {p["passage_id"]: p["text"] for p in read(run["project"].track_b / "passages.csv")}
    assert len(rows) == 12 and all(r["text_a"] == text[r["passage_a"]] and r["text_b"] == text[r["passage_b"]] for r in rows)
    assert all(r[a] is None for r in rows for a in review_sheets.ALIGN_ANSWERS) and all(r["unresolved"].startswith("yes") for r in rows)


def test_result_and_source_condition_are_separate_lists():
    assert not set(review_sheets.RESULTS) - {"undecided"} & set(review_sheets.CONDITIONS)


def test_building_the_workbooks_records_nothing(run):
    p = run["project"]
    assert read(p.track_b / "span_reviews.csv") == [] and read(p.track_b / "alignment_reviews.csv") == []
    assert len(read(p.track_b / "span_decisions.csv")) == 10
