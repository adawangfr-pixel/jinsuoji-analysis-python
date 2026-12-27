import re
from collections import Counter
import pytest
from jinsuoji import counts
from jinsuoji.config import ScopeError
from jinsuoji.tables import read

ZH = ("JSJ-PDF", "JSJ-RTF", "JSJ-V2", "YN-DOCX", "YN-PDF")


def literary(texts, sid): return [x.normal.text[slice(*x.bounds)] for x in sorted((x for x in texts.values() if x.source_id == sid), key=lambda x: x.relative_path)]


@pytest.fixture(scope="session")
def pdf_yuannu(full):
    """YN-PDF is not part of the sample extraction, so it is read again here."""
    from jinsuoji import extract, sources
    p = full["project"]
    s = next(s for s in p.table("sources") if s["source_id"] == "YN-PDF")
    x = extract.extract(sources.path_of(p, s), s, next(r for r in p.table("extraction_rules") if r["source_id"] == "YN-PDF"))
    return x.normal.text[slice(*x.bounds)]


def source_text(sid, texts, pdf_yuannu): return pdf_yuannu if sid == "YN-PDF" else "\n".join(literary(texts, sid))


def test_frequency_finishes_without_problems(full):
    assert full["c_problems"] == []


@pytest.mark.parametrize("sid", ZH)
def test_characters_recounted_from_the_file(full, texts, pdf_yuannu, sid):
    """Second method: count characters by code point in a new extraction, without passages or patterns."""
    again = Counter(c for c in source_text(sid, texts, pdf_yuannu) if 0x4E00 <= ord(c) <= 0x9FFF or 0x3400 <= ord(c) <= 0x4DBF)
    rows = [r for r in full["c"]["chinese_characters"] if r["source_id"] == sid]
    assert {r["form"]: r["raw_count"] for r in rows if r["raw_count"]} == dict(again)
    assert {r["raw_denominator"] for r in rows} == {sum(again.values())}
    assert sum(r["normalised_count"] for r in rows) == rows[0]["normalised_denominator"]


def test_english_recounted_from_the_file(full, texts):
    """Second method: walk through the text letter by letter."""
    t, words, cur = source_text("GC-PDF", texts, None) + " ", Counter(), ""
    letter = lambda c: "a" <= c.lower() <= "z" or 0xC0 <= ord(c) <= 0xFF
    for i, c in enumerate(t):
        if letter(c) or (cur and c in "'’-" and letter(t[i + 1])):
            cur += c
        elif cur:
            words[cur.lower()] += 1
            cur = ""
    assert {r["normalised_form"]: r["count"] for r in full["c"]["english_words"]} == dict(words) and sum(words.values()) == 21420


@pytest.mark.parametrize("sid", ZH + ("GC-PDF",))
def test_keywords_recounted_from_the_file(full, texts, pdf_yuannu, sid):
    """Second method: one search with all forms, longest first."""
    en = sid == "GC-PDF"
    forms = sorted((l["form"] for l in full["project"].table("lexicon") if l["active"] == "yes" and (l["language"] == "en") == en), key=len, reverse=True)
    again = Counter(m.lower() for m in re.findall(rf"(?i)\b(?:{'|'.join(forms)})\b" if en else "|".join(forms), source_text(sid, texts, pdf_yuannu)))
    for table in (("keywords_en_per_words",) if en else ("keywords_zh_per_characters", "keywords_zh_per_words")):
        rows = [r for r in full["c"][table] if r["source_id"] == sid]
        assert len(rows) == len(forms) and all(r["raw_count"] == again[r["original_form"]] for r in rows)
        assert all(r["raw_rate_per_10000"] == round(r["raw_count"] * 10000 / r["raw_denominator"], 2) for r in rows)


def test_tokens_give_back_every_sentence(full):
    for t in full["texts"].values():
        for r, ks in zip(t.rows, t.raw_tokens):
            assert "".join(k.text for k in ks) == "".join(r["normalised_text"].split()) if t.id != "GC-PDF" else all(r["normalised_text"][k.start:k.end] == k.text for k in ks)


def test_units_never_mix(full):
    unit = lambda t, k="unit": {r[k] for r in full["c"][t]}
    assert unit("chinese_characters") == unit("keywords_zh_per_characters") == {"Chinese characters"}
    assert unit("chinese_words") == unit("keywords_zh_per_words") == {"segmented Chinese words"}
    assert unit("english_words") == unit("keywords_en_per_words") == {"English words"}


