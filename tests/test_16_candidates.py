"""Stage 5D. The numbers in the names follow the author's list of required tests."""
import json
import re
import shutil
from collections import Counter
from types import SimpleNamespace
import pytest
from conftest import ROOT, copy_project
from jinsuoji import candidates as C, dictionary_v1 as D, language, sources
from jinsuoji.config import Project
from jinsuoji.tables import read

ENTRY = dict(term="x", category_code="SPACE", category_level="possible_category", search_form_evidence="quoted_not_analysed", reporting_group="quoted_only", keyword_status="new_candidate", matching_rules=["R-01"], false_positive_risk="low")


def entry(i, forms, lang="zh", compounds=(), **more):
    rows = [dict(dict(form=f, role="approved_form", respect_capitals=False, only_in_sources=[], needed_in_sentence=""), **more) if isinstance(f, str) else f for f in forms]
    return ENTRY | dict(term_id=i, term=rows[0]["form"], language=lang, search_forms=rows, compounds_not_counted=[dict(compound=c, reason="test") for c in compounds])


@pytest.fixture(scope="module")
def pipes():
    return language.pipelines(Project.load(ROOT))


def look(pipes, entries, *lines, sid="JSJ-V2"):
    """Search invented sentences. Returns the matches and the other lists."""
    pipe, rows, at = pipes["en" if sid == "GC-PDF" else "zh"], [], 100
    for n, t in enumerate(lines, 1):
        rows.append(dict(passage_id=f"S{n}", parent_passage_id="P1", normalised_text=t, start_offset=str(at), end_offset=str(at + len(t)), raw_start="1:1", text_version="test", provenance="file [abcdefabcdef]", page_reference="1", chapter_reference="not_available", research_scene="not_available"))
        at += len(t)
    text = SimpleNamespace(rows=rows, pipe=pipe, raw_tokens=[pipe.tokens(t) for t in lines], place=lambda r, i: str(int(r["start_offset"]) + i))
    return C.search(entries, {sid: text}, {(sid, "abcdefabcdef"): "print"}, "TEST", dict(context_zh=5, context_en=10))


def forms(m): return [(x["surface_form"], x["overlap_status"]) for x in m]


def test_01_chinese_is_matched_exactly_and_not_by_words(pipes):
    m = look(pipes, [entry("A", ["腻滞"])], "腻滞的，又腻又滞。黑腻滞重")[0]
    assert [x["start_offset"] for x in m] == [100, 110]
    m = look(pipes, [entry("A", ["街"])], "他在街上走。")[0]
    assert m[0]["word_segmentation"] == "inside_longer_word" and m[0]["segmented_words"] == "街上" and m[0]["overlap_status"] == "independent"


def test_02_capitals_count_only_where_approved(pipes):
    e = [entry("A", ["moon"], "en"), entry("B", ["Miss"], "en", respect_capitals=True)]
    assert forms(look(pipes, e, "Moon and moon. Miss, do not miss it.", sid="GC-PDF")[0]) == [("Moon", "independent"), ("moon", "independent"), ("Miss", "independent")]


def test_03_listed_variants_are_found_with_their_role(pipes):
    e = [entry("A", ["glistening", dict(form="glistened", role="approved_addition", respect_capitals=False, only_in_sources=[], needed_in_sentence="")], "en")]
    m = look(pipes, e, "It glistened, glistening.", sid="GC-PDF")[0]
    assert [(x["surface_form"], x["form_role"]) for x in m] == [("glistened", "approved_addition"), ("glistening", "approved_form")]


def test_04_and_05_no_stemming_and_no_automatic_plural(pipes):
    e = [entry("A", ["smiled"], "en"), entry("B", ["street"], "en")]
    assert look(pipes, e, "She smiles, smiling; a smile. Streets, streetwise.", sid="GC-PDF")[0] == []


def test_06_a_listed_compound_is_kept_apart(pipes):
    m, over, _, _ = look(pipes, [entry("A", ["street"], "en", ["street lamp"])], "The street lamp in the street.", sid="GC-PDF")
    assert forms(m) == [("street", "contained"), ("street", "independent")] and m[0]["contained_in"] == "compound: street lamp" and over[0]["counted"] == "no" and "R-06" in m[0]["matching_rules"]


