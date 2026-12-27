"""Stage 5D, part 1. Dictionary V1: the author's decision workbook plus the closed list of search forms.
Nothing is guessed: a form that does not stand in the approved text of its entry is refused."""
import json
import re
from collections import Counter
from openpyxl import load_workbook
from .sources import fingerprint
from .tables import read

VERSION = "1.0"
WORKBOOK = "search_dictionary_corrected_decision_V1.xlsx"
AUDIT = "search_dictionary_second_round_audit.xlsx"
STATUSES = ("active", "excluded_rejected", "title_register", "name_register", "held_for_review")
KEYWORD_GROUPS = ("GLASS", "SMILE")            # old keyword groups of Stage 4, not among the 12 categories
# Rows of the workbook that contradict a rule or case approved in the same workbook. The entry stays inactive.
HELD = {i: "The row says approve and active, but the audit supports the rejection of this word and gives the search scope None. There is no rule to run" for i in ("ST-049", "ST-050")}
HELD |= {i: "The row keeps the word as a candidate, but the approved case U-03 and rule R-15 exclude it: only the dissertation's own prose uses it" for i in ("ST-094", "ST-095", "ST-107", "ST-108")}
NOTES = {"ST-038": "The search form is twinkled. sparkle is kept as the original term and not searched. The class direct_lexical_evidence was given to sparkle; twinkled is only quoted (Example 5)",
         "ST-064": "Rejected as the workbook says. The audit had suggested revise with three forms",
         "ST-083": "The row still has direct_lexical_evidence. The approved case U-06 changes it to quoted_not_analysed, which is used here",
         "ST-055": "滴 as a verb of dripping cannot be recognised by a string rule. Only 一滴 is searched",
         "ST-057": "啃 alone is not searched, because a single character needs a closed list",
         "ST-106": "嫌 as a word of its own is not searched: the list of compounds to exclude is not closed (嫌疑 \"and similar\")",
         "ST-142": "The phrase three matchmakers and six gifts is the inactive proposal NC-002. It is not searched",
         "ST-166": "Rule R-16 lists this entry among the names, but the row keeps it as a lexical candidate and the Name Register does not have it. The row is followed; it is searched in the Yuannü files only"}
PASSAGE_CASES = {i: c for c, ids in {"U-11": (76, 77), "U-13": range(143, 149)}.items() for i in (f"ST-{n:03d}" for n in ids)}


def _sheet(wb, name, head=1):
    s = wb[name]
    cols = [c.value for c in s[head]]
    return [dict(zip(cols, (c.value for c in r))) for r in s.iter_rows(min_row=head + 1) if r[0].value]


def _words(text):
    return re.sub(r"[-\s]+", " ", text.replace("’", "'")).lower()


def group(entry):
    """How a match is reported (R-13). The groups do not overlap, so they can be added up."""
    if entry["keyword_status"] == "legacy_track_b":
        return "legacy_keyword"
    if entry["search_form_evidence"] in ("direct_lexical_evidence", "indirect_conceptual_evidence"):
        return "dissertation_derived"
    return "quoted_only" if entry["search_form_evidence"] == "quoted_not_analysed" else "new_candidate"