def test_identical_text_counts_once(full):
    rows = full["c"]["corpus_totals"]
    size = {(r["view"], r["name"], r["unit"]): r["size"] for r in rows}
    assert size[("source", "JSJ-RTF", "Chinese characters")] == size[("source", "JSJ-PDF", "Chinese characters")] == 25595
    assert size[("unique text", "all unique Chinese texts", "Chinese characters")] == 25595 + 26746 + 64393 + 69245
    assert not any("English" in r["unit"] and "Chinese" in r["name"] for r in rows)


def test_every_normalised_place_leads_back_to_the_raw_text(full):
    c = Counter((r["rule_id"], r["source_id"]) for r in full["c"]["variant_places"])
    assert (c[("SV-01", "YN-PDF")], c[("SV-02", "JSJ-PDF")], c[("SV-02", "JSJ-RTF")]) == (107, 8, 8)
    assert [c[(f"SV-{n:02d}", "YN-PDF")] for n in range(3, 8)] == [8, 2, 2, 1, 1] and [c[(f"SV-{n:02d}", "GC-PDF")] for n in (8, 9)] == [8, 2]
    text = {r["passage_id"]: r for t in full["texts"].values() for r in t.rows}
    for r in full["c"]["variant_places"]:
        p = text[r["passage_id"]]
        a = int(r["position"].split(":")[-1]) - int(p["start_offset"])
        assert p["normalised_text"][a:a + len(r["raw_form"])] == r["raw_form"]


def test_normalised_counts_change_only_by_the_listed_rules(full):
    rows = {(r["source_id"], r["form"]): r for r in full["c"]["chinese_characters"]}
    assert (rows[("YN-PDF", "梯")]["raw_count"], rows[("YN-PDF", "梯")]["normalised_count"], rows[("YN-PDF", "娣")]["normalised_count"]) == (121, 14, 121)
    assert (rows[("JSJ-PDF", "皮")]["raw_count"], rows[("JSJ-PDF", "皮")]["normalised_count"]) == (17, 9)
    changed = {r["form"] for r in full["c"]["variant_effects"] if r["source_id"] == "YN-PDF" and r["unit"] == "Chinese characters"}
    assert changed <= {"梯", "娣", "涕", "蝉", "婥", "姚", "姊"} | {v["variant"] for v in full["project"].table("variants_zh")} | {v["standard"] for v in full["project"].table("variants_zh")}
    assert next(r for r in full["c"]["chinese_words"] if (r["source_id"], r["form"]) == ("YN-PDF", "银娣"))["raw_count"] == 0


def test_misread_english_forms_keep_their_raw_count(full):
    note = next(n for n in full["c"]["english_forms_and_damage"] if n["kind"].startswith("Names close"))
    assert note["occurrences"] == 13 and "Ch'i-chlao (8)" in note["examples"]
    count = {r["normalised_form"]: r["count"] for r in full["c"]["english_words"]}
    assert (count["ch'i-ch'iao"], count["ch'i-chlao"], count["chl-ch'iao"]) == (126, 8, 2)


def test_only_the_existing_dictionary_is_used(full):
    used = {r["original_form"] for t in ("keywords_zh_per_characters", "keywords_en_per_words") for r in full["c"][t]}
    assert used == {l["form"] for l in full["project"].table("lexicon")} and not used & {"懒怠", "languid"} and len(used) == 23
    assert read(full["project"].config / "candidate_terms.csv") == []


def test_a_second_count_is_identical(full):
    folder, _, problems = counts.run(full["project"], "TEST-5C-2", "TEST-5B", date="2026-12-26")
    clean = lambda f: f.read_text(encoding="utf-8-sig").replace("TEST-5C-2", "TEST-5C")
    names = [f.relative_to(folder) for f in folder.rglob("*") if f.suffix in (".csv",) and f.name != "integrity_history.csv"]
    assert problems == [] and len(names) >= 14 and all(clean(folder / n) == clean(full["c_folder"] / n) for n in names)


def test_changed_passages_are_refused(full, tmp_path):
    f = full["b_folder"] / "full_text" / "passages.csv"
    before = f.read_bytes()
    try:
        f.write_bytes(before + b"x")
        with pytest.raises(ValueError, match="changed after the run"):
            counts.load(full["project"], "TEST-5B")
    finally:
        f.write_bytes(before)


def test_the_next_stage_is_still_closed(full):
    with pytest.raises(ScopeError):
        full["project"].require_stage("5E")
