import pytest
from jinsuoji import frequency, language
from jinsuoji.tables import read


@pytest.fixture
def pipes(project):
    return language.pipelines(project)


def passage(text, lang="zh", start=0, pid="P", src="S"):
    return dict(passage_id=pid, source_id=src, relative_path=src, scene="s", chapter="c", page_start=1, paragraph_index=1, language=lang, normalised_text=text, char_start=start, char_end=start + len(text))


def test_counting_units(pipes):
    assert pipes["zh"].count("月亮，moon 3。") == 2
    assert pipes["en"].count("Ch'i-ch'iao said: the moon—cold.") == 5


def test_names_stay_whole_and_text_is_preserved(pipes):
    t = "七巧道：长安你过来，太陽好"
    toks = pipes["zh"].tokens(t)
    assert {"七巧", "长安", "太陽"} <= {k.text for k in toks} and "".join(k.text for k in toks) == t


def test_variant_forms_match_without_changing_the_text(pipes):
    lex = [dict(lexicon_id="L", group="SUN", language="zh", form="太阳", active="yes")]
    assert [h[2] for h in frequency.match("太陽和太阳", "zh", lex, pipes["zh"])] == ["太陽", "太阳"]


def test_longest_form_wins_and_whole_english_words_only(project, pipes):
    lex = project.table("lexicon")
    assert [h[2] for h in frequency.match("玻璃窗和玻璃", "zh", lex, pipes["zh"])] == ["玻璃窗", "玻璃"]
    assert [h[2] for h in frequency.match("Moonlight on the moon; moons", "en", lex, pipes["en"])] == ["Moonlight", "moon"]


def test_sample_matches_equal_the_reviewed_expressions(run):
    old = {(e["passage_id"], e["lexicon_id"], e["surface_form"], e["start_in_passage"]) for e in read(run["project"].track_b / "expressions.csv") if e["extraction_method"] == "dictionary_search"}
    new = {(m["passage_id"], m["lexicon_id"], m["match"], str(m["start_in_passage"])) for m in run["tables"]["keyword_matches"]}
    assert len(new) == 32 and new == old


def test_manual_entries_are_not_in_group_counts(run):
    assert sum(r["raw_matches"] for t in ("sample_keywords_zh", "sample_keywords_en") for r in run["tables"][t]) == 32
    assert not {"懒怠", "languid"} & {m["match"] for m in run["tables"]["keyword_matches"]}


def test_rate_uses_the_right_unit(project, pipes):
    p = [passage("月亮" + "山" * 98)]
    lex = [l for l in project.table("lexicon") if l["group"] == "MOON"]
    m = frequency.keyword_matches(p, lex, pipes)
    r = frequency.rate_table(m, p, lex, pipes, lambda r: (r["source_id"],), ("source_id",), 10000, "zh")[0]
    assert (r["raw_matches"], r["denominator"], r["denominator_unit"], r["sample_passage_rate"], r["passages_counted"]) == (1, 100, "Chinese characters", 100.0, 1)


def test_overlapping_passages_are_refused(pipes):
    with pytest.raises(ValueError):
        frequency.denominators([passage("月亮月亮"), passage("月亮", start=2, pid="Q")], pipes, lambda r: (r["source_id"],))


def test_sources_are_counted_separately(run):
    assert {r["source_id"] for r in run["tables"]["sample_keywords_zh"]} == {"JSJ-PDF", "JSJ-V2", "YN-DOCX"}
    assert {r["source_id"] for r in run["tables"]["sample_keywords_en"]} == {"GC-PDF"}


def test_concordance_points_to_the_word(run):
    text = {p["passage_id"]: p for p in run["tables"]["passage_inventory"]}
    for c in run["tables"]["concordance"]:
        p = text[c["passage_id"]]
        assert p["normalised_text"][c["char_start"] - p["char_start"]:c["char_end"] - p["char_start"]] == c["match"]
        assert c["left"] + c["match"] + c["right"] in p["normalised_text"]


FREQUENCY = ("sample_keywords_zh", "sample_keywords_en", "sample_keyword_forms_zh", "sample_keyword_forms_en", "sample_keywords_by_scene_zh", "sample_keywords_by_scene_en")


def test_every_frequency_row_names_its_denominator(run):
    for t in FREQUENCY + ("sample_words_zh", "sample_words_en"):
        rows = run["tables"][t]
        assert {r["scope"] for r in rows} == {"validation sample"} and {r["denominator_type"] for r in rows} == {"selected passages, not a complete text"}
        assert all(r["source_id"] and r["denominator"] and r["denominator_unit"] for r in rows)
    assert not any("rate_per_10000" in r for t in FREQUENCY for r in run["tables"][t])


def test_chinese_and_english_never_share_a_table(run):
    units = {t: {r["denominator_unit"] for r in run["tables"][t]} for t in FREQUENCY + ("sample_words_zh", "sample_words_en")}
    assert all(u == ({"English words"} if t.endswith("en") else {"Chinese words (segmented)"} if t == "sample_words_zh" else {"Chinese characters"}) for t, u in units.items())


def test_raw_counts_are_the_same_as_in_the_stage_4_run(run):
    from conftest import ROOT
    old = {(r["source_id"], r["group"]): r["raw_matches"] for r in read(ROOT / "outputs" / "RUN-S005" / "keyword_by_source.csv")}
    new = {(r["source_id"], r["group"]): str(r["raw_matches"]) for t in ("sample_keywords_zh", "sample_keywords_en") for r in run["tables"][t]}
    assert new == old


# The next tests use the stored sample passages, so they run without the original files.

def test_chinese_segmentation_of_the_stored_passages(project, pipes):
    rows = [p for p in read(project.track_b / "passages.csv") if p["language"] == "zh"]
    assert len(rows) == 17
    for p in rows:
        toks = pipes["zh"].tokens(p["text"])
        assert "".join(t.text for t in toks) == p["text"] and all(p["text"][t.start:t.end] == t.text for t in toks)
        assert sum(t.kind == "word" for t in toks) > 1


def test_fixed_chinese_sentence_is_segmented_as_recorded(pipes):
    words = [t.text for t in pipes["zh"].tokens("窗格子里，月亮从云里出来了。") if t.kind == "word"]
    assert "月亮" in words and "".join(words) == "窗格子里月亮从云里出来了"


def test_stored_passages_give_the_32_reviewed_matches(project, pipes):
    old = {(e["passage_id"], e["surface_form"], int(e["start_in_passage"])) for e in read(project.track_b / "expressions.csv") if e["extraction_method"] == "dictionary_search"}
    new = {(p["passage_id"], m[2], m[0]) for p in read(project.track_b / "passages.csv") for m in frequency.match(p["text"], p["language"], project.table("lexicon"), pipes[p["language"]])}
    assert len(old) == 32 and new == old
