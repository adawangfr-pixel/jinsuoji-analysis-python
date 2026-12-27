"""Research phase: workbooks, imports, version comparison, reports and the complete workflow. Every answer is invented."""
import datetime
import shutil
import subprocess
import sys
import pytest
from openpyxl import load_workbook
from conftest import ROOT, need_originals
from test_20_units_and_text import U, lab, research_copy, save, change  # noqa: F401
from jinsuoji import __main__ as cli, annotate as A, annotation_books as B, imp002, protection, research_report as R, validate, versions
from jinsuoji.config import Project
from jinsuoji.tables import read

V2 = "AU-AT-JSJ-1:23877-23879"


def fill(path, annotation=(), across=(), places=(), reviewer="Ada Wang", approve="yes"):
    """Write invented answers into an exported workbook, as a person would in Excel."""
    w = load_workbook(path)
    g = w["Start here"]
    g["B4"], g["B5"], g["B6"] = reviewer, datetime.date(2027, 1, 5), approve
    for sheet, rows in (("Annotation", annotation), ("Cross-version", across)):
        s = w[sheet]
        at = {c.value: c.column for c in s[3]}
        for unit, values, *where in rows:
            for r in range(4, s.max_row + 1):
                if s.cell(r, 1).value == unit and all(s.cell(r, at[k]).value == v for k, v in (where[0] if where else {}).items()):
                    for k, v in values.items():
                        s.cell(r, at[k]).value = v
                    break
            else:
                raise AssertionError(f"no row for {unit}")
    for n, x in enumerate(places, 4):
        for k, v in x.items():
            w["New places"].cell(n, B.N_ANSWERS.index(k) + 1).value = v
    w.save(path)
    return path


@pytest.fixture
def book(lab, tmp_path):  # noqa: F811
    need_originals()
    path = tmp_path / "local" / "workbooks" / "a.xlsx"
    B.export(lab, path, terms=["ST-090"])
    return path


FULL = dict(lexical_validation="valid", contextual_sense="invented sense", literal_figurative="figurative", figurative_mechanism="metaphor", semantic_categories="DESOLATE; not SPACE", theoretical_framework="Invented framework", theoretical_interpretation="Invented reading", decision_state="provisional", evidence="invented evidence")


# ---- annotation workbook ----
def test_an_export_records_nothing_and_shows_no_decision(lab, book):  # noqa: F811
    w = load_workbook(book)
    s = w["Annotation"]
    head = [c.value for c in s[3]]
    assert s.max_row == 11 and all(s.cell(r, head.index(a) + 1).value is None for r in range(4, 12) for a in B.ANSWERS)
    assert "【寂寂】" in s.cell(4, head.index("sentence") + 1).value
    assert A.Store(lab).events == []
    assert {r[3].value for r in w["Cross-version"].iter_rows(min_row=4)} == {"AT-JSJ-1", "AT-JSJ-2", "AT-GC-1"}
    with pytest.raises(FileExistsError):
        B.export(lab, book, terms=["ST-090"])
    with pytest.raises(ValueError):
        B.export(lab, lab.root / "outputs" / "x.xlsx", terms=["ST-090"])


def test_english_places_show_the_chinese_side(lab, tmp_path):  # noqa: F811
    need_originals()
    unit = next(u for u in A.Store(lab).units.values() if u["source_ids"] == "GC-PDF" and u["expression"] == "moon")
    B.export(lab, tmp_path / "e.xlsx", units=[unit])
    rows = list(load_workbook(tmp_path / "e.xlsx")["Cross-version"].iter_rows(min_row=4, values_only=True))
    assert [r[3] for r in rows] == ["AT-JSJ-1", "AT-JSJ-2"] and all(r[4] in ("proposed Chinese sentences", "no correspondence claimed") for r in rows)


