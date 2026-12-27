import pytest
from jinsuoji import extract, sources
from jinsuoji.normalise import normalise


def test_chinese_normalisation_removes_only_whitespace():
    raw = ["  天就快亮了。\n那扁扁的 下弦月，太陽\u3000"]
    n = normalise(raw, "zh")
    assert n.text == "天就快亮了。那扁扁的下弦月，太陽"
    assert all(raw[u][r] == c for c, (u, r) in zip(n.text, n.positions))


def test_english_normalisation_keeps_case_and_punctuation():
    raw = ["  Ch'i-ch'iao  said,\n\"Oh—!\"  \n 5 \n"]
    n = normalise(raw, "en", r"\s*\d+\s*")
    assert n.text == "Ch'i-ch'iao said, \"Oh—!\" "
    assert [(k, t) for *_, k, t in n.excluded] == [("page_furniture", "5")]


def test_nothing_is_lost_except_whitespace_and_declared_furniture(texts):
    for rel, x in texts.items():
        dropped = [set() for _ in x.raw]
        for u, a, b, _, _ in x.normal.excluded:
            dropped[u].update(range(a, b))
        used = set(x.normal.positions)
        for u, raw in enumerate(x.raw):
            lost = [c for r, c in enumerate(raw) if (u, r) not in used and r not in dropped[u] and not c.isspace() and c != "\ufeff"]
            assert not lost, f"{rel}: {lost[:5]}"


def test_every_position_leads_back_to_the_same_character(texts):
    for x in texts.values():
        for c, (u, r) in zip(x.normal.text, x.normal.positions):
            assert x.raw[u][r] == c or (c == " " and (x.raw[u][r].isspace() or r == x.normal.positions[-1][1] or x.language == "en"))


def test_position_map_rebuilds_all_positions(texts):
    x = next(iter(texts.values()))
    rebuilt = [(u, r + k) for _, u, r, n in x.normal.runs() for k in range(n)]
    assert rebuilt == x.normal.positions


def test_extraction_is_reproducible(project, texts):
    rules = {r["source_id"]: r for r in project.table("extraction_rules")}
    for s in project.table("sources"):
        if s["source_id"] in ("JSJ-PDF", "JSJ-RTF", "GC-PDF"):
            again = extract.extract(sources.path_of(project, s), s, rules[s["source_id"]])
            assert again.normal.text == texts[s["relative_path"]].normal.text


def test_page_notes_stay_out_of_the_text(texts):
    x = next(x for x in texts.values() if x.source_id == "JSJ-PDF")
    assert x.notes and "十年前后分界线" not in x.normal.text and "三爷借钱" not in x.normal.text


def test_later_comment_is_outside_the_literary_text(texts):
    x = next(x for x in texts.values() if x.source_id == "GC-PDF")
    a, b = x.bounds
    assert x.normal.text[a:b].endswith("can have no ending.") and "THE END" in x.normal.text[b:]


def test_known_problems_are_located_and_not_repaired(run):
    known = [r for r in run["tables"]["extraction_uncertainties"] if r["kind"].startswith("known")]
    assert len(known) == 17 and all(r["char_position"] != "not_located" for r in known)
    assert any(r["kind"] == "unusual character" for r in run["tables"]["extraction_uncertainties"])


def test_plain_text_in_two_encodings(tmp_path):
    for enc in ("utf-8", "gb18030"):
        f = tmp_path / f"{enc}.txt"
        f.write_bytes("月亮。".encode(enc))
        assert extract.read_txt(f)[1] == ["月亮。"]


def test_unreadable_text_is_an_error_not_a_guess(tmp_path):
    f = tmp_path / "x.txt"
    f.write_bytes(b"\xff\xff\xff")
    with pytest.raises(ValueError):
        extract.read_txt(f)