def test_07_to_09_longest_form_first_and_the_shorter_is_kept(pipes):
    e = [entry("A", ["泪"]), entry("B", ["眼泪"]), entry("C", ["恨"]), entry("D", ["幽恨"])]
    m, over, _, _ = look(pipes, e, "眼泪和泪，幽恨。")
    assert forms(m) == [("眼泪", "independent"), ("泪", "contained"), ("泪", "independent"), ("幽恨", "independent"), ("恨", "contained")]
    ids = {x["match_id"]: x for x in m}
    assert ids[m[1]["contained_in"]]["surface_form"] == "眼泪" and [o["other_form"] for o in over] == ["眼泪", "幽恨"]
    f = {r["term_id"]: r for r in C.frequencies(e, m, {"JSJ-V2": 100})}
    assert (f["A"]["raw_matches"], f["A"]["independent_matches"], f["A"]["contained_matches"]) == (2, 1, 1) and f["C"]["independent_matches"] == 0


def test_08b_neighbours_and_crossing_forms_both_count(pipes):
    m = look(pipes, [entry("A", ["寂寂"]), entry("B", ["一刹那"])], "这寂寂的一刹那")[0]
    assert forms(m) == [("寂寂", "independent"), ("一刹那", "independent")]
    m, over, _, _ = look(pipes, [entry("A", ["玻璃窗"]), entry("B", ["窗外"])], "玻璃窗外")
    assert forms(m) == [("玻璃窗", "partial_overlap"), ("窗外", "partial_overlap")] and {o["counted"] for o in over} == {"yes"}


def test_08c_one_form_under_two_entries_is_one_match(pipes):
    e = [entry("A", ["街"]), entry("B", ["街"])]
    m = look(pipes, e, "街。街。")[0]
    assert len(m) == 2 and {x["shared_with_term_ids"] for x in m} == {"B"}
    assert [(r["term_id"], r["raw_matches"], r["shared_with"]) for r in C.frequencies(e, m, {"JSJ-V2": 10})] == [("A", 2, "B"), ("B", 2, "A")]


def test_10_only_approved_normalisation_and_both_forms_are_shown(pipes):
    m, _, log, _ = look(pipes, [entry("A", ["太阳"])], "太陽里，太陰")
    assert len(m) == 1 and (m[0]["surface_form"], m[0]["normalised_form"]) == ("太陽", "太阳") and "R-12" in m[0]["matching_rules"] and log[0]["change_to_the_text"] == "none"
    m = look(pipes, [entry("A", ["ne'er-do-well"], "en")], "a ne’er-do-well and a neer-do-well", sid="GC-PDF")[0]
    assert [x["surface_form"] for x in m] == ["ne’er-do-well"]


def test_10b_phrases_allow_space_and_hyphen_but_no_other_sign(pipes):
    m = look(pipes, [entry("A", ["red-handed"], "en")], "red-handed, red handed, red, handed, redhanded", sid="GC-PDF")[0]
    assert [x["surface_form"] for x in m] == ["red-handed", "red handed"]


def test_a_needed_word_and_a_source_limit_are_respected(pipes):
    e = [entry("A", ["ruined"], "en", needed_in_sentence="whole life")]
    assert len(look(pipes, e, "It ruined the coat.", "It ruined my whole life.", sid="GC-PDF")[0]) == 1
    e = [entry("A", ["麻油西施"], only_in_sources=["YN-PDF"])]
    assert look(pipes, e, "麻油西施")[0] == [] and len(look(pipes, e, "麻油西施", sid="YN-PDF")[0]) == 1


# ---- the dictionary

@pytest.fixture
def with_c005(project):
    (project.root / "outputs").mkdir(exist_ok=True)
    shutil.copytree(ROOT / "outputs" / "RUN-C005", project.root / "outputs" / "RUN-C005")
    return project


def test_dictionary_is_valid_and_agrees_with_the_stored_one(with_c005):
    d = D.build(with_c005)
    assert D.problems(with_c005, d) == [] and D.dump(d) == (with_c005.config / "dictionary_v1.json").read_text(encoding="utf-8")
    assert [e["term_id"] for e in d["entries"]] == [f"ST-{n:03d}" for n in range(1, 167)]
    assert Counter(e["status"] for e in d["entries"]) == {"active": 143, "excluded_rejected": 6, "title_register": 7, "name_register": 4, "held_for_review": 6}
    assert Counter(e["author_decision"] for e in d["entries"]) == {"approve": 26, "revise": 134, "reject": 6}


