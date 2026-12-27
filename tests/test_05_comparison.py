import pytest
from jinsuoji import compare

same = lambda t: t.replace("陽", "阳")


@pytest.mark.parametrize("a,b,kind", [("，", "。", "punctuation"), ("", "，", "punctuation"), ("陽", "阳", "orthographic_variant"), ("", "太太", "only_in_b"), ("太太", "", "only_in_a"),
                                      ("月", "日", "wording"), ("人", "人都齐了吧", "longer_in_b"), ("人都齐了吧", "人", "longer_in_a")])
def test_neutral_labels(a, b, kind):
    assert compare.classify(a, b, same, 1.5) == kind


def test_spelling_difference_in_the_full_moon_passage(run):
    d = [r for r in run["tables"]["copy_differences"] if r["passage_a"] == "P-JSJ-PDF-004"]
    assert [(r["difference"], r["text_a"], r["text_b"]) for r in d] == [("orthographic_variant", "陽", "阳")]


def test_known_gap_is_not_called_an_omission(run):
    d = [r for r in run["tables"]["copy_differences"] if r["passage_a"] == "P-JSJ-PDF-006"]
    assert d and all(r["source_condition"] == "known gap or garbling nearby" for r in d)


def test_no_label_names_a_strategy_or_intention(run):
    words = " ".join(r["difference"] + r["review"] for r in run["tables"]["copy_differences"])
    assert not any(w in words for w in ("foreign", "domestic", "strategy", "intention", "translator"))


def test_character_comparison_needs_one_language(run):
    p = {r["passage_id"]: r for r in run["tables"]["passage_inventory"]}
    with pytest.raises(ValueError):
        compare.characters(p["P-JSJ-PDF-001"], p["P-GC-PDF-001"], same, 1.5)


def test_unconfirmed_alignments_stay_unresolved(run):
    rows = run["tables"]["version_alignment"]
    assert len(rows) == 12 and all(r["unresolved"] == "yes" and r["status"].startswith("proposal") for r in rows)
