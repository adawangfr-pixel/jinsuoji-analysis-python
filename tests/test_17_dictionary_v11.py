"""Dictionary V1.1 and the comparison with RUN-C006. Each test names the decision it checks."""
import hashlib
import json
import shutil
import pytest
from conftest import ROOT, copy_project
from test_16_candidates import five_d, forms, look, pipes  # noqa: F401
from jinsuoji import candidates as C, dictionary_v1 as V1, dictionary_v11 as D, rundiff
from jinsuoji.config import Project
from jinsuoji.tables import read


@pytest.fixture(scope="module")
def book():
    return D.build(Project.load(ROOT))


def by(book): return {e["term_id"]: e for e in book["entries"]}


def names(book, i): return [f["form"] for f in by(book)[i]["search_forms"]]


def search(pipes, book, i, *lines):
    e = by(book)[i]
    return look(pipes, [e], *lines, sid="GC-PDF" if e["language"] == "en" else "JSJ-V2")[0]


def test_the_stored_file_is_what_the_decisions_give(book):
    p = Project.load(ROOT)
    assert (p.config / "dictionary_v1_1.json").read_text(encoding="utf-8") == D.dump(book)
    assert D.problems(p, book) == []


def test_version_1_is_still_the_default_and_unchanged():
    p = Project.load(ROOT)
    assert (p.config / "dictionary_v1.json").read_text(encoding="utf-8") == V1.dump(V1.build(p))
    assert C.run.__defaults__[-2:] == ("1.0", None)


def test_all_ids_and_the_history_stay(book):
    old = json.loads((ROOT / "config" / "dictionary_v1.json").read_text(encoding="utf-8"))["entries"]
    for o, e in zip(old, book["entries"]):
        h = e["history"][0]
        assert (o["term_id"], o["term"], o["author_decision"], o["status"], [f["form"] for f in o["search_forms"]]) == (e["term_id"], e["term"], h["author_decision"], h["status"], h["search_forms"])


def test_counts_of_the_dictionary(book):
    n = {a: b for a, b, _ in D.counts(book)}
    assert n["Original entries"] == n["Approved"] + n["Revised"] + n["Rejected"] == n["Active original entries"] + n["Rejected"] + n["Title register"] + n["Name register"] + n["Pending"] == 166
    assert (n["All active entries"], n["Pending"]) == (144, 1)


def test_every_active_rule_finds_its_own_form(pipes, book):
    """Every form of every active entry, in an invented sentence."""
    seen = 0
    for e in book["entries"]:
        for f in e["search_forms"] if e["status"] == "active" else []:
            sid = f["only_in_sources"][0] if f["only_in_sources"] else "GC-PDF" if e["language"] == "en" else "JSJ-V2"
            text = f"It {f['form']} {f['needed_in_sentence']}." if e["language"] == "en" else f"他{f['form']}，{f['needed_in_sentence']}。"
            assert any(m["surface_form"] == f["form"] for m in look(pipes, [e], text, sid=sid)[0]), (e["term_id"], f["form"])
            seen += 1
    assert seen >= 144


def test_rq01_laughing_verb_after_a_modifier(pipes, book):
    assert len(search(pipes, book, "ST-096", "他冷笑道。", "他微微一笑道。", "他嗤的一笑道。")) == 3


def test_rq03_glasses_is_out_only_at_listed_places(pipes, book):
    assert forms(search(pipes, book, "ST-075", "The glass and two glasses.")) == [("glass", "independent"), ("glasses", "independent")]
    assert len(book["excluded_places"]) == 3 and {r["surface_form"] for r in book["excluded_places"]} == {"glasses"}


def test_rq05_closed_list_for_hate(pipes, book):
    m = search(pipes, book, "ST-100", "记恨，可恨，积恨，国恨。恨不得。她恨他。")
    assert [f for f, s in forms(m) if s != "contained"] == ["记恨", "可恨", "积恨", "国恨", "恨"]
    assert sum(s == "contained" for _, s in forms(m)) == 5


def test_rq06_cases(pipes, book):
    assert sorted(forms(search(pipes, book, "ST-055", "一点一滴。"))) == [("一滴", "contained"), ("一点一滴", "independent")]
    assert forms(search(pipes, book, "ST-063", "三更。半夜三更。")) == [("半夜三更", "independent")]
    assert sorted(forms(search(pipes, book, "ST-106", "嫌人家。"))) == [("嫌人", "contained"), ("嫌人家", "independent")]
    assert sorted(forms(search(pipes, book, "ST-115", "鬼哭神号。"))) == [("哭", "contained"), ("鬼哭神号", "independent")]
    assert sorted(forms(search(pipes, book, "ST-142", "With three matchmakers and six wedding gifts."))) == [("matchmakers", "contained"), ("three matchmakers and six wedding gifts", "independent")]
    assert sorted(forms(search(pipes, book, "ST-079", "A mirror-bright lake."))) == [("mirror", "contained"), ("mirror-bright", "independent")]
    assert len(search(pipes, book, "ST-005", "小窗户。")) == 1


def test_rq06_miss_and_girl_are_apart(pipes, book):
    assert names(book, "ST-162") == ["小姐"] and names(book, "NC-009") == ["姑娘"]
    m = look(pipes, [by(book)["ST-162"], by(book)["NC-009"]], "小姐和姑娘。")[0]
    assert [(x["surface_form"], x["term_id"], x["shared_with_term_ids"]) for x in m] == [("小姐", "ST-162", "none"), ("姑娘", "NC-009", "none")]


