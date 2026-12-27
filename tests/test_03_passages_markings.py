from collections import Counter
from jinsuoji import markings
from jinsuoji.tables import read


def test_all_passages_reproduce_the_stored_text(run):
    stored = {p["passage_id"]: p["text"] for p in read(run["project"].track_b / "passages.csv")}
    rows = run["tables"]["passage_inventory"]
    assert len(rows) == 23 and all(r["normalised_text"] == stored[r["passage_id"]] for r in rows)


def test_original_text_differs_from_normalised_text_only_in_whitespace(run):
    squeeze = lambda t: "".join(t.split())
    assert all(squeeze(r["original_text"]) == squeeze(r["normalised_text"]) for r in run["tables"]["passage_inventory"])


def test_passages_name_file_page_and_paragraph(run):
    for r in run["tables"]["passage_inventory"]:
        assert r["relative_path"] and r["analytical_text_id"] and r["paragraph_index"] >= 1
        assert (r["page_start"] == "not_available") == (r["source_id"] == "YN-DOCX")


def test_segments_cover_the_passages(run):
    squeeze = lambda t: "".join(t.split())
    joined = {}
    for s in run["tables"]["segment_inventory"]:
        joined[s["passage_id"]] = joined.get(s["passage_id"], "") + s["text"]
    assert all(squeeze(joined[p["passage_id"]]) == squeeze(p["normalised_text"]) for p in run["tables"]["passage_inventory"])


def test_register_of_304_markings_is_unchanged(run):
    rows, reg = run["tables"]["marking_validation"], read(run["project"].track_a / "original_markings_register.csv")
    assert len(rows) == 304 and all({k: r[k] for k in o} == o for r, o in zip(rows, reg))
    assert all(r["register_match"] == "yes" for r in rows)


def test_text_match_never_hides_what_the_register_lacks(run):
    rows = run["tables"]["marking_validation"]
    assert Counter(r["text_match"] for r in rows) == {"exact_match": 195, "partial_match": 75, "no_comparable_text": 34}
    assert all(r["marked_text_end"] for r in rows if r["text_match"] == "partial_match")
    assert all(r["marked_text_full"] == r["marked_text_start"].strip() for r in rows if r["text_match"] == "exact_match")


def test_locations_and_the_nine_open_ones(run):
    rows = run["tables"]["marking_validation"]
    assert Counter(r["location_status"] for r in rows) == {"unique_document_location": 249, "unique_page_location": 12, "ambiguous_on_page": 9, "unlocated": 34}
    assert all((r["char_start"] == "") == (r["location_status"] in ("ambiguous_on_page", "unlocated")) for r in rows)
    assert Counter(r["validation_sample"] for r in rows) == {"overlaps a sample passage": 5, "outside the sample": 256, "position unknown": 43}


def test_text_comparison_labels():
    reg = lambda a, b, n: dict(marked_text_start=a, marked_text_end=b, marked_text_length=str(n))
    assert [markings.compare_text(*c)[0] for c in ((reg("moon", "", 5), "moon"), (reg("moon", "", 4), "noon"), (reg("The mo", "sky", 20), "The moon in the sky"), (reg("The mo", "sky", 40), "The moon in the sky"), (reg("", "", 0), ""))] \
        == ["exact_match", "mismatch", "partial_match", "mismatch", "no_comparable_text"]


def test_a_changed_mark_is_reported_field_by_field():
    m = dict(unit=2, marking_type="PDF highlight", colour="blue", date="2021-07-06", user="u", note="")
    r = dict(source_file="a.pdf", location="PDF p.2", marking_type="PDF highlight", colour="yellow", date_in_file="2021-07-06", user_in_file="u", original_note="x")
    assert markings.compare_record(r, m) == ["colour", "original_note"]


def test_one_marking_links_to_several_passages(run):
    links = run["tables"]["marking_passage_links"]
    assert {l["passage_id"] for l in links if l["marking_id"] == "M-YN-002"} == {"P-YN-DOCX-001", "P-YN-DOCX-002"}


def test_one_passage_links_to_several_markings_and_partial_overlap_is_kept():
    m = [dict(marking_id=i, source_file="f", char_start=a, char_end=b) for i, a, b in (("A", 0, 5), ("B", 3, 8), ("C", 0, 20))]
    s = [dict(passage_id="P", relative_path="d/f", char_start=2, char_end=8)]
    assert [l["relation"] for l in markings.link(m, s, "passage_id")] == ["partial_overlap", "passage_contains_marking", "marking_contains_passage"]


def test_real_partial_overlap(run):
    l = next(l for l in run["tables"]["marking_passage_links"] if l["marking_id"] == "M-JSJ-013")
    assert l["relation"] == "partial_overlap" and (l["overlap_start"], l["overlap_end"]) == (1705, 1714)