def build(project):
    """Read the workbook and return Dictionary V1 as plain data."""
    folder = project.root / "review" / "stage5D"
    wb = load_workbook(folder / WORKBOOK, data_only=True)
    terms, audit = _sheet(wb, "Terms", 3), {r["term_id"]: r for r in _sheet(wb, "Audit Trail")}
    titles, names = ({r["term_id"] for r in _sheet(wb, s)} for s in ("Title Register", "Name Register"))
    labels = {c["category_code"]: c["label"] for c in project.table("categories")}
    original = {r["term_id"]: r for r in read(project.root / "outputs" / "RUN-C005" / "search_dictionary_for_decision.csv")}
    forms, compounds = {}, {}
    for r in read(folder / "search_forms_v1.csv"):
        forms.setdefault(r["term_id"], []).append(dict(form=r["form"], role=r["role"], respect_capitals=r["respect_capitals"] == "yes", only_in_sources=r["only_in_sources"].split("; ") if r["only_in_sources"] else [], needed_in_sentence=r["needed_in_sentence"]))
    for r in read(folder / "search_compounds_v1.csv"):
        compounds.setdefault(r["term_id"], []).append(dict(compound=r["compound"], reason=r["reason"]))
    entries = []
    for t in terms:
        i, a = t["term_id"], audit[t["term_id"]]
        rejected = t["author_decision"] == "reject"
        status = "excluded_rejected" if rejected else "title_register" if i in titles else "name_register" if i in names else "held_for_review" if i in HELD else "active"
        cls = "quoted_not_analysed" if i == "ST-083" else t["evidence_class"]
        level = "keyword_group" if t["category_code"] in KEYWORD_GROUPS else "passage_level_only" if a["category_status"] == "passage_level_only" or i in PASSAGE_CASES else "possible_category"
        e = dict(term_id=i, term=t["term"], language=t["language"], status=status, category_code=t["category_code"], category_label=labels.get(t["category_code"], t["category"]), category_code_before=original[i]["category_code"], category_level=level,
                 evidence_class=cls, evidence_class_in_workbook=t["evidence_class"], evidence_class_before=original[i]["evidence_class"], search_form_evidence="quoted_not_analysed" if i == "ST-038" else cls, keyword_status=t["keyword_status"], lexicon_id=original[i]["lexicon_id"],
                 dissertation_page=str(t["dissertation_page"]), examples=str(t["examples"]), author_decision=t["author_decision"], author_revision=t["author_revision"] or "", author_note=t["author_note"] or "", audit_status=a["audit_status"], active_in_workbook=a["active_in_main_5D_dictionary"],
                 approved_scope=a["search_scope"], approved_variants_and_overlap=a["variants_and_overlap"], false_positive_risk=a["false_positive_risk"], matching_rules=_rules(t, forms.get(i, [])) if status == "active" else [],
                 search_forms=forms.get(i, []) if status == "active" else [], compounds_not_counted=compounds.get(i, []) if status == "active" else [], note="; ".join(filter(None, [HELD.get(i), NOTES.get(i)])))
        e["reporting_group"] = group(e) if status == "active" else "not_searched"
        entries.append(e)
    return dict(dictionary="Dictionary V1", version=VERSION, approved_by="Ada Wang", approved_on="2026-12-27", purpose="Lexical search. A match is a raw_match and never a metaphor, a category decision or a translation strategy",
                sources={n: fingerprint(folder / n) for n in (WORKBOOK, AUDIT, "search_forms_v1.csv", "search_compounds_v1.csv")}, rules=[{k: r[k] for k in ("rule_id", "topic", "rule", "author_decision", "author_note")} for r in _sheet(wb, "Rule Decisions")],
                normalisation=dict(approved_name_rules=["SV-01"] + [f"SV-{n:02d}" for n in range(3, 10)], character_variants="config/variants_zh.csv", apostrophes="’ and ' count as one"),
                entries=entries, new_candidate_proposals=[r | dict(active=False) for r in _sheet(wb, "New Candidate Proposals")])


def _rules(t, forms):
    out = ["R-01"] if t["language"] == "zh" else ["R-03", "R-04"]
    if t["language"] == "zh" and len(t["term"]) == 1:
        out.append("R-02")
    if t["language"] == "en" and any(re.search(r"[ -]", f["form"]) for f in forms):
        out.append("R-05")
    return out + ["R-07", "R-08"]


