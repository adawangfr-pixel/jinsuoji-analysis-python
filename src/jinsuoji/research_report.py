"""Statistics and reports for the research phase. Every table names its counting unit and its source population.
Lexical figures are read from the accepted RUN-C008. Everything else counts recorded author decisions, never programme proposals."""
from collections import Counter, defaultdict
import json
from . import annotate, protection, sources, versions, workrun
from .annotations import History
from .tables import current, read

UNIT = "unique textual positions"
ENTRY = "entry-level matches (a position with two entries counts under both)"
POP = "RUN-C008, counted matches, {}"
STATE = ("verified", "provisional")
DEFINITIONS = (
    ("lexical_frequency", ENTRY, "RUN-C008, one row for each unique text and entry", "Matches of listed forms. Not validated. Do not add up the rows"),
    ("review_progress", UNIT, "RUN-C008, counted matches, and places added by hand", "How far the review has come"),
    ("validated_occurrences", ENTRY, "RUN-C008, counted matches of one entry in one unique text", "Your lexical decisions. Only valid_verified is a checked result"),
    ("figurative_statistics", UNIT, "Positions with a recorded decision on literal or figurative use", "Your decisions, verified and provisional apart"),
    ("mechanism_statistics", UNIT, "Positions with a recorded figurative mechanism", "Your decisions, verified and provisional apart"),
    ("semantic_category_statistics", "assignments (one position can have several categories)", "Positions with a recorded semantic category", "A category is no metaphor type"),
    ("cross_version_statistics", "decisions (one position can be compared with several texts)", "Positions with a recorded cross-version decision", "Your decisions. Programme proposals are not counted"),
    ("theoretical_interpretations", "decisions (one position can have several frameworks)", "Positions with a recorded interpretation", "Your wording, listed and counted, not evaluated"),
    ("sample_expressions", "expressions of the validation sample", "35 expressions in 23 passages", "Earlier sample; kept apart from the complete texts"),
    ("unresolved_cases", "open cases", "All records of the project", "List, no statistic"),
    ("source_quality", "recorded problems", "Registered sources", "List, no statistic"),
    ("provenance", "records", "Runs, imports and annotation batches", "List, no statistic"),
    ("audit", "files", "Registered protected files", "Fingerprint check"))


def text_group(version_id):
    return "AT-YN-DOCX" if version_id.startswith("AT-YN-第") else version_id


def lexical_frequency(project):
    keep = ("text_group", "source_ids", "term_id", "term", "language", "searched")
    return [{k: r[k] for k in keep} | dict(all_matches=r["raw_matches"], counted_matches=r["independent_matches"], contained_matches=r["contained_matches"], also_counted_under=r["shared_with"], text_size=r["denominator"], size_unit=r["denominator_unit"], counted_per_10000=r["independent_per_10000"], counting_unit=ENTRY, source_population=f"{versions.SOURCE_RUN}, {r['text_group']}")
            for r in read(project.root / "outputs" / versions.SOURCE_RUN / "term_frequency_by_version.csv")]


