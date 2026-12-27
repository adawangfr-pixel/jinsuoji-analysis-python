import hashlib
from conftest import ROOT
from jinsuoji import fullcorpus, segment, sources
from jinsuoji.tables import read


def passages(full): return read(full["b_folder"] / "full_text" / "passages.csv")


def test_segmentation_finishes_without_problems(full):
    assert full["b_problems"] == [] and all(c["failures"] == 0 for c in full["b"]["segmentation_checks"])


def test_all_sources_are_covered_and_add_up(full):
    s = {r["source_id"]: r for r in full["b"]["source_segmentation_statistics"]}
    assert set(s) == {"JSJ-PDF", "JSJ-RTF", "JSJ-V2", "GC-PDF", "YN-DOCX", "YN-PDF"}
    for r in s.values():
        assert r["unaccounted_characters"] == 0 and r["all_characters"] == r["included_characters"] + r["unresolved_characters"] + r["excluded_characters"]
        assert r["characters_in_paragraphs"] == r["characters_in_sentences"]
    assert {k: r["size"] for k, r in s.items()} == {"JSJ-PDF": 25595, "JSJ-RTF": 25595, "JSJ-V2": 26746, "GC-PDF": 21420, "YN-DOCX": 64393, "YN-PDF": 69245}


def test_sentences_give_back_the_literary_text(full, texts):
    """Independent of the programme's own checks: join the stored sentences and compare with a new extraction."""
    joined = {}
    for r in passages(full):
        if r["level"] == "sentence":
            k = r["provenance"].rsplit(" [", 1)[0]
            joined[k] = joined.get(k, "") + "".join(r["normalised_text"].split())
    for rel, x in texts.items():
        assert joined[rel] == "".join(x.normal.text[slice(*x.bounds)].split())


def test_ids_are_unique_permanent_and_never_a_sample_id(full):
    rows = passages(full)
    ids = [r["passage_id"] for r in rows]
    assert len(set(ids)) == len(ids) and not {p["passage_id"] for p in read(full["project"].track_b / "passages.csv")} & set(ids)
    stored = {r["corpus_id"]: r["natural_key"] for r in read(ROOT / "data" / "track_b" / "corpus_ids.csv")}
    assert stored.keys() == set(ids)


def test_a_second_run_gives_the_same_ids_and_adds_none(full):
    p = full["project"]
    ids, links = (p.track_b / "corpus_ids.csv").read_bytes(), (p.track_b / "corpus_links.csv").read_bytes()
    folder, _, problems = fullcorpus.run(p, "TEST-5B-2", date="2026-12-26")
    assert problems == [] and (p.track_b / "corpus_ids.csv").read_bytes() == ids and (p.track_b / "corpus_links.csv").read_bytes() == links
    names = [f.relative_to(folder) for f in folder.rglob("*.csv") if f.name != "integrity_history.csv"]
    digest = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
    assert len(names) >= 17 and all(digest(folder / n) == digest(full["b_folder"] / n) for n in names)


def test_new_text_gets_a_new_number(project):
    row = dict(level="sentence", file_id="F-01", source_id="JSJ-PDF", start_offset=0, end_offset=2, normalised_text="新句")
    old = read(project.track_b / "corpus_ids.csv")
    last = max(r["corpus_id"] for r in old if r["corpus_id"].startswith("FC-JSJ-PDF-S"))
    new = segment.assign_ids([dict(row, level="paragraph"), row], old, "R", "d")
    assert new[1]["corpus_id"] > last and row["passage_id"] == new[1]["corpus_id"]


def test_sample_records_stay_traceable_and_unchanged(full):
    s = full["b"]["sample_passage_links"]
    assert len(s) == 23 and all(r["paragraph_ids"] and r["sentence_ids"] and r["reason"] for r in s)
    small = full["b"]["expression_and_span_links"]
    assert sum(r["record_type"] == "expression" for r in small) == 35 and sum(r["record_type"] == "span" for r in small) == 10 and all(r["sentence_ids"] for r in small)
    text = {r["passage_id"]: r for r in passages(full)}
    for r in small:
        if r["record_type"] == "expression":
            t = text[r["sentence_ids"]]
            a = r["start_offset"] - int(t["start_offset"])
            assert t["normalised_text"][a:a + len(r["text"])] == r["text"]
    assert len(read(full["project"].track_b / "alignments.csv")) == 12


def test_original_records_have_not_changed(full):
    p = full["project"]
    assert all(r["result"] == "unchanged" for r in sources.verify_originals(p) + sources.verify_track_a(p))
    assert all(r["current_bytes"] == int(r["baseline_bytes"]) for r in sources.verify_history(p) if r["file"].startswith("track_b"))


def test_scenes_follow_the_word_folders(full):
    b = full["b"]
    assert len(b["scene_mapping"]) == 6 and len(b["word_chapter_mapping"]) == len(b["pdf_chapter_mapping"]) == 15
    assert [(r["chapter"], r["chinese_characters_between"], r["effect_on_scene"]) for r in b["chapter_differences"]] == [("第四章", 762, "different scene"), ("第九章", 876, "none: same scene")]
    moved = [r for r in passages(full) if r["source_id"] == "YN-PDF" and r["chapter_reference"] == "第四章" and r["research_scene"].startswith("场景一")]
    assert moved and all(int(r["start_offset"]) < 13128 for r in moved)


def test_the_two_open_questions_are_documented(full):
    b = full["b"]
    assert [r["occurrences"] for r in b["name_variant_groups"]] == [76, 29, 2, 107] and len(b["name_variant_places"]) == 107
    assert len(b["other_name_forms"]) == 14
    warned = [r for r in passages(full) if "unreadable speech" in r["extraction_warning"] and r["level"] == "sentence"]
    assert {r["source_id"] for r in warned} == {"JSJ-V2"} and {r["page_reference"] for r in warned} == {"208", "236"}


def test_sentence_rules():
    cut = lambda t, lang, a=(): [t[i:j] for i, j in segment.sentences(t, lang, a)]
    assert cut("他说：“来了。”她笑！好", "zh") == ["他说：“来了。”", "她笑！", "好"]
    assert cut("天黑了。“", "zh") == ["天黑了。“"]
    assert cut('Mr. Lee came. "Who?" he said', "en", ["Mr"]) == ["Mr. Lee came.", '"Who?"', "he said"]
