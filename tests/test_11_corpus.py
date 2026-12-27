import hashlib
from conftest import ROOT
from jinsuoji import corpus, sources
from jinsuoji.tables import read


def test_preparation_finishes_without_problems(prepared):
    assert prepared["problems"] == []


def test_every_registered_file_is_in_the_inventory(prepared):
    t = prepared["tables"]
    assert len(t["source_inventory_full"]) == len(t["source_eligibility"]) == 23
    assert sum(r["processing_status"] == "extracted" for r in t["source_inventory_full"]) == 20
    assert {r["author_review"] for r in t["source_eligibility"]} == {"approved"}


def test_every_character_is_used_or_listed_as_excluded(prepared):
    assert all(r["unaccounted_characters"] == 0 for r in prepared["tables"]["extraction_statistics"])


def test_later_comment_and_other_works_are_excluded(prepared):
    rows = prepared["tables"]["exclusions"]
    gc = next(r for r in rows if r["source_id"] == "GC-PDF" and r["kind"] == "after_the_text")
    assert gc["text_begins"].startswith("THE END") and "yokosuke" in gc["text_ends"] and gc["unit"] == 42
    assert next(r for r in prepared["tables"]["extraction_statistics"] if r["source_id"] == "GC-PDF")["chinese_characters"] == 0
    assert {r["unit"] for r in rows if r["kind"] == "other_pages"} == {"1-167", "250-759", "1-8", "196"}


def test_pdf_and_rtf_hold_one_text_but_stay_two_records(prepared):
    rows = {r["measure"]: r["identical"] for r in prepared["tables"]["duplicate_text_report"]}
    assert rows["Fingerprint of the literary text"] == "yes" and rows["File fingerprint"] == "no"
    assert {r["source_id"]: r["counted_in_totals"] for r in prepared["tables"]["corpus_size"]} == {"JSJ-PDF": "yes", "JSJ-RTF": "no", "JSJ-V2": "yes", "GC-PDF": "yes", "YN-DOCX": "yes", "YN-PDF": "yes"}


def test_the_two_yuannu_copies_are_not_merged(prepared, texts):
    size = {r["source_id"]: r["size"] for r in prepared["tables"]["corpus_size"]}
    assert (size["YN-DOCX"], size["YN-PDF"]) == (64393, 69245)
    for rel, x in texts.items():
        if x.source_id == "YN-DOCX":
            stored = prepared["folder"] / "full_text" / "YN-DOCX" / (rel.rsplit("/", 1)[-1] + ".normalised.txt")
            assert stored.read_text(encoding="utf-8") == x.normal.text and "“" not in x.normal.text


def test_misread_name_is_left_as_it_is(prepared):
    t = (prepared["folder"] / "full_text" / "YN-PDF" / "怨女_11483179.pdf.normalised.txt").read_text(encoding="utf-8")
    assert t.count("银娣") == 0 and t.count("银梯") == 107


def test_differences_point_to_the_stored_text(prepared):
    folder = prepared["folder"] / "full_text"
    pdf = (folder / "YN-PDF" / "怨女_11483179.pdf.normalised.txt").read_text(encoding="utf-8")
    for r in prepared["tables"]["yuannu_differences"]:
        if r["text_pdf"]:
            assert pdf[r["position_pdf"]:].startswith(r["text_pdf"][:1]) and r["cause"] == "not decided"


def test_comparison_accounts_for_all_characters():
    class T:
        def __init__(self, s): self.chars, self.folded = list(s), s
    rows, same = corpus.compare(T("天地玄黄宇宙"), T("天地元黄大宇宙"))
    assert same == 5 and [r[0] for r in rows] == ["different_characters", "only_in_b"]


def test_preparation_can_be_repeated(prepared):
    folder, _, _ = corpus.run(prepared["project"], "TEST-CORPUS-2", date="2026-12-26", log=False)
    names = [f.relative_to(folder) for f in folder.rglob("*") if f.is_file() and f.suffix != ".xlsx" and f.name not in ("run_metadata.json", "run_report.md", "integrity_history.csv")]
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert len(names) > 60 and all(digest(folder / n) == digest(prepared["folder"] / n) for n in names)


def test_preparation_changes_no_record(prepared):
    p = prepared["project"]
    assert all(r["result"] == "unchanged" for r in sources.verify_originals(p) + sources.verify_track_a(p))
    assert len(read(p.track_b / "corpus_ids.csv")) == len(read(ROOT / "data" / "track_b" / "corpus_ids.csv")) and all(r["current_bytes"] == int(r["baseline_bytes"]) for r in sources.verify_history(p) if r["file"].startswith("track_b"))
