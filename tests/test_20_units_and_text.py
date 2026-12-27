"""Research phase: local texts, units, the annotation store, protection. Every answer in these tests is invented."""
import shutil
import pytest
from conftest import ROOT, copy_project, local_text, need_originals
from jinsuoji import annotate as A, localtext, protection, textalign, versions
from jinsuoji.config import Project
from jinsuoji.tables import read


def research_copy(target):
    """A copy with runs and derived tables. The complete texts are linked in, if they are on this computer."""
    p = copy_project(target)
    shutil.copytree(ROOT / "outputs", p.root / "outputs", ignore=shutil.ignore_patterns("full_text"), dirs_exist_ok=True)
    shutil.copytree(ROOT / "derived", p.root / "derived", ignore=shutil.ignore_patterns("__pycache__"))
    for f in (ROOT / "data" / "legacy").rglob("*"):
        if f.is_file():
            t = p.root / "data" / "legacy" / f.relative_to(ROOT / "data" / "legacy")
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, t)
    have = local_text()
    if have:
        t = p.root / "local" / localtext.BASE / "passages.csv"
        t.parent.mkdir(parents=True)
        shutil.copyfile(have, t)
    return p


@pytest.fixture
def lab(tmp_path):
    return research_copy(tmp_path)


def change(unit, dimension, value, state="provisional", slot="", note="", evidence=""):
    return dict(unit_id=unit, dimension=dimension, slot=slot, value=value, decision_state=state, evidence=evidence, note=note)


def save(store, *changes, day="2027-01-05"):
    return store.record(list(changes), [], "Ada Wang", day, "test", "test.xlsx", "x" * 64, 0, "test")


U = "AU-AT-JSJ-1:7767-7769"


# ---- texts ----
def test_texts_are_rebuilt_byte_for_byte(tmp_path):
    need_originals()
    p = copy_project(tmp_path)
    (p.root / "outputs" / "RUN-C002").mkdir(parents=True)
    shutil.copy(ROOT / "outputs" / "RUN-C002" / "run_metadata.json", p.root / "outputs" / "RUN-C002")
    path, how = localtext.prepare(p)
    assert how.startswith("rebuilt") and "local" in path.parts
    assert localtext.prepare(p)[1].startswith("already")
    path.write_text(path.read_text(encoding="utf-8").replace("月亮", "月光", 1), encoding="utf-8")
    with pytest.raises(localtext.LocalTextError):
        localtext.load(p)


def test_a_place_is_found_by_position_and_by_id(lab):
    need_originals()
    a = "\n".join(localtext.look_up(lab, "AT-JSJ-1:7767-7769"))
    assert "【寂寂】" in a and "FC-JSJ-PDF-S00312" in a
    assert "level: sentence" in "\n".join(localtext.look_up(lab, "FC-JSJ-PDF-S00312"))
    with pytest.raises(localtext.LocalTextError):
        localtext.look_up(lab, "FC-NOTHING")


# ---- units ----
def test_units_are_the_positions_of_run_c008():
    p = Project.load(ROOT)
    units, places = read(A.folder(p) / "units.csv"), versions.positions(p)
    assert units == A.build_units(p, None) and len(units) == len({u["unit_id"] for u in units}) == 1384
    assert sum(u["counting_status"] == "counted" for u in units) == 1272
    assert [u["text_position_id"] for u in units] == [x["text_position_id"] for x in places]
    assert len({i for u in units for i in u["sample_expression_ids"].split("; ")} - {"none"}) == 32         # all sample expressions that a search can find


def test_a_store_is_never_created_twice(lab):
    with pytest.raises(FileExistsError):
        A.initialise(lab, None)


# ---- decisions ----
def test_a_new_store_holds_no_decision(lab):
    s = A.Store(lab)
    assert s.events == [] and s.audit() == [] and {s.status(u) for u in s.units} == {"not_reviewed"}


def test_history_of_a_decision(lab):
    s = A.Store(lab)
    save(s, change(U, "lexical_validation", "valid"))
    assert s.status(U) == "provisional"
    save(s, change(U, "lexical_validation", "valid", "verified"), change(U, "contextual_sense", "invented sense", "verified"))
    assert s.status(U) == "verified"
    save(s, change(U, "contextual_sense", A.OPEN, note="needs the printed edition"))
    assert s.status(U) == "unresolved"
    save(s, change(U, "contextual_sense", A.WITHDRAWN, note="entered by mistake"))
    chain = [e for e in s.events if e["dimension"] == "contextual_sense"]
    assert [e["value"] for e in chain] == ["invented sense", A.OPEN, A.WITHDRAWN] and [e["sequence"] for e in chain] == ["1", "2", "3"]
    assert chain[1]["supersedes"] == chain[0]["event_id"] and s.current(U, "contextual_sense") is None
    assert s.audit() == [] and len(s.batches) == 4


def test_a_rejected_candidate(lab):
    s = A.Store(lab)
    save(s, change(U, "lexical_validation", "not_valid", "verified", note="invented reason"))
    assert s.status(U) == "rejected_candidate"
    with pytest.raises(A.AnnotationError, match="needs lexical_validation"):
        save(s, change(U, "literal_figurative", "literal"))