def test_rq06_the_pending_word_is_not_searched(book):
    e = by(book)["ST-090"]
    assert e["term"] == "寂寂" and e["status"] == "held_for_review" and e["search_forms"] == []
    assert not any(f["form"] == "寂寂" for x in book["entries"] for f in x["search_forms"])


def test_two_forms_of_one_entry_count_once(pipes, book):
    m = search(pipes, book, "ST-064", "In the first watch of the night. He may watch.")
    assert forms(m) == [("first watch", "partial_overlap"), ("watch of the night", "partial_overlap")]
    assert [C.counted(x) for x in m] == [True, False]


@pytest.mark.parametrize("change,message", [(("V11-20,ST-100,add_form,记恨", "V11-20,ST-100,add_form,仇恨满"), "does not stand in the author's decisions"), (("V11-05,ST-049,set_status,,excluded_rejected", "V11-05,ST-049,set_status,,active"), "the workbook says reject"), (("V11-26,ST-063,remove_form,三更", "V11-26,ST-063,no_change,三更"), "may not be searched alone")])
def test_a_wrong_change_is_refused(tmp_path, change, message):
    p = copy_project(tmp_path)
    shutil.copytree(ROOT / "outputs" / "RUN-C005", p.root / "outputs" / "RUN-C005", dirs_exist_ok=True)
    f = p.root / "review" / "stage5D" / "dictionary_v1_1_changes.csv"
    text = f.read_text(encoding="utf-8")
    assert change[0] in text
    f.write_text(text.replace(*change), encoding="utf-8")
    assert any(message in b for b in D.problems(p, D.build(p)))


# ---- the stored run ----
RUN = ROOT / "outputs" / "RUN-C007"


def rows(name, run="RUN-C007"): return read(ROOT / "outputs" / run / f"{name}.csv")


def test_the_stored_run_can_be_checked_place_by_place():
    old, new, diff = {rundiff.place(m): m for m in rows("raw_matches", "RUN-C006")}, {rundiff.place(m): m for m in rows("raw_matches")}, rows("run_differences")
    assert {rundiff.place(r) for r in diff if r["change"] == "added"} == set(new) - set(old)
    assert {rundiff.place(r) for r in diff if r["change"] == "removed"} == set(old) - set(new)
    same = [k for k in set(old) & set(new)]
    assert all(old[k]["match_id"] == new[k]["match_id"] for k in same)
    fields = [f for f in next(iter(new.values())) if f not in ("run_id",)]
    listed = {rundiff.place(r) for r in diff}
    assert all(all(old[k][f] == new[k][f] for f in fields) for k in same if k not in listed)
    assert not any(r["basis"] == "NOT EXPLAINED" for r in diff)
    ids = [m["match_id"] for m in new.values()]
    assert len(ids) == len(set(ids)) and not {new[k]["match_id"] for k in set(new) - set(old)} & {m["match_id"] for m in old.values()}


def test_every_match_is_raw_and_nothing_is_decided():
    assert {m["match_status"] for m in rows("raw_matches")} == {"raw_match"}
    assert {d["possible_sense_status"] for d in rows("match_details")} == {"none", "proposal by Claude, not decided"}
    assert not any(m["surface_form"] == "寂寂" for m in rows("raw_matches"))


def test_rq01_rq02_and_rq04_are_recorded_for_every_place():
    m, d = rows("raw_matches"), {r["match_id"]: r for r in rows("match_details")}
    assert all(d[x["match_id"]]["construction"] != "not_applicable" for x in m if x["term_id"] in ("ST-096", "ST-097", "ST-098"))
    assert all(d[x["match_id"]]["possible_sense"] != "none" for x in m if x["term_id"] == "ST-125")
    assert {"冷笑道", "微微一笑道", "嗤的一笑道"} <= {r["complete_phrase"] for r in d.values()}


def test_rq07_damaged_text_is_reported_and_the_match_stays():
    m, bad = {x["match_id"]: x for x in rows("raw_matches")}, rows("source_quality_issues")
    v2 = [r for r in bad if r["source_id"] == "JSJ-V2"]
    assert len(v2) == 1 and v2[0]["match_readable"] == "yes" and m[v2[0]["match_id"]]["surface_form"] == "姑娘"


def test_run_c006_is_byte_identical():
    """Fingerprint of the first run as it was delivered."""
    h = hashlib.sha256((ROOT / "outputs" / "RUN-C006" / "raw_matches.csv").read_bytes()).hexdigest()
    assert h == "332f1a5778ca04798b3b17727b5ad7777600a804775db64ddeaa941393da8852"


def test_a_new_run_gives_the_stored_result(five_d):  # noqa: F811
    p = five_d["project"]
    shutil.copytree(ROOT / "outputs" / "RUN-C006", p.root / "outputs" / "RUN-C006", ignore=shutil.ignore_patterns("full_text"))
    folder, named, problems = C.run(p, "TEST-V11", date="2026-12-27", record=False, version="1.1", previous="RUN-C006")
    assert problems == []
    for f in ("run_differences", "difference_by_entry", "match_details", "excluded_matches", "source_quality_issues", "overlap_review"):
        assert (folder / f"{f}.csv").read_bytes() == (RUN / f"{f}.csv").read_bytes(), f
    drop = lambda rs: [{k: v for k, v in r.items() if k != "run_id"} for r in rs]
    assert drop(read(folder / "raw_matches.csv")) == drop(rows("raw_matches"))
