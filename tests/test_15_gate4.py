"""After Gate 4: Track A import, dictionary for the author's decision, madness note and approved name variants."""
import re
import shutil
from collections import Counter
import pytest
from conftest import ROOT
from openpyxl import load_workbook
from jinsuoji import gate4, schema, sources, tracka
from jinsuoji.config import ScopeError
from jinsuoji.tables import ProtectedTableError, read

OLD = ROOT / "outputs" / "RUN-C004"
NEW = "example_records.csv"


@pytest.fixture
def before_import(project):
    """The project as it was before the import: no example_records, one row in the log, seven files in the manifest."""
    (project.track_a / NEW).unlink()
    log = project.track_a / "additions_log.csv"
    log.write_bytes(b"".join(log.read_bytes().splitlines(keepends=True)[:2]))
    m = project.integrity / "track_a_manifest.csv"
    m.write_text("file,sha256\n" + "".join(f"{p.name},{sources.fingerprint(p)}\n" for p in sorted(project.track_a.glob("*.csv"))), encoding="utf-8")
    return project


def test_the_import_adds_32_records_and_changes_nothing_else(before_import):
    p = before_import
    assert {r["file"]: r["sha256"] for r in read(p.integrity / "track_a_manifest.csv")} == {r["file"]: r["current_sha256"] for r in read(OLD / "integrity_track_a.csv")}
    kept = {f.name: f.read_bytes() for f in p.track_a.glob("*.csv")}
    assert tracka.add_examples(p, gate4.records(p, OLD), gate4.APPROVAL) == "added"
    for name, body in kept.items():
        now = (p.track_a / name).read_bytes()
        assert now == body if name != "additions_log.csv" else now.startswith(body) and now.count(b"\n") == body.count(b"\n") + 1
    assert [r["example_record_id"] for r in read(p.track_a / NEW)] == [f"EX-{n:02d}" for n in range(1, 33)]
    assert all(r["result"] == "unchanged" for r in sources.verify_track_a(p)) and schema.check(p) == []
    files, new = gate4.import_report(p, OLD)
    assert Counter(r["result"] for r in files) == {"unchanged": 6, "one row added; earlier rows byte for byte unchanged": 1, "new table": 1}
    assert all(r["same_as_approved_proposal"] == "yes" for r in new)
    # the same table as the one delivered
    assert (p.track_a / NEW).read_bytes() == (ROOT / "data" / "track_a" / NEW).read_bytes()


def test_an_import_needs_approval_and_happens_once(before_import):
    p, rows = before_import, gate4.records(before_import, OLD)
    with pytest.raises(ProtectedTableError):
        tracka.add_examples(p, rows, gate4.APPROVAL | dict(addition_id="TA-003"))
    assert not (p.track_a / NEW).exists()
    tracka.add_examples(p, rows, gate4.APPROVAL)
    state = {f.name: f.read_bytes() for f in p.track_a.glob("*.csv")}
    assert tracka.add_examples(p, rows, gate4.APPROVAL) == "already added"
    with pytest.raises(ProtectedTableError):
        tracka.add_examples(p, [rows[0] | dict(quoted_en="other")] + rows[1:], gate4.APPROVAL)
    assert state == {f.name: f.read_bytes() for f in p.track_a.glob("*.csv")}


def test_a_changed_track_a_stops_the_import(before_import):
    p = before_import
    with open(p.track_a / "claims.csv", "a") as f:
        f.write("x\n")
    with pytest.raises(ProtectedTableError):
        tracka.add_examples(p, gate4.records(p, OLD), gate4.APPROVAL)
    assert not (p.track_a / NEW).exists()


def test_records_keep_the_wording_and_the_open_case(project):
    old = {r["example_record_id"]: r for r in read(OLD / "example_records_proposed.csv")}
    rows = {r["example_record_id"]: r for r in read(project.track_a / NEW)}
    for i, r in rows.items():
        assert all(r[k] == old[i][k] for k in gate4.SAME) and r["evidence_location"].startswith(old[i]["evidence_location"]) and r["supersedes"] == ""
        assert ("unavailable" in r["evidence_location"]) == ("2005a" in r["evidence_location"])
    assert Counter(r["reconstruction_status"] for r in rows.values()) == {"dissertation_explicit": 31, "unresolved": 1}
    r = rows["EX-27"]
    assert r["reconstruction_status"] == "unresolved" and "Yun-tse managed to ask Tai-chen" in r["quoted_en"] and "comes to the stage" in r["explicit_interpretation"] and "No other passage is suggested" in r["evidence_location"]
    assert "lithograph simile is quoted and not analysed" in rows["EX-03"]["evidence_location"]


def test_dictionary_keeps_all_entries_and_activates_none(project):
    rows, old = gate4.dictionary(project, OLD), read(OLD / "proposed_search_terms.csv")
    assert [(r["term_id"], r["term"], r["supporting_quotation"]) for r in rows] == [(r["term_id"], r["term"], r["supporting_quotation"]) for r in old]
    assert Counter(r["evidence_class"] for r in rows) == {"direct_lexical_evidence": 64, "indirect_conceptual_evidence": 30, "quoted_not_analysed": 58, "new_computational_candidate": 14}
    assert sum(r["evidence_caution"] != "none" for r in rows) == 8 and {r["active_in_search"] for r in rows} == {"no"}
    assert not any(w in (r["term"] + r["proposed_variants"]).lower() for r in rows for w in ("懒怠", "languid", "madness", "madwoman", "insane"))
    assert read(project.config / "candidate_terms.csv") == [] and len(project.table("categories")) == 12
    with pytest.raises(ScopeError):
        project.require_stage("5E")