def annotation_tables(store):
    """All counts that come from the annotation store."""
    units = [u for u in store.units.values() if u["counting_status"] in ("counted", "added_by_hand")]
    progress, per_term = defaultdict(Counter), defaultdict(Counter)
    terms = {e["term_id"]: e["term"] for e in json.loads((store.project.config / "dictionary_v1_2.json").read_text(encoding="utf-8"))["entries"]}
    for u in units:
        g, st = text_group(u["text_version_id"]), store.status(u["unit_id"])
        progress[g, u["language"], u["unit_kind"] if u["unit_kind"] == "accepted_match" else "added_by_hand"][st] += 1
        lex = store.current(u["unit_id"], "lexical_validation")
        k = "not_reviewed" if not lex else "unresolved" if lex["value"] == annotate.OPEN else f"{lex['value']}_{lex['decision_state']}"
        for t in u["term_ids"].split("; ") if u["term_ids"] != "none" else ():
            per_term[g, t][k] += 1
    status = ("not_reviewed", "unresolved", "provisional", "verified", "rejected_candidate")
    out = {"review_progress": [dict(text_version=k[0], language=k[1], origin=k[2], positions=sum(c.values()), **{s: c[s] for s in status}, counting_unit=UNIT, source_population=POP.format(k[0]) if k[2] == "accepted_match" else f"Places added by hand, {k[0]}") for k, c in sorted(progress.items())]}
    kinds = ("valid_verified", "valid_provisional", "not_valid_verified", "not_valid_provisional", "unresolved", "not_reviewed")
    out["validated_occurrences"] = [dict(text_version=k[0], term_id=k[1], term=terms[k[1]], candidates=sum(c.values()), **{s: c[s] for s in kinds}, counting_unit=ENTRY, source_population=POP.format(k[0])) for k, c in sorted(per_term.items())]

    def table(dimension, label, unit, population, values=None):
        c = Counter()
        for (u, d, slot), e in store.now.items():
            if d == dimension and e["value"] != annotate.WITHDRAWN and store.units[u]["counting_status"] in ("counted", "added_by_hand"):
                c[text_group(store.units[u]["text_version_id"]), slot, e["value"], e["decision_state"]] += 1
        rows = defaultdict(Counter)
        for (g, slot, value, state), n in c.items():
            rows[g, slot, value][annotate.OPEN if value == annotate.OPEN else state] += n
        return [dict(text_version=g, **({label: slot} if label else {}), decision=value, **{s: x[s] for s in (*STATE, annotate.OPEN)}, counting_unit=unit, source_population=f"{population}, {g}") for (g, slot, value), x in sorted(rows.items())]
    d = {n: (u, p) for n, u, p, _ in DEFINITIONS}
    out["figurative_statistics"] = table("literal_figurative", "", *d["figurative_statistics"])
    out["mechanism_statistics"] = table("figurative_mechanism", "", *d["mechanism_statistics"])
    out["semantic_category_statistics"] = table("semantic_category", "category_code", *d["semantic_category_statistics"])
    out["cross_version_statistics"] = table("cross_version", "other_version", *d["cross_version_statistics"])
    c = Counter()
    for (u, dim, slot), e in store.now.items():
        if dim == "theoretical_interpretation" and e["value"] != annotate.WITHDRAWN:
            c[text_group(store.units[u]["text_version_id"]), slot, annotate.OPEN if e["value"] == annotate.OPEN else e["decision_state"]] += 1
    out["theoretical_interpretations"] = [dict(text_version=g, framework=f, state=s, decisions=n, counting_unit=d["theoretical_interpretations"][0], source_population=d["theoretical_interpretations"][1]) for (g, f, s), n in sorted(c.items())]
    return out


def latest_run(project, letter):
    found = sorted((project.root / "outputs").glob(f"RUN-{letter}[0-9][0-9][0-9]"))
    return found[-1] if found else None


