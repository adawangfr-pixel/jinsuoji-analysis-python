import re
import pytest
from conftest import need_originals
from jinsuoji import dissertation, stage5g
from jinsuoji.config import ScopeError
from jinsuoji.tables import read


@pytest.fixture(scope="session")
def five_g(full):
    p = full["project"]
    (p.root / "outputs" / "RUN-C002").mkdir(exist_ok=True)
    import shutil
    shutil.copytree(full["b_folder"], p.root / "outputs" / "RUN-C002", dirs_exist_ok=True)
    folder, named, problems = stage5g.run(p, "TEST-5G", date="2026-12-26")
    return dict(project=p, folder=folder, tables=named, problems=problems, diss=dissertation.Dissertation(p))


def plain(s): return re.sub(r"\s", "", s)


@pytest.fixture(scope="session")
def pages():
    """Second reading of the PDF, page by page, without the programme's joining rules."""
    need_originals()
    import pymupdf
    from conftest import ROOT
    with pymupdf.open(next((ROOT / "data" / "originals" / "dissertation").glob("*.pdf"))) as d:
        return [plain(re.sub(r"^Translation of Authority: Feminist Translation in Eileen Chang's Jinsuo Ji\s*\n\s*\d+\s*\n", "", q.get_text())) for q in d]


def test_stage_5g_finishes_without_problems(five_g):
    assert five_g["problems"] == []


def test_all_32_examples_are_there_once(five_g):
    rows = five_g["tables"]["dissertation_examples"]
    assert [r["example_number"] for r in rows] == list(range(1, 33))
    assert sum(r["kind"] == "quotation" for r in five_g["tables"]["dissertation_evidence_register"]) == 66


def test_every_wording_stands_on_the_stated_page(five_g, pages):
    t = five_g["tables"]
    for r in t["dissertation_evidence_register"] + [dict(wording=x["supporting_quotation"], pdf_pages=x["pdf_page"], evidence_id=x["term_id"]) for x in t["search_dictionary_evidence"]]:
        n = [int(p) for p in r["pdf_pages"].split("-")]
        assert plain(r["wording"]) in "".join(pages[n[0] - 1:n[-1]]), r["evidence_id"]


def test_numbers_and_references_agree_with_the_pdf(five_g, pages):
    body = "".join(pages)
    assert [int(n) for n in re.findall(r"e\.g\.(\d+):", body)] == list(range(1, 33))
    cited = [r["cited_as"] for r in five_g["tables"]["dissertation_evidence_register"] if r["kind"] == "quotation" and r["cited_as"] != "none"]
    assert len(cited) == 61 and all(plain(f"({c})") in body for c in cited)


def test_statuses(five_g):
    rows = five_g["tables"]["dissertation_examples"]
    assert {r["reconstruction_status"] for r in rows} <= set(stage5g.STATUSES)
    assert [r["example_number"] for r in rows if r["reconstruction_status"] != "dissertation_explicit"] == [27]
    assert all(r["explicit_observation"] != "not_discussed" or r["explicit_interpretation"] != "not_discussed" for r in rows if r["reconstruction_status"] == "dissertation_explicit")


def test_the_harbin_edition_is_never_claimed(five_g):
    rows = [r for r in five_g["tables"]["dissertation_evidence_register"] if "2005a" in r["cited_as"]]
    assert len(rows) == 26 and all("unavailable" in r["edition_status"] for r in rows)


def test_earlier_track_a_records_agree_with_the_reconstruction(five_g):
    whole = {f"{q['example_number']}{q['part']}": plain(q["wording"]) for q in five_g["diss"].quotations()}
    for r in read(five_g["project"].track_a / "examples.csv"):
        assert plain(r["quoted_text"]) in whole[r["example_id"]], r["example_id"]


def test_stage_5g_adds_nothing_to_track_a_or_the_dictionary(five_g):
    p = five_g["project"]
    from jinsuoji import sources
    assert all(r["result"] == "unchanged" for r in sources.verify_track_a(p)) and read(p.config / "candidate_terms.csv") == []
    assert {r["addition_id"] for r in five_g["tables"]["example_records_proposed"]} == {"not_assigned"}
    with pytest.raises(ScopeError):
        p.require_stage("5E")


def test_dictionary_rules(five_g):
    rows = five_g["tables"]["proposed_search_terms"]
    assert {r["category_code"] for r in rows} == {c["category_code"] for c in five_g["project"].table("categories")}
    assert {r["lexicon_id"] for r in rows} - {"none"} == {l["lexicon_id"] for l in five_g["project"].table("lexicon")}
    assert not any(w in (r["term"] + r["proposed_variants"]).lower() for r in rows for w in ("懒怠", "languid"))
    assert {r["approval"] for r in rows} == {"proposed"} and all(r["supporting_quotation"] and r["reason"] for r in rows)
    assert not any("count" in k or "rate" in k for k in rows[0])


def test_quoted_terms_stand_in_a_quotation_and_new_ones_are_marked(five_g):
    q = [plain(x["wording"]).lower() for x in five_g["diss"].quotations()]
    for r in five_g["tables"]["proposed_search_terms"]:
        if r["evidence_class"] == "quoted_not_analysed":
            assert r["term_stands_in_support"] == "yes" and any(plain(r["supporting_quotation"]).lower() in x for x in q), r["term"]
        if r["evidence_class"] == "explicitly_discussed":
            assert r["term_in_dissertation"] != "not in the dissertation", r["term"]


def test_the_review_list_of_stage_5g_marks_candidates(five_g):
    a, b = five_g["tables"]["name_variant_review"], five_g["tables"]["english_variant_review"]
    assert len(a) == 14 and len(b) == 10 and {r["evidence_status"] for r in a + b} == {"candidate_ocr_variant"}
    assert sum(r["word_text_has_yindi"] == "yes" for r in a) == 6
    assert [r["raw_count"] for r in five_g["tables"]["english_variant_counts"]] == [126, 8, 2]


def test_source_warning_is_visible(five_g, full):
    from openpyxl import load_workbook
    for f in (five_g["folder"] / "name_variant_review.xlsx", full["c_folder"] / "full_text" / "english_word_frequency.xlsx", full["b_folder"] / "segmentation_validation_report.xlsx"):
        first = load_workbook(f).worksheets[0]
        assert any("GC-PDF" in str(c.value) and "f10m" in str(c.value) for row in first.iter_rows() for c in row), f.name
