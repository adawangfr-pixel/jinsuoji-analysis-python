"""Import of the two older review workbooks: figurative spans and cross-version alignments (Stage 4.1).
Answers become rows in span_reviews or alignment_reviews. The earlier proposals and decisions stay as they are."""
from openpyxl import load_workbook
from . import __version__, sources
from .review_sheets import CONDITIONS, DECISIONS, FIRST, RESULTS
from .tables import append, current, read
from .workbooks import _date, _text

LAYOUT = {"Spans": ("span_reviews", "span_review_id", "SR", "span_id"), "Alignments": ("alignment_reviews", "alignment_review_id", "AR", "alignment_event_id")}
RECORDED = {"matched": "confirmed_match", "partial": "partial_match", "no_match_in_this_source": "no_match"}


def layout(book):
    return next((s for s in LAYOUT if s in book.sheetnames and "Start here" in book.sheetnames), None)


def next_import_id(imports):
    """IMP-002 stays reserved for the waiting revision workbook."""
    return f"IMP-{max([2] + [int(i['import_id'][4:]) for i in imports]) + 1:03d}"


def import_book(project, path, dry_run=False):
    from .annotation_books import Result
    r = Result(kind="review workbook")
    book, imports, sha = load_workbook(path, data_only=True), read(project.runs / "imports.csv"), sources.fingerprint(path)
    before = next((i for i in imports if i["workbook_sha256"] == sha), None)
    if before:
        r.status = f"already imported as {before['import_id']}"
        return r
    kind = layout(book)
    table, key, prefix, target = LAYOUT[kind]
    head = {_text(a): b for a, b in book["Start here"].iter_rows(min_col=1, max_col=2, values_only=True) if a}
    reviewer, (date, date_kind) = _text(head["Reviewer"]), _date(head["Review date (YYYY-MM-DD)"])
    if _text(head["Approve import (yes or no)"]).lower() != "yes":
        r.status = "refused: not approved for import"
        return r
    if reviewer not in {x["reviewer"] for x in project.table("reviewers")} or not date:
        r.status = "refused: reviewer not registered, or date missing"
        return r
    s = book[kind]
    names = [c.value for c in s[FIRST - 1]]
    stored = read(project.track_b / f"{table}.csv")
    ends = {x["span_id" if kind == "Spans" else "alignment_id"]: x for x in current(stored, key)}
    known = {x["span_id"]: x for x in read(project.track_b / "figurative_spans.csv")} if kind == "Spans" else {x["alignment_event_id"]: x for x in read(project.track_b / "alignments.csv")}
    batch = next_import_id(imports)
    for n, values in enumerate(s.iter_rows(min_row=FIRST, max_col=len(names), values_only=True), FIRST):
        x = dict(zip(names, map(_text, values)))
        d, i = x["reviewer_decision"], x[target]
        if not d:
            if i and (x["evidence"] or x.get("reviewer_reason") or x.get("reviewer_notes")):
                r.problem(kind, n, i, "evidence or a note without a decision")
            continue
        if i not in known or d not in DECISIONS:
            r.problem(kind, n, i, "unknown ID or decision")
            continue
        row = {key: f"{prefix}-{len(stored) + len(r.changes) + 1:04d}", "sequence": int(ends[i]["sequence"]) + 1 if i in ends else 1, "import_id": batch, "reviewer_decision": d, "evidence": x["evidence"], "reviewer": reviewer, "review_date": date, "supersedes": ends[i][key] if i in ends else ""}
        if kind == "Spans":
            text, a, b = x["revised_span_text"], x["revised_start"], x["revised_end"]
            if x["span_text"] != known[i]["span_text"]:
                r.problem(kind, n, i, "a cell for reading was changed")
                continue
            if not x["reviewer_reason"]:
                r.problem(kind, n, i, "the reason is missing")
                continue
            if d == "revise":
                if not a and text and x["passage_text"].count(text) == 1:
                    a = str(x["passage_text"].index(text))
                    b = str(int(a) + len(text))
                if not text or not a.isdigit() or not b.isdigit() or x["passage_text"][int(a):int(b)] != text:
                    r.problem(kind, n, i, "revised text and position do not match the passage")
                    continue
            row |= dict(span_id=i, revised_span_text=text, revised_start=a, revised_end=b, reviewer_reason=x["reviewer_reason"], **{k: x[k] for k in ("figurative_target", "source_image", "figurative_relation", "lexical_items_that_remain_literal")})
        else:
            result = x["revised_alignment_result"] or (RECORDED.get(known[i]["alignment_result"], "") if d == "confirm" else "undecided" if d == "undecided" else "")
            if result not in RESULTS or x["revised_source_condition"] not in CONDITIONS or not (x["evidence"] or x["reviewer_notes"]):
                r.problem(kind, n, i, "result, source condition, or evidence and note are missing")
                continue
            if d == "confirm" and result != RECORDED.get(known[i]["alignment_result"]):
                r.problem(kind, n, i, "confirm does not fit a different result; choose revise")
                continue
            row |= dict(alignment_id=i, alignment_result=result, source_condition=x["revised_source_condition"], reviewer_notes=x["reviewer_notes"])
        r.changes.append(row)
    if not r.changes:
        r.status = "no new decisions"
    elif dry_run:
        r.status = "dry run: nothing written"
    else:
        append(project.runs / "imports.csv", [dict(import_id=batch, workbook_name=path.name, workbook_sha256=sha, reviewer=reviewer, submission_date=date, date_cell=date_kind, submission_note=f"{kind} review workbook", events_added=len(r.changes), rows_with_problems=len(r.problems), importer_version=__version__)])
        append(project.track_b / f"{table}.csv", r.changes)
        r.status = f"imported as {batch}"
    return r
