import pytest
from conftest import need_originals
from jinsuoji import pipeline, sources
from jinsuoji.config import ScopeError
from jinsuoji.tables import read, append, write_report, ProtectedTableError


def test_originals_match_registered_fingerprints(project):
    need_originals()
    rows = sources.verify_originals(project)
    assert len(rows) == 23 and all(r["result"] == "unchanged" for r in rows)


def test_originals_unchanged_after_a_full_run(run):
    assert all(r["result_after_run"] == "unchanged" for r in run["tables"]["integrity_originals"])


def test_changed_original_stops_the_run(project):
    need_originals()
    f = next(project.originals.rglob("第七章.docx"))
    data = f.read_bytes()
    f.unlink()                       # removes the link in the temporary copy only
    f.write_bytes(data + b"x")
    with pytest.raises(pipeline.IntegrityError):
        pipeline.run(project, "T")
    assert not (project.root / "outputs" / "T").exists()


def test_identical_text_keeps_both_source_records(run):
    inv = {r["source_id"]: r for r in run["tables"]["source_inventory"] if r["source_id"].startswith("JSJ")}
    a, b = inv["JSJ-PDF"], inv["JSJ-RTF"]
    assert a["analytical_text_sha256"] == b["analytical_text_sha256"] and a["analytical_text_id"] == b["analytical_text_id"]
    assert a["sha256"] != b["sha256"] and a["file_id"] != b["file_id"]
    assert inv["JSJ-V2"]["identical_text_in"] == "none"


def test_track_a_cannot_be_written(project):
    with pytest.raises(ProtectedTableError):
        append(project.track_a / "claims.csv", [dict(claim_id="X")])
    with pytest.raises(ProtectedTableError):
        write_report(project.track_a / "outputs" / "x.csv", [dict(a=1)])


def test_changed_track_a_is_detected(project):
    f = project.track_a / "claims.csv"
    f.write_bytes(f.read_bytes() + b"\r\nX")
    assert "CHANGED" in {r["result"] for r in sources.verify_track_a(project)}


def test_edited_history_is_detected_but_growth_is_allowed(project):
    f = project.track_b / "metaphor_decisions.csv"
    last = read(f)[-1]
    append(f, [last | dict(decision_id="MD-9999", supersedes=last["decision_id"])])
    assert all(r["result"] == "earlier rows unchanged" for r in sources.verify_history(project))
    f.write_bytes(f.read_bytes().replace(b"metaphorical", b"METAPHORICAL", 1))
    assert "CHANGED" in {r["result"] for r in sources.verify_history(project)}


def test_full_corpus_scope_is_refused(project):
    f = project.config / "settings.toml"
    f.write_text(f.read_text(encoding="utf-8").replace('scope = "sample"', 'scope = "full"'), encoding="utf-8")
    from jinsuoji.config import Project
    with pytest.raises(ScopeError):
        pipeline.run(Project.load(project.root), "T")
