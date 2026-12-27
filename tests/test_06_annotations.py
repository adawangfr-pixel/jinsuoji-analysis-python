import shutil
import pytest
from conftest import ROOT
from jinsuoji.annotations import History
from jinsuoji.tables import read, header, HISTORY
from jinsuoji.workbooks import Import
import csv

F = "Flagged Metaphors"


def raw(p): return {t: (p.track_b / f"{t}.csv").read_bytes() for t, _, _ in HISTORY.values()}
def counts(i): return {k: len(v) for k, v in i.new.items()}


def test_dimensions_are_separate_tables(project):
    cols = {d: set(header(project.track_b / f"{t}.csv")) for d, (t, _, _) in HISTORY.items()}
    assert "category_code" not in cols["metaphor"] | cols["interpretation"] | cols["span"]
    assert "use" not in cols["category"] | cols["interpretation"] | cols["progress"]
    assert "reading_id" not in cols["metaphor"] | cols["category"]


def test_literal_word_can_carry_a_category_and_a_word_can_have_several(project):
    h = History(project)
    status = {r["expression_id"]: r["status"] for r in h.metaphor_status()}
    assert any(t["action"] == "confirm" and status[t["target_id"]] == "literal" for t in h.current("category"))
    assert sum(t["target_id"] == "E-001" for t in h.current("category")) == 3


def test_events_show_previous_decision_reviewer_and_batch(project):
    e = next(e for e in History(project).events() if e["target_id"] == "E-005" and e["import_batch"] == "IMP-001" and e["dimension"] == "metaphor")
    assert (e["previous_decision"], e["new_decision"], e["reviewer"], e["date"]) == ("undecided", "false_match", "Ada Wang", "2026-12-26")
    assert e["verification_as_entered"] == "verified_by_author" and e["verification_counted"] == "unverified"


def test_provisional_decisions_are_not_verified_results(project):
    rows = History(project).verified_counts()
    assert sum(r["expressions"] for r in rows) == 35
    assert sum(r["verified_metaphorical"] + r["verified_literal"] + r["verified_false_match"] for r in rows) == 0


def test_waiting_workbook_is_not_imported(project):
    before = raw(project)
    i = Import(project, project.root / "review" / "pending" / "jinsuoji_revision_workbook_IMP-002.xlsx").run()
    assert i.status == "refused: not approved for import" and raw(project) == before


def test_first_review_import_can_be_repeated_exactly(project):
    """Take IMP-001 out of a copy, import the submitted workbook again, and compare with the real history."""
    real = raw(project)
    events = {e["event_id"] for e in read(project.runs / "import_events.csv")}
    for t, key, _ in HISTORY.values():
        f = project.track_b / f"{t}.csv"
        rows, cols = [r for r in read(f) if r[key] not in events], header(f)
        with open(f, "w", encoding="utf-8-sig", newline="") as o:
            w = csv.DictWriter(o, cols)
            w.writeheader()
            w.writerows(rows)
    for n in ("imports", "import_events"):
        f = project.runs / f"{n}.csv"
        cols = header(f)
        with open(f, "w", encoding="utf-8-sig", newline="") as o:
            csv.writer(o).writerow(cols)
    i = Import(project, ROOT / "review" / "submissions" / "IMP-001_jinsuoji_review_workbook_fill.xlsx").run()
    assert i.status == "imported as IMP-001" and not i.problems
    assert raw(project) == real


def test_same_workbook_twice_adds_nothing(project):
    before = raw(project)
    i = Import(project, ROOT / "review" / "submissions" / "IMP-001_jinsuoji_review_workbook_fill.xlsx").run()
    assert i.status == "already imported as IMP-001" and raw(project) == before


def test_revision_appends_and_keeps_history(project, revision):
    before = raw(project)
    f = revision()
    i = Import(project, f).run()
    assert i.status == "imported as IMP-002" and counts(i) == dict(metaphor=3, category=3, interpretation=3, progress=0)
    after = raw(project)
    assert all(after[t].startswith(before[t]) for t in before)
    status = {r["expression_id"]: r["result"] for r in History(project).metaphor_status()}
    assert [k for k, v in status.items() if v == "undecided"] == ["E-005", "E-016", "E-028"]
    assert Import(project, f).run().status == "already imported as IMP-002" and raw(project) == after


def test_resaved_copy_adds_nothing_new(project, revision):
    Import(project, revision()).run()
    before = raw(project)
    again = revision([("Start Here", "", {}, {})], name="resaved.xlsx")
    from openpyxl import load_workbook
    w = load_workbook(again)
    w["Start Here"]["B7"] = "saved again"
    w.save(again)
    assert Import(project, again).run().status == "no new decisions" and raw(project) == before


def test_verified_only_after_an_explicit_decision(project, revision):
    f = revision([("Other Metaphors", "E-010", {"Your action": "confirm_current", "Check": "OK"}, {})])
    Import(project, f).run()
    status = {r["expression_id"]: r for r in History(project).metaphor_status()}
    assert status["E-010"]["result"] == "verified" and sum(r["result"] == "verified" for r in status.values()) == 1


def test_incomplete_and_invalid_rows_are_reported(project, revision):
    f = revision([(F, "E-011", {"Revised status": "metaphorical", "Check": "Fill status, verification and reason"}, {}),
                  (F, "E-005", {"Revised status": "false_match", "Check": "OK"}, {})])
    i = Import(project, f).run()
    assert {(p["target_id"], p["problem"]) for p in i.problems} == {("E-011", "Fill status, verification and reason"), ("E-005", "false_match is not allowed for a manual entry")}
    assert {r["expression_id"] for r in i.new["metaphor"]} == {"E-016", "E-028"}


def test_evidence_is_stored_with_the_event(project, revision):
    Import(project, revision()).run()
    e = next(e for e in History(project).events() if e["import_batch"] == "IMP-002" and e["target_id"] == "E-005" and e["dimension"] == "metaphor")
    assert "EV-" in e["evidence_reference"] and e["previous_decision"] == "false_match"


def test_history_refuses_duplicate_and_orphan_events(project):
    h = History(project)
    last = h.rows["metaphor"][-1]
    with pytest.raises(ValueError):
        h.append("metaphor", [last])
    with pytest.raises(ValueError):
        h.append("metaphor", [last | dict(decision_id="MD-9000", supersedes="MD-8000")])
