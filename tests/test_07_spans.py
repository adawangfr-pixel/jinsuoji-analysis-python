import pytest
from jinsuoji import spans
from jinsuoji.annotations import History


def test_spans_fit_their_passages_and_expressions(run):
    h = History(run["project"])
    assert len(h.spans) == 10 and not spans.validate(h.spans.values(), run["tables"]["passage_inventory"], h.expressions.values())


def test_wrong_span_is_caught(run):
    h = History(run["project"])
    s = dict(h.spans["FS-001"], start_in_passage="0", related_expression_ids="E-034")
    assert len(spans.validate([s], run["tables"]["passage_inventory"], h.expressions.values())) == 2


def test_word_can_be_literal_inside_a_figurative_span(project):
    h = History(project)
    before = h.metaphor_status()
    spans.decide(h, "FS-007", "figurative", "verified_by_author", "TEST", "2026-12-27", "TEST", "EV-06")
    assert h.metaphor_status() == before
    literal = [r | dict(status="literal") if r["expression_id"] in ("E-033", "E-035") else r for r in before]
    row = next(r for r in spans.report(h, literal) if r["span_id"] == "FS-007")
    assert row["annotation_status"] == "figurative" and "玻璃窗: literal" in row["words_inside"]


def test_span_history_is_append_only(project):
    f = project.track_b / "span_decisions.csv"
    before, h = f.read_bytes(), History(project)
    spans.decide(h, "FS-001", "figurative", "unverified", "TEST", "2026-12-27", "first")
    spans.decide(h, "FS-001", "undecided", "unverified", "TEST", "2026-12-28", "second")
    assert f.read_bytes().startswith(before)
    assert [r["status"] for r in h.rows["span"] if r["span_id"] == "FS-001"] == ["undecided", "figurative", "undecided"]


def test_span_decision_needs_a_reason(project):
    with pytest.raises(ValueError):
        spans.decide(History(project), "FS-001", "figurative", "unverified", "TEST", "2026-12-27", "")


def test_all_spans_await_a_human_decision(run):
    assert {r["annotation_status"] for r in run["tables"]["figurative_spans"]} == {"undecided"}


def test_expression_ids_are_unchanged(run):
    assert list(History(run["project"]).expressions) == [f"E-{i:03d}" for i in range(1, 36)]