def test_the_draft_search_configuration_is_read_by_nothing():
    assert not any("search_configuration_template" in f.read_text(encoding="utf-8") for f in (ROOT / "src").rglob("*.py"))


@pytest.fixture(scope="session")
def done(full):
    p = full["project"]
    out = p.root / "outputs"
    shutil.copytree(full["b_folder"], out / "RUN-C002", dirs_exist_ok=True)
    for r in ("RUN-C003", "RUN-C004"):
        shutil.copytree(ROOT / "outputs" / r, out / r, dirs_exist_ok=True, ignore=shutil.ignore_patterns("full_text"))
    folder, named, problems = gate4.run(p, "TEST-GATE4", date="2026-12-27")
    return dict(project=p, folder=folder, tables=named, problems=problems, texts=full["texts"])


def test_the_run_finishes_without_problems(done):
    assert done["problems"] == []


def test_every_name_place_is_listed_with_its_original_form(done):
    rows = done["tables"]["name_variant_normalisation"]
    assert Counter(r["original_form"] for r in rows) == {"银梯": 107, "银涕": 8, "银蝉": 2, "银婥": 2, "银姚": 1, "银姊": 1, "Ch'i-chlao": 8, "Chl-ch'iao": 2}
    text = {r["passage_id"]: r for t in done["texts"].values() for r in t.rows}
    for r in rows:
        p = text[r["passage_id"]]
        a = r["character_position"] - int(p["start_offset"])
        assert p["normalised_text"][a:a + len(r["original_form"])] == r["original_form"]
        assert r["status"] == ("approved_search_variant" if r["source_id"] == "GC-PDF" else "confirmed_search_variant")
    assert Counter(r["evidence_basis"] for r in rows if r["rule_id"] == "SV-01") == {"Comparison with the Word text": 76, "Page image read by the assistant": 31}
    checked = [r for r in rows if r["review_id"] != "none"]
    assert len(checked) == 14 and sum(r["word_text"].startswith("no corresponding") for r in checked) == 8


def test_new_normalised_counts_agree_with_a_plain_count(done):
    got = {(r["source_id"], r["unit"], r["form"]): r for r in done["tables"]["name_variant_effect"]}
    yn = "".join(r["normalised_text"] for r in done["texts"]["YN-PDF"].rows)
    gc = "\n".join(r["normalised_text"] for r in done["texts"]["GC-PDF"].rows)
    assert got[("YN-PDF", "Chinese characters", "娣")]["normalised_now"] == 121 == len(re.findall("银[梯涕蝉婥姚姊]", yn)) + yn.count("娣")
    assert yn.count("银娣") == 0
    r = got[("GC-PDF", "English words", "ch'i-ch'iao")]
    assert (r["raw_count"], r["normalised_now"]) == (126, 136) and len(re.findall(r"Ch'i-chlao|Chl-ch'iao", gc)) == 10


def test_madness_wording_stands_in_the_dissertation(done):
    from jinsuoji.dissertation import Dissertation
    d = Dissertation(done["project"])
    rows = done["tables"]["madness_evidence"]
    assert all(r["wording"] in d.text for r in rows) and {r["printed_page"] for r in rows if r["evidence_group"] == "main evidence"} == {"31", "36"}
    note = (done["folder"] / "madness_evidence_note.md").read_text(encoding="utf-8")
    assert "not a formally approved thirteenth semantic category" in note


def test_single_images_of_example_3_are_kept_apart(done):
    rows = [r for r in done["tables"]["single_word_evidence"] if r["example_number"] == 3 and r["basis"] == "read one by one"]
    assert [(r["analysis_level"], r["evidence_level"]) for r in rows] == [("expression", "direct_lexical_evidence")] * 2 + [("passage", "passage_level_only")] + [("not analysed", "quoted_not_analysed")] * 2
    assert {r["example_number"] for r in done["tables"]["single_word_evidence"]} == set(range(1, 33))


def test_the_workbook_is_blank_and_complete(done):
    s = load_workbook(done["folder"] / "search_dictionary_for_decision.xlsx")["Terms"]
    col = {c.value: c.column for c in s[3]}
    assert s.max_row == 169 and {"term_id", "term", "language", "category", "dissertation_page", "supporting_quotation", "evidence_class", "reason", "source_version", "proposed_variants", "unresolved_issues", "author_decision", "author_revision", "author_note"} <= set(col)
    assert all(s.cell(r, col[k]).value is None for r in range(4, 170) for k in ("author_decision", "author_revision", "author_note"))
    fills = {s.cell(r, col["evidence_class"]).value: s.cell(r, 1).fill.fgColor.rgb for r in range(4, 170)}
    assert len(set(fills.values())) == 4


def test_the_source_warning_stays_visible(done):
    assert "f10m" in (done["folder"] / "name_variant_normalisation_report.md").read_text(encoding="utf-8")
    first = load_workbook(done["folder"] / "name_variant_normalisation.xlsx").worksheets[0]
    assert any("f10m" in str(c.value) for row in first.iter_rows() for c in row)
