"""Dictionary V1.2 and RUN-C008: the author's follow-up decisions on 恨不得 and 寂寂."""
import hashlib
import shutil
import pytest
from conftest import ROOT, copy_project
from test_16_candidates import five_d, forms, look, pipes  # noqa: F401
from jinsuoji import candidates as C, dictionary_v11 as V11, dictionary_v12 as D
from jinsuoji.config import Project
from jinsuoji.tables import read


@pytest.fixture(scope="module")
def book():
    return D.build(Project.load(ROOT))


def by(d): return {e["term_id"]: e for e in d["entries"]}


def rows(name, run="RUN-C008"): return read(ROOT / "outputs" / run / f"{name}.csv")


def test_the_stored_dictionary_is_valid(book):
    p = Project.load(ROOT)
    assert D.problems(p, book) == []
    assert (p.config / "dictionary_v1_2.json").read_text(encoding="utf-8") == D.dump(book)
    assert (p.config / "dictionary_v1_1.json").read_text(encoding="utf-8") == V11.dump(V11.build(p))


def test_only_two_entries_differ_from_v11(book):
    old = by(V11.build(Project.load(ROOT)))
    assert [i for i, e in by(book).items() if e != old[i]] == ["ST-090", "ST-100"]
    assert by(book)["ST-100"]["search_forms"] == old["ST-100"]["search_forms"]
    n = {a: b for a, b, _ in D.counts(book)}
    assert (n["All active entries"], n["Pending"]) == (145, 0)


def test_every_active_rule_finds_its_own_form(pipes, book):  # noqa: F811
    for e in book["entries"]:
        for f in e["search_forms"] if e["status"] == "active" else []:
            sid = f["only_in_sources"][0] if f["only_in_sources"] else "GC-PDF" if e["language"] == "en" else "JSJ-V2"
            text = f"It {f['form']} {f['needed_in_sentence']}." if e["language"] == "en" else f"他{f['form']}，{f['needed_in_sentence']}。"
            assert any(m["surface_form"] == f["form"] for m in look(pipes, [e], text, sid=sid)[0]), (e["term_id"], f["form"])


def test_jiji_is_approved_without_a_category(book):
    e = by(book)["ST-090"]
    assert (e["status"], e["author_decision"], e["category_code"], e["category_level"]) == ("active", "approve", "undecided", "undecided")
    assert e["evidence_scope"] == dict(status="source_verified_in_registered_PDFs", edition_independently_verified=False, sources=["JSJ-PDF", "JSJ-V2"])
    assert [(h["version"], h["status"]) for h in e["history"]] == [("1.0", "active"), ("1.1", "held_for_review")]


def test_jiji_stands_at_its_original_places_with_its_original_ids():
    pick = lambda run: [{k: m[k] for k in ("match_id", "source_id", "sentence_id", "start_offset", "end_offset", "page_reference", "surface_form")} for m in rows("raw_matches", run) if m["term_id"] == "ST-090"]
    assert pick("RUN-C008") == pick("RUN-C006") and len(pick("RUN-C008")) == 12
    e = rows("evidence_places")
    assert {r["edition_independently_verified"] for r in e} == {"false"}
    assert {(r["source_id"], r["evidence_scope"]) for r in e} == {("JSJ-PDF", D.SCOPE), ("JSJ-V2", D.SCOPE), ("JSJ-RTF", "extracted_text_only")}


def test_all_16_places_in_henbude_stay_and_do_not_count(pipes, book):  # noqa: F811
    t = [r for r in rows("match_types") if r["longer_expression"] == "恨不得"]
    assert len(t) == 16 and {(r["match_type"], r["counted"]) for r in t} == {("contained_in_longer_expression", "no")}
    old = {m["match_id"]: m for m in rows("raw_matches", "RUN-C007")}
    assert all(old[r["match_id"]]["contained_in"] == "compound: 恨不得" for r in t)
    m = look(pipes, [by(book)["ST-100"]], "恨不得。恨死他了。")[0]
    assert forms(m) == [("恨", "contained"), ("恨", "independent")]


def test_the_three_kinds_of_hate_add_up():
    m, t = [x for x in rows("raw_matches") if x["term_id"] == "ST-100"], rows("match_types")
    assert [x["match_id"] for x in m] == [r["match_id"] for r in t]
    assert {r["match_type"] for r in t} == {"exact_independent", "approved_compound", "contained_in_longer_expression"}
    assert all((r["counted"] == "yes") == C.counted(x) for x, r in zip(m, t))


def test_no_raw_match_was_lost_and_nothing_is_decided():
    old, new = rows("raw_matches", "RUN-C007"), {m["match_id"]: m for m in rows("raw_matches")}
    assert all({k: v for k, v in m.items() if k != "run_id"} == {k: v for k, v in new[m["match_id"]].items() if k != "run_id"} for m in old)
    assert {m["match_status"] for m in new.values()} == {"raw_match"}
    assert {(r["change"], r["surface_form"], r["basis"]) for r in rows("run_differences")} == {("added", "寂寂", "Follow-up 2")}


@pytest.mark.parametrize("run,print_", [("RUN-C006", "332f1a5778ca04798b3b17727b5ad7777600a804775db64ddeaa941393da8852"), ("RUN-C007", "27961bb76e2c5104878b3f3e91459911b9c30d17ab51844e90d485511435d136")])
def test_earlier_runs_are_unchanged(run, print_):
    assert hashlib.sha256((ROOT / "outputs" / run / "raw_matches.csv").read_bytes()).hexdigest() == print_


@pytest.mark.parametrize("name,change,message", [(D.CHANGES, ("set_category,,undecided", "set_category,,DESOLATE"), "category must stay undecided"), (D.FILES[2], (",false,", ",true,"), "printed edition"), ("dictionary_decision_log.csv", ("V12-05", "V12-99"), "decision log")])
def test_a_wrong_record_is_refused(tmp_path, name, change, message):
    p = copy_project(tmp_path)
    shutil.copytree(ROOT / "outputs" / "RUN-C005", p.root / "outputs" / "RUN-C005", dirs_exist_ok=True)
    f = p.root / "review" / "stage5D" / name
    text = f.read_text(encoding="utf-8")
    assert change[0] in text
    f.write_text(text.replace(*change), encoding="utf-8")
    assert any(message in b for b in D.problems(p, D.build(p)))


def test_a_new_run_gives_the_stored_result(five_d):  # noqa: F811
    p = five_d["project"]
    for r in ("RUN-C006", "RUN-C007"):
        shutil.copytree(ROOT / "outputs" / r, p.root / "outputs" / r, ignore=shutil.ignore_patterns("full_text"), dirs_exist_ok=True)
    folder, _, problems = C.run(p, "TEST-V12", date="2026-12-27", record=False, version="1.2", previous="RUN-C007")
    assert problems == []
    for f in ("run_differences", "match_types", "evidence_places", "match_details", "excluded_matches", "overlap_review", "term_frequency_by_source"):
        assert (folder / f"{f}.csv").read_bytes() == (ROOT / "outputs" / "RUN-C008" / f"{f}.csv").read_bytes(), f
