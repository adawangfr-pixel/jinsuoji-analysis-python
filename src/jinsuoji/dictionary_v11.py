"""Dictionary V1.1: Dictionary V1 plus the author's later decisions, applied one by one from a list.
Version 1.0 stays as it is. Every entry keeps its earlier state in `history`."""
import copy
import json
import re
from collections import Counter
from openpyxl import load_workbook
from . import dictionary_v1 as v1
from .sources import fingerprint
from .tables import read

VERSION = "1.1"
FILES = ("stage5D_first_pass_review_proposals.xlsx", "author_decisions_rule_questions_2026-12-27.md", "dictionary_v1_1_changes.csv", "excluded_places_v1_1.csv", "sense_notes_v1_1.csv")
CHANGES = FILES[2]
PENDING = "Pending by decision of the author (RQ-06.10). Both PDF files show 寂寂 at all four places. They are typeset and not scanned, so no recognition step is involved. No printed source page is available"
# New entries: what is taken over from which older entry
NEW = {"NC-008": dict(parent="ST-038", evidence_class="quoted_not_analysed", note="Quoted in Example 5. Replaces the search form that stood under ST-038"),
       "NC-009": dict(parent="ST-162", evidence_class="quoted_not_analysed", note="Quoted in Example 18; the comment on p. 38 names 小姐 only. The possible category is taken over from ST-162. The ID was given by Claude")}


def _form(text, role):
    return dict(form=text, role=role, respect_capitals=False, only_in_sources=[], needed_in_sentence="")


def build(project):
    folder = project.root / "review" / "stage5D"
    d = copy.deepcopy(v1.build(project))
    before = json.loads((project.config / "dictionary_v1.json").read_text(encoding="utf-8"))
    rows = {r["term_id"]: r for r in v1._sheet(load_workbook(folder / FILES[0], data_only=True), "Terms", 3)}
    by, changes = {e["term_id"]: e for e in d["entries"]}, read(folder / "dictionary_v1_1_changes.csv")
    for e in d["entries"]:
        e["history"] = [dict(version="1.0", author_decision=e["author_decision"], status=e["status"], evidence_class=e["evidence_class"], search_forms=[f["form"] for f in e["search_forms"]])]
        r = rows[e["term_id"]]
        e |= dict(author_decision=r["author_decision"], author_revision=r["author_revision"] or "", author_note=r["author_note"] or "", changes=[])
    for c in changes:
        i, a = c["term_id"], c["action"]
        if a == "new_entry":
            p, n = by[NEW[i]["parent"]], NEW[i]
            by[i] = {k: copy.deepcopy(p[k]) for k in p} | dict(term_id=i, term=c["form"], status="active", evidence_class=n["evidence_class"], evidence_class_in_workbook=n["evidence_class"], evidence_class_before="new entry", search_form_evidence=n["evidence_class"], category_code_before="new entry", keyword_status="new_candidate", lexicon_id="none", author_decision="approve", author_revision="", author_note=c["basis"], audit_status="not_audited", active_in_workbook="yes",
                                                                       approved_scope=f"Exact form {c['form']}", approved_variants_and_overlap="None", search_forms=[_form(c["form"], c["role"])], compounds_not_counted=[], note=n["note"], history=[], changes=[])
            d["entries"].append(by[i])
        e = by[i]
        if a == "set_status":
            e["status"], e["note"] = c["role"], PENDING if c["role"] == "held_for_review" else c["note"]
        elif a == "add_form":
            e["search_forms"].append(_form(c["form"], c["role"]))
        elif a == "remove_form":
            e["search_forms"] = [f for f in e["search_forms"] if f["form"] != c["form"]]
        elif a == "add_compound":
            e["compounds_not_counted"].append(dict(compound=c["form"], reason="a longer word outside the closed list"))
        e["changes"].append({k: c[k] for k in ("change_id", "action", "form", "basis", "note")})
    for e in d["entries"]:
        if e["status"] != "active":
            e["search_forms"], e["compounds_not_counted"], e["matching_rules"], e["reporting_group"] = [], [], [], "not_searched"
        else:
            e["matching_rules"] = v1._rules(e, e["search_forms"])
            e["reporting_group"] = v1.group(e)
    return d | dict(dictionary="Dictionary V1.1", version=VERSION, based_on=dict(version=before["version"], sha256=fingerprint(project.config / "dictionary_v1.json")), sources=d["sources"] | {n: fingerprint(folder / n) for n in FILES}, excluded_places=read(folder / "excluded_places_v1_1.csv"))