@pytest.mark.parametrize("changes,message", [
    ([("literal_figurative", "figurative")], "needs lexical_validation"),
    ([("lexical_validation", "valid"), ("figurative_mechanism", "metaphor")], "needs literal_figurative"),
    ([("lexical_validation", "valid"), ("literal_figurative", "literal"), ("figurative_mechanism", "metaphor")], "needs literal_figurative"),
    ([("lexical_validation", "metaphor")], "not an allowed value"),
    ([("lexical_validation", "not_valid")], "needs a note"),
    ([("contextual_sense", A.OPEN)], "needs a note"),
    ([("contextual_sense", A.WITHDRAWN)], "no decision to withdraw|needs a note")])
def test_steps_need_the_step_before(lab, changes, message):
    with pytest.raises(A.AnnotationError, match=message):
        save(A.Store(lab), *[change(U, d, v) for d, v in changes])
    assert A.Store(lab).events == []


def test_a_later_step_is_never_more_certain_than_the_first(lab):
    with pytest.raises(A.AnnotationError, match="only provisional"):
        save(A.Store(lab), change(U, "lexical_validation", "valid"), change(U, "literal_figurative", "figurative", "verified"))


def test_a_category_is_independent_of_the_mechanism(lab):
    s = A.Store(lab)
    save(s, change(U, "lexical_validation", "valid"), change(U, "literal_figurative", "literal"), change(U, "semantic_category", "assigned", slot="SPACE"), change(U, "semantic_category", "rejected", slot="DESOLATE"))
    assert s.current(U, "figurative_mechanism") is None and s.audit() == []
    with pytest.raises(A.AnnotationError, match="12 categories"):
        save(s, change(U, "semantic_category", "assigned", slot="METAPHOR"))


def test_only_a_registered_reviewer_decides(lab):
    with pytest.raises(A.AnnotationError, match="reviewers.csv"):
        A.Store(lab).record([change(U, "lexical_validation", "valid")], [], "Claude", "2027-01-05", "test", "t", "x", 0, "t")


def test_a_changed_history_is_found(lab):
    s = A.Store(lab)
    save(s, change(U, "lexical_validation", "valid"))
    f = A.folder(lab) / "annotation_events.csv"
    f.write_text(f.read_text(encoding="utf-8").replace(",valid,", ",not_valid,"), encoding="utf-8")
    assert any("changed after the import" in b for b in A.Store(lab).audit())


def test_a_row_added_by_hand_is_found(lab):
    with open(A.folder(lab) / "annotation_events.csv", "a", encoding="utf-8") as f:
        f.write(f"AN-000001,AB-0001,{U},lexical_validation,,1,valid,verified,,,Ada Wang,2027-01-05,\n")
    assert any("outside an approved import" in b for b in A.Store(lab).audit())


# ---- protection ----
def test_protected_files(lab):
    protection.stop_if_changed(lab)
    names = {r["file"] for r in protection.check(lab)}
    for f in ("config/dictionary_v1_2.json", "outputs/RUN-C006/raw_matches.csv", "outputs/RUN-C007/raw_matches.csv", "outputs/RUN-C008/raw_matches.csv", "review/author_acceptance_log.csv", "review/pending/jinsuoji_revision_workbook_IMP-002.xlsx", "data/track_a/example_records.csv", "derived/unique_text_statistics_C006-C008/cross_run_summary.csv"):
        assert f in names
    with open(lab.root / "review" / "author_acceptance_log.csv", "a", encoding="utf-8") as f:
        f.write("ACC-999,2027-01-05,test,1,t,t,t,t,t\n")
    protection.stop_if_changed(lab)                       # the log may grow
    with open(lab.root / "outputs" / "RUN-C008" / "raw_matches.csv", "a", encoding="utf-8") as f:
        f.write("x")
    with pytest.raises(protection.ProtectionError, match="RUN-C008"):
        protection.stop_if_changed(lab)
    with pytest.raises(FileExistsError):
        protection.register(lab)


# ---- alignment, on invented texts ----
def test_shared_blocks_of_one_language():
    a, b = "甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉", "甲乙丙丁戊己庚辛壬癸子丑X寅卯辰巳午未申酉"
    blocks = textalign.same_language(a, b)
    assert blocks == [(0, 0, 12), (12, 13, 8)] and textalign.differences(a, b, blocks) == [(12, 12, 12, 13)]
    assert textalign.same_language("甲乙", "丙丁") == []


def test_sentences_of_two_languages():
    zh = ["小明走进屋里坐下来喝茶。", "他笑了。", "外面下着很大很大的雨，街上没有一个人影。", "小红没有来。"]
    en = ["Ming walked into the room, sat down and drank tea.", "He smiled.", "Outside it was raining very hard,", "and nobody was to be seen in the street.", "Hong did not come."]
    got = [(a, b) for a, b, *_ in textalign.bilingual(zh, en, [("小明", "Ming"), ("小红", "Hong")])]
    assert got == [([0], [0]), ([1], [1]), ([2], [2, 3]), ([3], [4])]
