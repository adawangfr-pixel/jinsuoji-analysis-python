"""The post-run statistics: linkage, totals and protection of the run folders. Reads stored files only."""
import importlib.util
import shutil
import pytest
from conftest import ROOT

FOLDER = ROOT / "derived" / "unique_text_statistics_C006-C008"
spec = importlib.util.spec_from_file_location("derive", FOLDER / "derive_unique_text_statistics.py")
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)


def record(source, start=10, version="AT-JSJ-1", **more):
    return dict(match_id=f"RM-{source}-{start}", source_id=source, source_version=f"JSJ; {version}; edition: unknown", language="zh", start_offset=str(start), end_offset=str(start + 2), surface_form="寂寂", listed_form="寂寂", term_id="ST-090", shared_with_term_ids="none", overlap_status="independent", contained_in="none") | more


def linked(*records): return D.link(D.prepare(list(records)))


def test_a_new_calculation_gives_the_stored_tables(tmp_path):
    assert D.main(["--project", str(ROOT), "--out", str(tmp_path)]) == 0
    names = sorted(p.name for p in tmp_path.glob("*.csv"))
    assert len(names) == 7
    assert all((tmp_path / n).read_bytes() == (FOLDER / n).read_bytes() for n in names)


def test_the_two_files_of_one_text_are_linked():
    r = linked(record("JSJ-PDF"), record("JSJ-RTF"))
    assert len(r) == 1 and r[0]["link_status"] == "paired" and r[0]["text_position_id"] == "AT-JSJ-1:10-12"
    assert (r[0]["jsj_pdf_match_id"], r[0]["jsj_rtf_match_id"]) == ("RM-JSJ-PDF-10", "RM-JSJ-RTF-10")


@pytest.mark.parametrize("field,value", [("surface_form", "寂静"), ("term_id", "ST-001"), ("overlap_status", "contained")])
def test_a_pair_that_disagrees_is_not_forced(field, value):
    r = linked(record("JSJ-PDF"), record("JSJ-RTF", **{field: value}))
    assert [x["link_status"] for x in r] == ["ambiguous"] * 2 and r[0]["differing_fields"] != "none"


def test_a_missing_partner_and_another_version_stay_apart():
    r = linked(record("JSJ-PDF"), record("JSJ-RTF", 20), record("JSJ-V2", version="AT-JSJ-2"))
    assert [x["link_status"] for x in r] == ["unmatched", "unmatched", "single_record_version"]


def test_other_files_are_never_linked():
    assert [x["link_status"] for x in linked(record("YN-DOCX", version="AT-X"), record("YN-PDF", version="AT-X"))] == ["ambiguous"] * 2


def test_contradicting_records_are_reported(tmp_path):
    p = tmp_path / "p"
    for r in ("RUN-C001", *D.RUNS):
        shutil.copytree(ROOT / "outputs" / r, p / "outputs" / r, ignore=shutil.ignore_patterns("full_text"))
    (p / "config").mkdir()
    shutil.copy(ROOT / "config" / "dictionary_v1_2.json", p / "config")
    f = p / "outputs" / "RUN-C008" / "raw_matches.csv"
    f.write_text("".join(l for l in f.read_text(encoding="utf-8").splitlines(True) if "RM-JSJ-RTF-00096," not in l), encoding="utf-8")
    assert D.main(["--project", str(p), "--out", str(tmp_path / "o")]) == 1
    bad = {c["check"]: c["calculated"] for c in D.read(tmp_path / "o" / "validation_results.csv") if c["result"] == "DIFFERS"}
    assert bad["Unmatched positions"] == "1" and bad["source_record_matches"] == "1542" and "unique_text_matches" not in bad


def test_run_folders_are_protected():
    with pytest.raises(SystemExit):
        D.main(["--project", str(ROOT), "--out", str(ROOT / "outputs" / "RUN-C008")])