def test_dry_run_import_and_second_import(lab, book):  # noqa: F811
    fill(book, [(U, FULL)], [(U, dict(cross_version_result="corresponds", decision_state="provisional", corresponding_text="invented"), dict(other_version="AT-GC-1"))])
    r = B.import_book(lab, book, dry_run=True)
    assert r.status.startswith("dry run") and len(r.changes) == 8 and r.problems == [] and A.Store(lab).events == []
    assert B.import_book(lab, book).status == "imported as AB-0001"
    s = A.Store(lab)
    assert len(s.events) == 8 and s.audit() == [] and s.status(U) == "provisional"
    assert s.current(U, "semantic_category", "SPACE")["value"] == "rejected" and s.current(U, "cross_version", "AT-GC-1")["evidence"] == "Corresponding text: invented"
    assert B.import_book(lab, book).status == "already imported as AB-0001" and len(A.Store(lab).events) == 8


def test_a_revision_is_a_new_event_and_old_workbooks_are_refused(lab, book, tmp_path):  # noqa: F811
    old = tmp_path / "old.xlsx"
    shutil.copy(book, old)
    fill(book, [(U, FULL)])
    B.import_book(lab, book)
    fill(old, [(U, dict(lexical_validation="valid", decision_state="verified"))])
    assert "newer decision" in B.import_book(lab, old).problems[0]["problem"]
    new = tmp_path / "new.xlsx"
    B.export(lab, new, terms=["ST-090"], status=["provisional"])
    fill(new, [(U, dict(semantic_categories="TIME", decision_state="provisional"))])
    B.import_book(lab, new)
    s = A.Store(lab)
    held = {e["slot"] for e in s.all_current(U) if e["dimension"] == "semantic_category"}
    assert held == {"TIME"} and len([e for e in s.events if e["slot"] == "DESOLATE"]) == 2 and s.audit() == []


def test_wrong_rows_are_reported_and_good_rows_are_kept(lab, book):  # noqa: F811
    fill(book, [(U, dict(literal_figurative="figurative", decision_state="provisional")), (V2, dict(lexical_validation="valid", decision_state="provisional")), ("AU-AT-JSJ-1:14559-14561", dict(lexical_validation="valid")), ("AU-AT-JSJ-1:23891-23893", dict(note="only a note"))])
    r = B.import_book(lab, book)
    again = B.import_book(lab, fill(book, [("AU-AT-JSJ-1:14559-14561", dict(decision_state="provisional"))]))
    assert again.status == "imported as AB-0002" and again.unchanged == 1 and len(again.changes) == 1        # corrected file: the imported row is skipped
    assert r.status == "imported as AB-0001" and [c["unit_id"] for c in r.changes] == [V2]
    assert sorted(p["target_id"] for p in r.problems) == ["AU-AT-JSJ-1:14559-14561", "AU-AT-JSJ-1:23891-23893", U]


@pytest.mark.parametrize("answers,word", [(dict(approve="no"), "not approved"), (dict(approve=None), "not approved"), (dict(reviewer="Claude"), "not listed"), (dict(reviewer=None), "not listed")])
def test_no_import_without_name_and_approval(lab, book, answers, word):  # noqa: F811
    fill(book, [(U, FULL)], **answers)
    assert word in B.import_book(lab, book).status and A.Store(lab).events == []


def test_a_new_place_is_added_and_can_be_annotated(lab, book, tmp_path):  # noqa: F811
    p = "FC-JSJ-PDF-S00312"
    fill(book, places=[dict(passage_id=p, exact_text="紫楠大床", unit_kind="phrase"), dict(passage_id=p, exact_text="没有这句话", unit_kind="phrase"), dict(passage_id=p, exact_text="寂寂", unit_kind="expression")])
    r = B.import_book(lab, book)
    assert len(r.new_units) == 1 and len(r.problems) == 2 and "already a unit" in r.problems[1]["problem"]
    u = r.new_units[0]["unit_id"]
    s = A.Store(lab)
    assert s.units[u]["expression"] == "紫楠大床" and s.status(u) == "not_reviewed" and s.audit() == []
    new = tmp_path / "n.xlsx"
    B.export(lab, new, units=[s.units[u]])
    fill(new, [(u, dict(lexical_validation="valid", decision_state="provisional"))])
    assert B.import_book(lab, new).status == "imported as AB-0002"
    assert all(r["result"] == "passed" for r in validate.run(lab) if r["area"] in ("Annotation", "Offsets", "Stable IDs"))