def unresolved(project, store):
    """Everything that still needs a decision or evidence, one line per case or per group of equal cases."""
    rows = []

    def add(kind, ident, what, where, n=1):
        rows.append(dict(kind=kind, reference=ident, cases=n, what_is_open=what, where_to_decide=where))
    for (u, d, slot), e in store.now.items():
        if e["value"] == annotate.OPEN:
            add("annotation", u, f"{d}{' ' + slot if slot else ''}: {e['note'] or e['evidence']}", "annotation workbook")
    waiting = Counter(text_group(u["text_version_id"]) for u in store.units.values() if u["counting_status"] == "counted" and store.status(u["unit_id"]) == "not_reviewed")
    for g, n in sorted(waiting.items()):
        add("accepted matches without review", g, "Lexical validation and all later steps", "annotation workbook", n)
    imports = {i["import_id"] for i in read(project.runs / "imports.csv")}
    if "IMP-002" not in imports:
        add("IMP-002", "jinsuoji_revision_workbook_IMP-002.xlsx", "Your answers, date and approval", "revision workbook")
    history = History(project)
    for r in history.metaphor_status():
        if r["result"] != "verified":
            add("sample expression", r["expression_id"], f"{r['expression']} in {r['source_id']}: {r['status']}, {r['result']}", "revision workbook (IMP-002)")
    spans = {r["span_id"]: r for r in current(read(project.track_b / "span_reviews.csv"), "span_review_id")}
    for s in history.spans.values():
        d = spans.get(s["span_id"])
        if not d or d["reviewer_decision"] == "undecided":
            add("figurative span", s["span_id"], f"{s['source_id']}: image as a whole", "outputs/RUN-S006/review/figurative_span_review_workbook.xlsx")
    done = {r["alignment_id"]: r for r in current(read(project.track_b / "alignment_reviews.csv"), "alignment_review_id")}
    for a in read(project.track_b / "alignments.csv"):
        d = done.get(a["alignment_event_id"])
        if a["action"] != "confirm" and (not d or d["reviewer_decision"] == "undecided"):
            add("sample alignment", a["alignment_event_id"], f"{a['source_a']} and {a['source_b']}: {a['alignment_result']}", "outputs/RUN-S006/review/alignment_review_workbook.xlsx")
    for t in read(project.track_b / "claim_tests.csv"):
        if t["status"] == "unresolved":
            add("dissertation claim", t["claim_id"], f"{t['source_id']}: {t['finding']}", "needs a source that is not available")
    for e in read(project.track_a / "example_records.csv"):
        if e["reconstruction_status"] == "unresolved":
            add("dissertation example", e["example_record_id"], "Unresolved in the reconstruction", "Track A; needs an approved addition")
    add("printed edition", "ST-090 寂寂", "Read in the registered PDF files; not checked against a printed edition", "printed source")
    v = latest_run(project, "V")
    if v:
        c = Counter((r["source_id"], r["evidence_grade"]) for r in read(v / "english_sentence_proposals.csv"))
        for (s, g), n in sorted(c.items()):
            if g == "insufficient":
                add("Chinese-English place", s, "No correspondence is claimed for these sentences", "annotation workbook, sheet Cross-version", n)
    return rows


def source_quality(project):
    rows = [dict(source_id=r["source_id"], kind=r["kind"], place=f"after: {r['before'][-12:]}", detail=r["note"], recorded_in="config/known_issues.csv") for r in project.table("known_issues")]
    seen = set()
    for r in project.table("corpus_sources"):
        if r["eligibility"] == "eligible_with_warning" and (r["source_id"], r["reason"]) not in seen:
            seen.add((r["source_id"], r["reason"]))
            rows.append(dict(source_id=r["source_id"], kind="warning for the whole source", place="whole text", detail=r["reason"], recorded_in="config/corpus_sources.csv"))
    rows += [dict(source_id=r["source_id"], kind="damage near a match", place=f"{r['match_id']}, page {r['page_reference']}", detail=r["issue"], recorded_in=f"outputs/{versions.SOURCE_RUN}/source_quality_issues.csv") for r in read(project.root / "outputs" / versions.SOURCE_RUN / "source_quality_issues.csv")]
    return rows