def test_15_and_16_rejected_register_and_held_entries_have_no_search_form(with_c005):
    d = D.build(with_c005)
    off = [e for e in d["entries"] if e["status"] != "active"]
    assert len(off) == 23 and all(not e["search_forms"] and e["reporting_group"] == "not_searched" for e in off)
    active = {f["form"] for e in d["entries"] for f in e["search_forms"]}
    assert not active & {"更", "滴", "啃", "嫌", "打", "cold", "beam of light", "sparkle", "watch of the night", "苍凉", "裹脚", "foot-binding", "七巧", "银娣", "Yindi", "Ch'i-ch'iao", "怨女", "胭脂", "rouge", "pink", "二奶奶", "Second Mistress", "懒怠", "languid", "想起", "remember", "jealous", "lonely"}
    assert not active & {r["form"] for r in d["new_candidate_proposals"]} and not any(r["active"] for r in d["new_candidate_proposals"])


def test_17_legacy_keywords_are_a_group_of_their_own(with_c005):
    d = D.build(with_c005)
    assert {e["term"] for e in d["entries"] if e["reporting_group"] == "legacy_keyword"} == {"窗户", "满月", "下弦月", "月光", "moonlight", "明月", "笑道", "smiled", "smiling"}


def test_a_form_outside_the_approved_text_is_refused(with_c005):
    p = with_c005.root / "review" / "stage5D" / "search_forms_v1.csv"
    with open(p, "a", encoding="utf-8", newline="") as f:
        f.write("ST-011,gluey,approved_form,no,,\r\nST-021,cold,approved_form,no,,\r\n")
    bad = D.problems(with_c005, D.build(with_c005))
    assert any("gluey" in b for b in bad) and any("ST-021" in b for b in bad)


# ---- the complete texts

@pytest.fixture(scope="session")
def five_d(full, tmp_path_factory):
    """The run on the complete texts, in a copy."""
    p = copy_project(tmp_path_factory.mktemp("five_d"))
    out = p.root / "outputs"
    shutil.copytree(full["b_folder"], out / "RUN-C002")
    shutil.copytree(ROOT / "outputs" / "RUN-C005", out / "RUN-C005")
    shutil.copy2(full["project"].track_b / "corpus_ids.csv", p.track_b / "corpus_ids.csv")
    folder, named, problems = C.run(p, "TEST-5D", date="2026-12-27")
    return dict(project=p, folder=folder, tables=named, problems=problems, texts=full["texts"])


def test_the_run_has_no_problem_and_covers_six_sources(five_d):
    assert five_d["problems"] == []
    s = five_d["tables"]["source_processing_status"]
    assert [r["source_id"] for r in s] == ["JSJ-PDF", "JSJ-RTF", "JSJ-V2", "GC-PDF", "YN-DOCX", "YN-PDF"] and {r["status"] for r in s} == {"processed"}


def test_11_to_14_text_offsets_links_and_fingerprints(five_d):
    files = {r["sha256"] for r in five_d["project"].table("sources")}
    where = {r["passage_id"]: r for t in five_d["texts"].values() for r in t.rows}
    whole = read(five_d["project"].root / "outputs" / "RUN-C002" / "full_text" / "passages.csv")
    paragraphs = {r["passage_id"]: r for r in whole if r["level"] == "paragraph"}
    for m in five_d["tables"]["raw_matches"]:
        r, para = where[m["sentence_id"]], paragraphs[m["paragraph_id"]]
        a = m["start_offset"] - int(r["start_offset"])
        assert r["normalised_text"][a:m["end_offset"] - int(r["start_offset"])] == m["surface_form"]
        assert int(para["start_offset"]) <= m["start_offset"] < m["end_offset"] <= int(para["end_offset"]) and para["source_id"] == r["source_id"] == m["source_id"]
        assert m["source_fingerprint"] in files and m["source_fingerprint"][:12] in r["provenance"]
    assert all(r["result"] == "unchanged" for r in sources.verify_originals(five_d["project"]) + sources.verify_track_a(five_d["project"]))


def test_a_second_method_finds_the_same_places(five_d):
    """Plain counting in the joined sentences, without the search module."""
    d = json.loads((five_d["folder"] / "dictionary_v1.json").read_text(encoding="utf-8"))
    for sid, t in five_d["texts"].items():
        lang, places = "en" if sid == "GC-PDF" else "zh", set()
        for e in d["entries"]:
            for f in e["search_forms"]:
                if e["language"] != lang or (f["only_in_sources"] and sid not in f["only_in_sources"]):
                    continue
                for r in t.rows:
                    s, form = r["normalised_text"], f["form"]
                    if f["needed_in_sentence"] and f["needed_in_sentence"] not in s:
                        continue
                    if lang == "en":
                        s = s.replace("’", "'").replace("-", " ")
                        form = form.replace("-", " ")
                        if not f["respect_capitals"]:
                            s, form = s.lower(), form.lower()
                    else:
                        s = t.pipe.fold(s)
                    at = s.find(form)
                    while at >= 0:
                        b = at + len(form)
                        if lang == "zh" or not ((s[at - 1:at].isascii() and s[at - 1:at].isalpha()) or (s[b:b + 1].isascii() and s[b:b + 1].isalpha())):
                            places.add((r["passage_id"], int(r["start_offset"]) + at, form.lower()))
                        at = s.find(form, at + 1)
        mine = {(m["sentence_id"], m["start_offset"], re.sub("[- ]+", " ", (m["surface_form"] if m["normalised_form"] == "same" else m["normalised_form"])).lower()) for m in five_d["tables"]["raw_matches"] if m["source_id"] == sid}
        assert mine == places, sid