# ---- IMP-002 ----
def test_the_waiting_workbook_is_mapped_and_not_imported(lab):  # noqa: F811
    columns, answers, issues = imp002.inspect(lab)
    assert len(columns) == 75 and issues == [] and len(answers) == 21 and all(a["origin"].startswith("already") for a in answers)
    assert {c["target"] for c in columns if c["role"] == "answer"} and [i["import_id"] for i in read(lab.runs / "imports.csv")] == ["IMP-001"]
    assert imp002.import_returned(lab, imp002.pending(lab)).status.startswith("refused")


def returned(project, tmp_path, approve="yes", edit=None):
    f = imp002.export(project, tmp_path / "returned.xlsx")
    assert f.read_bytes() == imp002.pending(project).read_bytes()
    w = load_workbook(f, data_only=True)
    w["Start Here"]["B6"], w["Start Here"]["B8"] = datetime.date(2027, 1, 5), approve
    if edit:
        edit(w)
    w.save(f)
    return f


def test_a_returned_imp002_can_be_imported(lab, tmp_path):  # noqa: F811
    before = read(lab.track_b / "metaphor_decisions.csv")
    f = returned(lab, tmp_path)
    dry = imp002.import_returned(lab, f, dry_run=True)
    assert dry.status.startswith("dry run") and read(lab.track_b / "metaphor_decisions.csv") == before
    job = imp002.import_returned(lab, f)
    assert job.status == "imported as IMP-002" and read(lab.track_b / "metaphor_decisions.csv")[:len(before)] == before
    assert not any(m["verification"] == "verified_by_author" for m in job.new["metaphor"])
    protection.stop_if_changed(lab)


@pytest.mark.parametrize("approve,edit,word", [
    (None, None, "not approved"),
    ("yes", lambda w: w["Flagged Metaphors"].__setitem__("G5", "another reason"), "differs"),
    ("yes", lambda w: w["Categories"].delete_rows(8), "differs"),
    ("yes", lambda w: w["Reading Links"].__setitem__("A4", "Something else"), "differs")])
def test_a_changed_or_unapproved_imp002_is_refused(lab, tmp_path, approve, edit, word):  # noqa: F811
    assert word in imp002.import_returned(lab, returned(lab, tmp_path, approve, edit)).status
    assert len(read(lab.runs / "imports.csv")) == 1


def test_unknown_columns_are_reported_and_kept(lab, tmp_path):  # noqa: F811
    f = returned(lab, tmp_path, edit=lambda w: w["Categories"].__setitem__("N4", "My own column"))
    issues = imp002.inspect(lab, f)[2]
    assert [i["column"] for i in issues] == ["My own column"] and issues[0]["blocks_import"] == "no"


# ---- span and alignment workbooks ----
def older(project, tmp_path, name, sheet, rows, approve="yes"):
    f = tmp_path / name
    shutil.copy(project.root / "outputs" / "RUN-S006" / "review" / name, f)
    w = load_workbook(f)
    for r in w["Start here"].iter_rows(max_col=2):
        v = {"Reviewer": "Ada Wang", "Review date (YYYY-MM-DD)": datetime.date(2027, 1, 5), "Approve import (yes or no)": approve}.get(r[0].value)
        if v:
            r[1].value = v
    s = w[sheet]
    at = {c.value: c.column for c in s[3]}
    for n, x in rows.items():
        for k, v in x.items():
            s.cell(n, at[k]).value = v
    w.save(f)
    return f


