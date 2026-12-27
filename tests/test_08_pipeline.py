import hashlib
import json
from jinsuoji import pipeline, sources
from jinsuoji.tables import read


def test_earlier_runs_are_as_delivered():
    """Fingerprint of RUN-S005 taken when Stage 4 was delivered."""
    from conftest import ROOT
    folder = ROOT / "outputs" / "RUN-S005"
    h = hashlib.sha256()
    for f in sorted(folder.rglob("*"), key=lambda f: f.relative_to(folder).as_posix()):
        if f.is_file():
            h.update(f.relative_to(folder).as_posix().encode() + f.read_bytes())
    assert h.hexdigest() == "dc0f8e041bb05d1b052f7928e9a6913c5984f8e28ba8090b8f7b6aa18cb0ef5c"


def digest(folder): return {str(f.relative_to(folder)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(folder.rglob("*")) if f.is_file() and f.suffix != ".xlsx"}


def test_run_finishes_without_problems(run):
    assert run["problems"] == []


def test_all_required_reports_exist(run):
    need = {"source_inventory", "integrity_originals", "extraction_report", "passage_inventory", "marking_validation", "marking_validation_summary", "sample_keywords_zh", "sample_keywords_en", "concordance",
            "copy_differences", "version_alignment", "annotation_status", "unresolved_cases", "figurative_spans", "decision_events"}
    assert need <= {f.stem for f in run["folder"].glob("*.csv")}
    assert {"run_report.md", "run_metadata.json", "sample_outputs.xlsx", "marking_validation_report.xlsx"} <= {f.name for f in run["folder"].iterdir()}


def test_two_runs_give_identical_outputs(run):
    folder, _, _ = pipeline.run(run["project"], "TEST-AGAIN", date="2026-12-26", log=False)
    a, b = digest(run["folder"]), digest(folder)
    # the first two name the run ID; the third records that the run log has grown by one row
    same = {"run_metadata.json", "run_report.md", "integrity_history.csv"}
    assert set(a) == set(b) and [k for k in a if a[k] != b[k] and k not in same] == []


def test_run_records_tools_and_settings(run):
    m = json.loads((run["folder"] / "run_metadata.json").read_text(encoding="utf-8"))
    zh = next(t for t in m["tokenisers"] if t["language"] == "zh")
    assert zh["tokeniser"] == "jieba" and zh["tokeniser_version"] and len(zh["dictionary_sha256"]) == 64 and m["settings"]["chinese"]["hmm"] is False
    assert m["decision_events_written"] == 0 and read(run["project"].runs / "runs.csv")[-1]["run_id"] == "TEST-RUN"


def test_a_run_never_changes_track_a_or_decisions(run):
    p = run["project"]
    assert all(r["result"] == "unchanged" for r in sources.verify_track_a(p))
    assert all(r["current_bytes"] == int(r["baseline_bytes"]) for r in sources.verify_history(p) if r["file"].startswith("track_b"))


def test_tracks_stay_distinguishable(run):
    t = run["tables"]
    assert {r["track"] for r in t["marking_validation"]} == {"A"}
    assert all({r["track"] for r in t[k]} == {"B"} for k in ("passage_inventory", "annotation_status", "figurative_spans", "decision_events", "category_status"))
    assert all(r["track"] == "A" for r in read(run["project"].track_a / "claims.csv")) and any(r["kind"] == "source edition" for r in t["unresolved_cases"])


def test_yuannu_never_enters_the_dissertation_scope(run):
    rows = [r for r in run["tables"]["annotation_status"] if r["source_id"] == "YN-DOCX"]
    assert rows and {r["scope"] for r in rows} == {"reconstruction_candidate"}


def test_unresolved_list_covers_every_open_decision(run):
    u = run["tables"]["unresolved_cases"]
    assert sum(r["kind"] == "metaphor status" for r in u) == 35 and sum(r["kind"] == "figurative span" for r in u) == 10