def test_old_keywords_agree_with_stage_5c(five_d, full):
    old = {(r["source_id"], r["original_form"]): r["raw_count"] for k in ("keywords_zh_per_characters", "keywords_en_per_words") for r in full["c"][k]}
    now = Counter((m["source_id"], m["surface_form"].lower()) for m in five_d["tables"]["raw_matches"])
    for (sid, form), n in old.items():
        extra = now[(sid, "玻璃窗")] if form == "玻璃" else 0         # Stage 5C left out 玻璃 inside 玻璃窗; here it stays as contained
        assert now[(sid, form)] - extra == n, (sid, form)


def test_18_every_match_is_a_raw_match_and_nothing_is_decided(five_d):
    rows = five_d["tables"]["raw_matches"]
    assert {m["match_status"] for m in rows} == {"raw_match"} and not any("metaphor" in k or "strategy" in k for k in rows[0])
    review = read(five_d["folder"] / "false_positive_review_candidates.csv")
    assert review and {r["reviewer_decision"] + r["reviewer_note"] for r in review} == {""}
    p = five_d["project"]
    decided = (p.track_b / "metaphor_decisions.csv").read_bytes()
    assert len(decided) == 14079 and (ROOT / "data" / "track_b" / "metaphor_decisions.csv").read_bytes().startswith(decided)      # the author may have added decisions later


def test_19_the_same_text_counts_once(five_d):
    t = five_d["tables"]
    by = {s: {r["term_id"]: r for r in t["term_frequency_by_source"] if r["source_id"] == s} for s in ("JSJ-PDF", "JSJ-RTF")}
    v = [r for r in t["term_frequency_by_version"] if r["text_group"] == "JSJ text 1"]
    assert {r["source_ids"] for r in v} == {"JSJ-PDF; JSJ-RTF"} and len(v) == len(by["JSJ-PDF"])
    assert all(r["raw_matches"] == by["JSJ-PDF"][r["term_id"]]["raw_matches"] == by["JSJ-RTF"][r["term_id"]]["raw_matches"] for r in v)
    assert len({r["text_group"] for r in t["term_frequency_by_version"]}) == 5


def test_counts_add_up_and_units_stay_apart(five_d):
    t = five_d["tables"]
    for r in t["term_frequency_by_source"]:
        assert r["raw_matches"] == r["independent_matches"] + r["contained_matches"] and r["independent_matches"] == sum(r[c] for c in C.ROLES.values())
        assert r["denominator_unit"] == ("English words" if r["source_id"] == "GC-PDF" else "Chinese characters")
    for k in ("matches_by_group", "matches_by_category", "source_processing_status"):
        assert sum(r["raw_matches"] for r in t[k]) == len(t["raw_matches"])
    assert all(m["overlap_status"] == "contained" for m in t["raw_matches"] if m["contained_in"] != "none")


def test_20_a_second_run_gives_the_same_files(five_d):
    folder = C.run(five_d["project"], "TEST-5D-2", date="2026-12-27", record=False)[0]
    for f in sorted(five_d["folder"].glob("*")):
        if f.is_file() and f.name not in ("run_metadata.json", "integrity_history.csv"):       # time of the run; size of the run log
            assert f.read_text(encoding="utf-8-sig").replace("TEST-5D", "X") == (folder / f.name).read_text(encoding="utf-8-sig").replace("TEST-5D-2", "X"), f.name


def test_a_missing_source_or_a_changed_dictionary_stops_the_run(five_d, tmp_path):
    p = five_d["project"]
    f = p.config / "dictionary_v1.json"
    before = f.read_bytes()
    try:
        f.write_bytes(before.replace(b"sticky", b"stucky"))
        with pytest.raises(C.SearchError):
            C.run(p, "TEST-STOP", record=False)
    finally:
        f.write_bytes(before)
    assert not (p.root / "outputs" / "TEST-STOP").exists()