def test_span_and_alignment_reviews(lab, tmp_path, monkeypatch, capsys):  # noqa: F811
    from jinsuoji import review_imports as RI
    f = older(lab, tmp_path, "figurative_span_review_workbook.xlsx", "Spans", {4: dict(reviewer_decision="confirm", reviewer_reason="invented"), 5: dict(reviewer_decision="revise", reviewer_reason="invented", revised_span_text="像赤金的脸盆"), 6: dict(reviewer_decision="reject")})
    r = RI.import_book(lab, f)
    assert r.status == "imported as IMP-003" and len(r.changes) == 2 and len(r.problems) == 1       # IMP-002 stays reserved
    s = read(lab.track_b / "span_reviews.csv")
    assert s[1]["revised_start"] and s[0]["span_id"] == "FS-001" and read(lab.track_b / "span_decisions.csv") == read(ROOT / "data" / "track_b" / "span_decisions.csv")
    g = older(lab, tmp_path, "alignment_review_workbook.xlsx", "Alignments", {4: dict(reviewer_decision="confirm", revised_source_condition="normal", evidence="invented"), 5: dict(reviewer_decision="reject", revised_source_condition="normal", evidence="invented")})
    r = RI.import_book(lab, g)
    assert r.status == "imported as IMP-004" and r.changes[0]["alignment_result"] == "confirmed_match" and len(r.problems) == 1
    from jinsuoji import schema
    assert schema.check(lab) == []
    assert imp002.import_returned(lab, returned(lab, tmp_path)).status == "imported as IMP-002"


# ---- comparison, reports, workflow ----
@pytest.fixture(scope="module")
def done(tmp_path_factory):
    """The complete workflow in a copy, with a few invented decisions."""
    need_originals()
    p = research_copy(tmp_path_factory.mktemp("research"))
    save(A.Store(p), change(U, "lexical_validation", "valid", "verified"), change(U, "literal_figurative", "figurative", "verified"), change(U, "figurative_mechanism", "personification", "verified"), change(U, "semantic_category", "assigned", "provisional", slot="TIME"),
         change(V2, "lexical_validation", "not_valid", note="invented"), change("AU-AT-JSJ-1:14559-14561", "lexical_validation", "valid"), change("AU-AT-JSJ-1:14559-14561", "literal_figurative", A.OPEN, note="invented"))
    v = versions.run(p, "RUN-V901", date="2027-01-05")
    r = R.run(p, "RUN-R901", date="2027-01-05")
    return dict(project=p, v=v, r=r)


def test_runs_have_no_problem_and_change_nothing(done):
    assert done["v"][2] == done["r"][2] == []
    protection.stop_if_changed(done["project"])
    with pytest.raises(FileExistsError):
        versions.run(done["project"], "RUN-V901")


def test_every_position_has_one_result_in_the_other_chinese_text(done):
    fate, places = done["v"][1]["chinese_position_comparison"], versions.positions(done["project"])
    assert sorted(f["text_position_id"] for f in fate) == sorted(p["text_position_id"] for p in places if p["language"] == "zh")
    same = {(f["text_position_id"], f["other_position_id"]) for f in fate if f["result"] == "same_form"}
    assert {(b, a) for a, b in same} == same
    gone = [f for f in fate if f["source_id"] == "JSJ-V2" and f["result"] == "missing" and f["counting_status"] == "counted"]
    assert len(gone) == 285 - 271             # exactly the matches that only the longer text has


def test_no_correspondence_is_claimed_without_evidence(done):
    t = done["v"][1]
    assert {r["status"] for r in t["english_sentence_proposals"]} == {"programme proposal, not reviewed"}
    assert all(r["result"] == "alignment_insufficient" for r in t["expression_comparison_zh_en"] if r["evidence_grade"] == "insufficient")
    state = {r["comparison"]: r["state"] for r in t["version_overview"]}
    assert state["English versions"] == "not possible" and state["Jinsuo ji and Yuannü"] == "not aligned"
    check = t["english_proposal_example_check"]
    assert sum(r["result"].startswith("inside") for r in check) / len(check) > 0.9