def problems(project, d):
    """Everything that would forbid a run."""
    bad, ids = [], [e["term_id"] for e in d["entries"]]
    if ids != [f"ST-{n:03d}" for n in range(1, 167)]:
        bad.append(f"Term IDs are missing, repeated or out of order: {[i for i, n in Counter(ids).items() if n > 1]}")
    original = {r["term_id"]: r for r in read(project.root / "outputs" / "RUN-C005" / "search_dictionary_for_decision.csv")}
    listed = {r["term_id"] for n in ("search_forms_v1.csv", "search_compounds_v1.csv") for r in read(project.root / "review" / "stage5D" / n)}
    if listed - {e["term_id"] for e in d["entries"] if e["status"] == "active"}:
        bad.append(f"Search forms for entries that are not active: {sorted(listed - {e['term_id'] for e in d['entries'] if e['status'] == 'active'})}")
    text = {e["term_id"]: " ".join([e["term"], e["approved_scope"], e["approved_variants_and_overlap"], e["author_revision"], e["author_note"]]) for e in d["entries"]}
    for e in d["entries"]:
        i = e["term_id"]
        if (e["term"], e["language"]) != (original[i]["term"], original[i]["language"]):
            bad.append(f"{i}: term or language differs from the delivered dictionary")
        if e["status"] != "active":
            continue
        if not e["search_forms"]:
            bad.append(f"{i}: active without a search form")
        if e["active_in_workbook"] != "yes" or e["author_decision"] not in ("approve", "revise"):
            bad.append(f"{i}: active without approval")
        same = re.match(r"Same matches as (ST-\d{3})", e["approved_scope"])        # the scope refers to another entry
        approved = _words(text[i] + (" " + text[same.group(1)] if same else ""))
        for f in [f["form"] for f in e["search_forms"]] + [c["compound"] for c in e["compounds_not_counted"]]:
            if not (f in approved if e["language"] == "zh" else all(re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", approved) for w in _words(f).split())):
                bad.append(f"{i}: {f} does not stand in the approved text")
            if e["language"] == "zh" and len(f) == 1 and f in "更滴啃嫌打":
                bad.append(f"{i}: {f} may not be searched alone")
    return bad


def counts(d):
    e = d["entries"]
    dec, st = Counter(x["author_decision"] for x in e), Counter(x["status"] for x in e)
    legacy = [x for x in e if x["keyword_status"] == "legacy_track_b"]
    return [("Total original entries", len(e), "ST-001 to ST-166, each once"), ("Approved entries", dec["approve"], "author_decision = approve"), ("Revised entries", dec["revise"], "author_decision = revise"), ("Rejected entries", dec["reject"], "author_decision = reject"),
            ("Active main-dictionary entries", st["active"], "Searched in this run"), ("Legacy entries", len(legacy), "keyword_status = legacy_track_b; all active, reported separately"), ("Title-register entries", st["title_register"], "Not searched"), ("Name-register entries", st["name_register"], "Not searched"),
            ("Excluded entries", st["excluded_rejected"], "The rejected entries; three of them because the evidence is unavailable (ST-084, 129, 130)"), ("Entries requiring further review", st["held_for_review"], "Inactive until the author settles a contradiction in the workbook"), ("New candidate proposals", len(d["new_candidate_proposals"]), "Separate and inactive; not part of the 166")]


def report(project, d, bad):
    """The validation report as Markdown."""
    e = d["entries"]
    names = lambda s: ", ".join(f"{x['term']} ({x['term_id']})" for x in e if x["status"] == s)
    L = ["# Dictionary V1: validation report", "", f"- Version: {d['version']}, approved by the author on {d['approved_on']}", *[f"- `{n}`: SHA-256 `{h[:16]}`" for n, h in d["sources"].items()], f"- Result: {'passed, no obstacle to a run' if not bad else 'NOT PASSED'}", *[f"  - {b}" for b in bad], "", "## Counts", "", "| Item | Entries | Meaning |", "| --- | --- | --- |", *[f"| {a} | {n} | {m} |" for a, n, m in counts(d)], "",
         "Approved, revised and rejected add up to 166. So do active, title register, name register, excluded and further review.", "", "## Checks", "", "- Every term ID stands exactly once, with its original term and language.", "- Every active entry has at least one search form.", "- Every search form stands literally in the approved text of its entry. The programme refuses all others.", "- 更, 滴, 啃, 嫌 and 打 are never searched alone.", "- A category is stored as information and never used as a search rule.", "",
         "## Entries requiring further review", "", "| Entry | Term | Reason |", "| --- | --- | --- |", *[f"| {x['term_id']} | {x['term']} | {HELD[x['term_id']]}. |" for x in e if x["status"] == "held_for_review"], "", "## Other points where the workbook is not uniform", "", "| Entry | Term | What was done |", "| --- | --- | --- |", *[f"| {i} | {next(x['term'] for x in e if x['term_id'] == i)} | {n}. |" for i, n in NOTES.items()],
         "| ST-027, 028, 096 to 098 | 车窗, front window, 笑道, smiled, smiling | GLASS and SMILE are old keyword groups and not among the 12 categories. They are stored as `keyword_group`; the 12 categories are unchanged. |", "", "## Registers and exclusions", "", f"- **Title register:** {names('title_register')}", f"- **Name register:** {names('name_register')}", f"- **Excluded:** {names('excluded_rejected')}", f"- **New proposals, inactive:** {', '.join(r['form'] for r in d['new_candidate_proposals'])}", "", "## Active entries", "", "| Entry | Term | Search forms | Additions | Listed separately | Group | Possible category |", "| --- | --- | --- | --- | --- | --- | --- |"]
    role = lambda x, r: ", ".join(f["form"] for f in x["search_forms"] if f["role"] == r) or "none"
    L += [f"| {x['term_id']} | {x['term']} | {role(x, 'approved_form')} | {role(x, 'approved_addition')} | {role(x, 'separate_form')} | {x['reporting_group']} | {x['category_code']}{'' if x['category_level'] == 'possible_category' else ' (' + x['category_level'] + ')'} |" for x in e if x["status"] == "active"]
    return "\n".join(L + [""])


def dump(d):
    return json.dumps(d, ensure_ascii=False, indent=1) + "\n"
