"""Dictionary V1.2: V1.1 plus the author's follow-up decisions on 恨不得 and 寂寂. V1 and V1.1 stay as they are."""
import copy
from . import dictionary_v1 as v1, dictionary_v11 as v11
from .sources import fingerprint
from .tables import read

VERSION = "1.2"
CHANGES = "dictionary_v1_2_changes.csv"
FILES = ("author_decisions_follow_up_2026-12-27.md", CHANGES, "evidence_places_v1_2.csv")
SCOPE = "source_verified_in_registered_PDFs"
NO_EFFECT = ("Follow-up 1, 恨不得: all 16 places stay in the records as `contained` and are not counted.", "Follow-up 1, 恨死: still counted as 恨.")
dump = v1.dump


def build(project):
    folder = project.root / "review" / "stage5D"
    d = copy.deepcopy(v11.build(project))
    by = {e["term_id"]: e for e in d["entries"]}
    changes = read(folder / CHANGES)
    for i in dict.fromkeys(c["term_id"] for c in changes):
        e = by[i]
        e["history"].append(dict(version="1.1", author_decision=e["author_decision"], status=e["status"], evidence_class=e["evidence_class"], search_forms=[f["form"] for f in e["search_forms"]], category_code=e["category_code"], note=e["note"]))
    for c in changes:
        e, a = by[c["term_id"]], c["action"]
        if a == "set_status":
            e |= dict(status=c["role"], author_decision="approve", author_note=c["basis"], note=c["note"])
        elif a == "add_form":
            e["search_forms"].append(v11._form(c["form"], c["role"]))
        elif a == "set_category":
            e |= dict(category_code=c["role"], category_label="Undecided", category_level=c["role"])
        elif a == "set_evidence":
            e["evidence_scope"] = dict(status=c["role"], edition_independently_verified=False, sources=sorted({r["source_id"] for r in read(folder / FILES[2]) if r["evidence_scope"] == c["role"]}))
        e["changes"].append({k: c[k] for k in ("change_id", "action", "form", "basis", "note")})
        if e["status"] == "active":
            e["matching_rules"], e["reporting_group"] = v1._rules(e, e["search_forms"]), v1.group(e)
    return d | dict(dictionary="Dictionary V1.2", version=VERSION, based_on=dict(version=v11.VERSION, sha256=fingerprint(project.config / "dictionary_v1_1.json")), sources=d["sources"] | {n: fingerprint(folder / n) for n in FILES})


def problems(project, d):
    """Everything that would forbid a run."""
    folder, old = project.root / "review" / "stage5D", v11.build(project)
    bad = v11.problems(project, old)
    if (project.config / "dictionary_v1_1.json").read_text(encoding="utf-8") != dump(old):
        bad.append("config/dictionary_v1_1.json was changed")
    changes, decided = read(folder / CHANGES), (folder / FILES[0]).read_text(encoding="utf-8")
    touched = {c["term_id"] for c in changes}
    if [e["term_id"] for e in d["entries"]] != [e["term_id"] for e in old["entries"]]:
        bad.append("Term IDs differ from version 1.1")
    for e, o in zip(d["entries"], old["entries"]):
        if e["term_id"] not in touched and e != o:
            bad.append(f"{e['term_id']}: differs from version 1.1 without an entry in the list of changes")
        if e["term_id"] in touched and (e["term"], e["history"][:-1], e["changes"][:len(o["changes"])]) != (o["term"], o["history"], o["changes"]):
            bad.append(f"{e['term_id']}: the earlier history was changed")
        if e["status"] == "active" and not (e["search_forms"] and e["matching_rules"] and e["author_decision"] in ("approve", "revise")):
            bad.append(f"{e['term_id']}: active without form, rule or approval")
    bad += [f"{c['change_id']}: {c['form']} does not stand in the author's decisions" for c in changes if c["form"] and c["form"] not in decided]
    by = {e["term_id"]: e for e in d["entries"]}
    if [c["compound"] for c in by["ST-100"]["compounds_not_counted"]] != ["恨不得"]:
        bad.append("ST-100: 恨不得 must stay set apart")
    if (by["ST-090"]["category_code"], by["ST-090"]["category_level"]) != ("undecided", "undecided"):
        bad.append("ST-090: the category must stay undecided")
    if by["ST-090"].get("evidence_scope", {}).get("status") != SCOPE or by["ST-090"]["evidence_scope"]["edition_independently_verified"] is not False:
        bad.append("ST-090: the evidence scope is not recorded as decided")
    if any(r["edition_independently_verified"] != "false" for r in read(folder / FILES[2])):
        bad.append("ST-090: a place claims verification against a printed edition")
    log = [(r["change_id"], r["term_id"], r["action"], r["form"], r["basis"]) for r in read(folder / "dictionary_decision_log.csv")]
    if log != [(c["change_id"], c["term_id"], c["action"], c["form"], c["basis"]) for f in ("dictionary_v1_1_changes.csv", CHANGES) for c in read(folder / f)]:
        bad.append("The decision log and the lists of changes differ")
    return bad