def test_statistics_count_decisions_and_nothing_else(done):
    t = done["r"][1]
    p = next(r for r in t["review_progress"] if r["text_version"] == "AT-JSJ-1")
    assert (p["positions"], p["provisional"], p["rejected_candidate"], p["unresolved"], p["verified"]) == (271, 1, 1, 1, 0)
    assert [(r["decision"], r["verified"], r["provisional"], r["unresolved"]) for r in t["figurative_statistics"]] == [("figurative", 1, 0, 0), ("unresolved", 0, 0, 1)]
    assert [(r["decision"], r["verified"]) for r in t["mechanism_statistics"]] == [("personification", 1)]
    assert [(r["category_code"], r["provisional"]) for r in t["semantic_category_statistics"]] == [("TIME", 1)]
    assert sum(r["positions"] for r in t["review_progress"]) == 1272
    v = next(r for r in t["validated_occurrences"] if (r["text_version"], r["term_id"]) == ("AT-JSJ-1", "ST-090"))
    assert (v["candidates"], v["valid_verified"], v["valid_provisional"], v["not_valid_provisional"], v["not_reviewed"]) == (4, 1, 1, 1, 1)


def test_every_statistic_names_its_unit_and_population(done):
    for k in ("lexical_frequency", "review_progress", "validated_occurrences", "figurative_statistics", "mechanism_statistics", "semantic_category_statistics", "sample_expressions"):
        assert all(r["counting_unit"] and r["source_population"] for r in done["r"][1][k]), k
    assert {d["table_name"] for d in done["r"][1]["statistic_definitions"]} | {"statistic_definitions"} == set(done["r"][1])


def test_lexical_table_repeats_the_accepted_run(done):
    old = read(ROOT / "outputs" / "RUN-C008" / "term_frequency_by_version.csv")
    assert [(r["term_id"], r["counted_matches"]) for r in done["r"][1]["lexical_frequency"]] == [(r["term_id"], r["independent_matches"]) for r in old]


def test_reports_are_repeatable(done):
    p = done["project"]
    for first, again in ((done["v"], versions.run(p, "RUN-V902", date="2027-01-05")), (done["r"], None)):
        if again:
            for f in first[0].glob("*.csv"):
                assert f.read_bytes() == (again[0] / f.name).read_bytes(), f.name
    a, b = R.run(p, "RUN-R902", date="2027-01-05"), R.run(p, "RUN-R903", date="2027-01-05")
    assert all((a[0] / f"{k}.csv").read_bytes() == (b[0] / f"{k}.csv").read_bytes() for k in a[1] if k != "provenance")


def test_all_checks_pass_and_failures_are_seen(done):
    p = done["project"]
    rows = validate.run(p)
    assert len(rows) >= 22 and {r["result"] for r in rows} == {"passed"}
    f = p.track_b / "passages.csv"
    f.write_text(f.read_text(encoding="utf-8").replace(",B,", ",A,", 1), encoding="utf-8")
    bad = {r["check"] for r in validate.run(p) if r["result"] == "FAILED"}
    assert "Every record stands in the folder of its track" in bad


def test_checks_say_what_they_could_not_test(tmp_path):
    p = research_copy(tmp_path)
    shutil.rmtree(p.root / "local", ignore_errors=True)
    rows = validate.run(p)
    assert {r["result"] for r in rows if r["area"] == "Offsets"} == {"not run"} and not any(r["result"] == "FAILED" for r in rows if r["area"] != "Source integrity")


def test_the_command_line_import_keeps_a_copy(lab, book, capsys):  # noqa: F811
    fill(book, [(U, FULL)])
    assert cli.main(["--project", str(lab.root), "import", str(book), "--dry-run"]) == 0
    assert "dry run" in capsys.readouterr().out and not (lab.root / "local" / "submissions").exists()
    assert cli.main(["--project", str(lab.root), "import", str(book)]) == 0
    assert (lab.root / "local" / "submissions" / "AB-0001_a.xlsx").exists()
    assert cli.main(["--project", str(lab.root), "status"]) == 0 and "provisional 1" in capsys.readouterr().out


def test_one_entry_point():
    r = subprocess.run([sys.executable, str(ROOT / "run.py"), "--help"], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0 and all(w in r.stdout for w in ("setup", "annotate-export", "imp002-check", "compare-versions", "report", "validate", "all"))