def problems(project, d):
    """Everything that would forbid a run."""
    folder, bad = project.root / "review" / "stage5D", []
    old = json.loads((project.config / "dictionary_v1.json").read_text(encoding="utf-8"))
    ids, changes = [e["term_id"] for e in d["entries"]], read(folder / "dictionary_v1_1_changes.csv")
    if ids != [f"ST-{n:03d}" for n in range(1, 167)] + list(NEW):
        bad.append("Term IDs are missing, repeated or out of order")
    wb = load_workbook(folder / FILES[0], data_only=True)
    decided = (folder / FILES[1]).read_text(encoding="utf-8") + " ".join(str(c.value) for s in ("V1.1 Change Log", "V1.1 Activation") for row in wb[s].iter_rows() for c in row if c.value)
    rows, active = {r["term_id"]: r for r in v1._sheet(wb, "Terms", 3)}, [e for e in d["entries"] if e["status"] == "active"]
    for c in changes:
        if c["action"] in ("add_form", "new_entry") and v1._words(c["form"]) not in v1._words(decided):
            bad.append(f"{c['change_id']}: {c['form']} does not stand in the author's decisions")
        if c["action"] == "add_compound" and "applied by Claude" not in c["basis"]:
            bad.append(f"{c['change_id']}: a compound the author did not name must say who applied the rule")
    touched = {c["term_id"] for c in changes}
    for e, o in zip(d["entries"], old["entries"]):
        if (e["term_id"], e["term"], e["language"]) != (o["term_id"], o["term"], o["language"]):
            bad.append(f"{e['term_id']}: ID, term or language changed")
        if e["term_id"] not in touched and any(e[k] != o[k] for k in ("status", "search_forms", "compounds_not_counted", "author_decision", "evidence_class", "category_code")):
            bad.append(f"{e['term_id']}: differs from version 1.0 without an entry in the list of changes")
        decision = rows[e["term_id"]]["author_decision"]
        if (decision == "reject") != (e["status"] == "excluded_rejected"):
            bad.append(f"{e['term_id']}: the workbook says {decision}, the status is {e['status']}")
    for e in active:
        if not e["search_forms"]:
            bad.append(f"{e['term_id']}: active without a search form")
        if e["author_decision"] not in ("approve", "revise"):
            bad.append(f"{e['term_id']}: active without approval")
        forms = [f["form"] for f in e["search_forms"]]
        if len(forms) != len(set(forms)):
            bad.append(f"{e['term_id']}: a form is listed twice")
        for f in forms:
            if e["language"] == "zh" and (f in "更滴啃嫌打" or f == "三更"):
                bad.append(f"{e['term_id']}: {f} may not be searched alone")
    return bad


def counts(d):
    e = [x for x in d["entries"] if x["term_id"].startswith("ST")]
    dec, st = Counter(x["author_decision"] for x in e), Counter(x["status"] for x in e)
    new = [x for x in d["entries"] if x["term_id"].startswith("NC")]
    return [("Original entries", len(e), "ST-001 to ST-166, each once"), ("Approved", dec["approve"], "Decision approve"), ("Revised", dec["revise"], "Decision revise"), ("Rejected", dec["reject"], "Decision reject; excluded"), ("Active original entries", st["active"], "Searched"), ("New active entries", len(new), "NC-008 twinkled and NC-009 姑娘"),
            ("All active entries", st["active"] + len(new), "Searched in RUN-C007"), ("Legacy entries", sum(x["keyword_status"] == "legacy_track_b" for x in e), "Active, reported separately"), ("Title register", st["title_register"], "Not searched"), ("Name register", st["name_register"], "Not searched"), ("Pending", st["held_for_review"], "寂寂 (ST-090). Not searched"), ("New proposals", len(d["new_candidate_proposals"]), "NC-001 to NC-007. Inactive")]


def report(project, d, bad):
    changes = read(project.root / "review" / "stage5D" / "dictionary_v1_1_changes.csv")
    by, words = {e["term_id"]: e for e in d["entries"]}, dict(set_status="Status", add_form="Form added", remove_form="Form removed", add_compound="Compound set apart", new_entry="New entry", exclude_places="Places excluded", no_change="No change to the search")
    L = ["# Dictionary V1.1: validation report", "", f"- Approved by the author on {d['approved_on']}; based on version {d['based_on']['version']}, which is unchanged", *[f"- `{n}`: SHA-256 `{h[:16]}`" for n, h in d["sources"].items()], f"- Result: {'passed, no obstacle to a run' if not bad else 'NOT PASSED'}", *[f"  - {b}" for b in bad], "",
         "## Counts", "", "| Item | Entries | Meaning |", "| --- | --- | --- |", *[f"| {a} | {n} | {m} |" for a, n, m in counts(d)], "", "Approved, revised and rejected add up to 166. So do active original entries, rejected, both registers and pending.", "",
         "## Checks", "", "- Every original ID stands once, with its original term and language.", "- An entry differs from version 1.0 only if the list of changes says so.", "- Every active entry has a search form and an approval.", "- Every new form stands literally in your decisions.", "- 更, 三更, 滴, 啃, 嫌 and 打 are never searched alone.", "- Each entry keeps its earlier decision, status and forms in `history`.", "",
         "## Changes", "", "| Change | Entry | Term | Kind | Form or status | Basis | Note |", "| --- | --- | --- | --- | --- | --- | --- |", *[f"| {c['change_id']} | {c['term_id']} | {by[c['term_id']]['term']} | {words[c['action']]} | {c['form'] or c['role']} | {c['basis']} | {c['note'] or 'none'} |" for c in changes], "",
         "## Points to know", "", "- **恨不得** is not named in your decisions. You asked that 恨 is not searched inside arbitrary longer words. Claude applied this to 恨不得: it stays in the list as `contained` and is not counted. 恨死 is still counted as 恨.", "- **姑娘** needed an entry of its own, because it may no longer count for 小姐. Its ID, NC-009, was given by Claude.", "- **twinkled** is a new entry (NC-008), and sparkle is rejected, as in your workbook.", "- **glasses** is still searched. The three places that mean spectacles are taken out one by one and listed in `excluded_matches.csv`.", f"- **寂寂:** {PENDING}.", "",
         "## Active entries", "", "| Entry | Term | Search forms | Set apart | Group | Possible category |", "| --- | --- | --- | --- | --- | --- |", *[f"| {e['term_id']} | {e['term']} | {', '.join(f['form'] + ('' if f['role'] == 'approved_form' else ' (' + f['role'].split('_')[1 if f['role'] == 'approved_addition' else 0] + ')') for f in e['search_forms'])} | {', '.join(c['compound'] for c in e['compounds_not_counted']) or 'none'} | {e['reporting_group']} | {e['category_code']} |" for e in d["entries"] if e["status"] == "active"], ""]
    return "\n".join(L)


dump = v1.dump