def counts(d):
    rows = {"Approved": "Decision approve, with 寂寂", "All active entries": "Searched", "Pending": "None"}
    return [(a, n, rows.get(a, m)) for a, n, m in v11.counts(d)]


def extra(project, d, matches):
    """The three kinds of match for 恨, and the evidence for 寂寂. Returns the tables and the problems found."""
    by, kinds = {m["match_id"]: m for m in matches}, []
    for m in matches:
        if m["term_id"] == "ST-100":
            inside = m["overlap_status"] == "contained"
            longer = m["contained_in"].removeprefix("compound: ") if m["contained_in"].startswith("compound") else by[m["contained_in"]]["surface_form"] if inside else "none"
            kinds.append(dict(match_id=m["match_id"], source_id=m["source_id"], term_id=m["term_id"], surface_form=m["surface_form"], match_type="contained_in_longer_expression" if inside else "exact_independent" if m["surface_form"] == "恨" else "approved_compound", longer_expression=longer, counted="no" if inside else "yes"))
    places = read(project.root / "review" / "stage5D" / FILES[2])
    bad = [f"Evidence place not found: {r['match_id']}" for r in places if (m := by.get(r["match_id"])) is None or tuple(str(m[k]) for k in ("term_id", "source_id", "sentence_id", "start_offset", "end_offset", "page_reference")) != tuple(r[k] for k in ("term_id", "source_id", "sentence_id", "start_offset", "end_offset", "page_reference"))]
    if len(places) != sum(m["term_id"] == "ST-090" for m in matches):
        bad.append("寂寂 was found at a place without an evidence record")
    return {"match_types": kinds, "evidence_places": places}, bad


def report(project, d, bad):
    changes, by = read(project.root / "review" / "stage5D" / CHANGES), {e["term_id"]: e for e in d["entries"]}
    words = dict(set_status="Status", add_form="Form added", set_category="Category", set_evidence="Evidence scope", no_change="Handling confirmed")
    return "\n".join(["# Dictionary V1.2: validation report", "", f"- Approved by the author on {d['approved_on']}; based on version {d['based_on']['version']}, which is unchanged", *[f"- `{n}`: SHA-256 `{h[:16]}`" for n, h in d["sources"].items()], f"- Result: {'passed, no obstacle to a run' if not bad else 'NOT PASSED'}", *[f"  - {b}" for b in bad], "",
                      "## Counts", "", "| Item | Entries | Meaning |", "| --- | --- | --- |", *[f"| {a} | {n} | {m} |" for a, n, m in counts(d)], "", "Approved, revised and rejected add up to 166. So do active original entries, rejected, both registers and pending.", "",
                      "## Checks", "", "- Dictionary V1.1 passes its own validation again, and its file is unchanged.", "- All term IDs are the same as in V1.1.", "- Only ST-090 and ST-100 differ from V1.1. Their earlier history is kept.", "- Every active entry has a search form, a matching rule and an approval.", "- 恨不得 stays set apart.", "- 寂寂 has no category, and no place claims a check against a printed edition.", "- The decision log agrees with both lists of changes.", "",
                      "## Changes", "", "| Change | Entry | Term | Kind | Form or value | Basis | Note |", "| --- | --- | --- | --- | --- | --- | --- |", *[f"| {c['change_id']} | {c['term_id']} | {by[c['term_id']]['term']} | {words[c['action']]} | {c['form'] or c['role']} | {c['basis']} | {c['note']} |" for c in changes], "",
                      "## Evidence for 寂寂", "", f"- Scope: `{SCOPE}`", "- `edition_independently_verified = false`", "- The word stands at four places of the text. Claude read the rendered pages of JSJ-PDF and JSJ-V2. No printed edition was inspected.", "- JSJ-RTF has no pages. Its four places are recorded as `extracted_text_only`.", "- Meaning and metaphor are undecided. The category is `undecided`.", "",
                      "The complete list of active entries is in the report on V1.1 in RUN-C007. It differs only by 寂寂.", ""])