def provenance(project, store):
    rows = [dict(kind="run", record=r["run_id"], date=r["date"], by=f"programme {r['programme_version']}", detail=r["run_type"]) for r in read(project.runs / "runs.csv")]
    for f in sorted((project.root / "outputs").glob("RUN-[VRI][0-9][0-9][0-9]/run_metadata.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        rows.append(dict(kind="run", record=m["run_id"], date=m["date"], by=f"programme {m['programme_version']}", detail={"V": "cross-version comparison", "R": "research report", "I": "IMP-002 check"}[m["run_id"][4]]))
    rows += [dict(kind="workbook import", record=r["import_id"], date=r["submission_date"], by=r["reviewer"], detail=f"{r['events_added']} decisions") for r in read(project.runs / "imports.csv")]
    rows += [dict(kind="annotation batch", record=b["batch_id"], date=b["decided_on"], by=b["reviewer"], detail=f"{b['events_added']} decisions, {b['units_added']} new places") for b in store.batches]
    rows += [dict(kind="author acceptance", record=a["entry_id"], date=a["date"], by=a["decided_by"], detail=f"{a['subject']}: {a['decision']}") for a in read(project.root / "review" / "author_acceptance_log.csv")]
    return rows


def run(project, run_id=None, date=None):
    w = workrun.start(project, "R", "5H", run_id, date)
    store = annotate.Store(project)
    bad = store.audit()
    if bad:
        raise annotate.AnnotationError(f"The annotation store has {len(bad)} problems, first: {bad[0]}. Run `validate`")
    named = {"lexical_frequency": lexical_frequency(project), **annotation_tables(store)}
    named["sample_expressions"] = [dict(r) | dict(counting_unit="expressions of the validation sample", source_population="35 expressions in 23 passages") for r in History(project).verified_counts()]
    named |= {"unresolved_cases": unresolved(project, store), "source_quality": source_quality(project), "provenance": provenance(project, store), "audit": protection.check(project) + [dict(file=f"data/originals/{r['relative_path']}", rule="fixed", result=r["result"]) for r in sources.verify_originals(project)]}
    named["statistic_definitions"] = [dict(table_name=n, counting_unit=u, source_population=p, meaning=m) for n, u, p, m in DEFINITIONS]
    p = named["review_progress"]
    total = {k: sum(r[k] for r in p) for k in ("positions", "not_reviewed", "unresolved", "provisional", "verified", "rejected_candidate")}
    v = latest_run(project, "V")
    text = ["# Research report", "", "The programme counts and lists. It decides nothing about meaning, metaphor or translation. **The linguistic research is complete only when you have made the decisions.**", "",
            "## State of the review", "", workrun.markdown([{k: r[k] for k in ("text_version", "language", "origin", "positions", "not_reviewed", "unresolved", "provisional", "verified", "rejected_candidate")} for r in p]), "", f"Unit: {UNIT}. {total['positions']:,} positions in all; {total['positions'] - total['not_reviewed']:,} have at least one decision. The sum joins several versions and two languages, so it describes the workload and not one work.", "",
            "## Figurative use", "", workrun.markdown(named["figurative_statistics"]) if named["figurative_statistics"] else "No decision is recorded yet.", "", workrun.markdown(named["mechanism_statistics"]) if named["mechanism_statistics"] else "No mechanism is recorded yet.", "",
            "## Semantic categories", "", workrun.markdown(named["semantic_category_statistics"]) if named["semantic_category_statistics"] else "No category is assigned to a place yet. Categories in the dictionary are not counted here.", "",
            "## Cross-version decisions", "", workrun.markdown(named["cross_version_statistics"]) if named["cross_version_statistics"] else "No decision is recorded yet.", "", f"Programme proposals: `{v.name}`." if v else "Programme proposals: run `compare-versions` first.", "",
            "## Validation sample", "", workrun.markdown(named["sample_expressions"]), "", "## Open cases", "", workrun.markdown([dict(kind=k, cases=n) for k, n in _kinds(named["unresolved_cases"])]), "", "Details: `unresolved_cases.csv`.", "",
            "## Integrity", "", workrun.markdown([dict(result=k, files=n) for k, n in Counter(r["result"] for r in named["audit"]).items()]), "", "## What each table counts", "", workrun.markdown(named["statistic_definitions"]), ""]
    return w.finish(named, "research_report.md", text)


def _kinds(rows):
    c = Counter()
    for r in rows:
        c[r["kind"]] += r["cases"]
    return c.items()
