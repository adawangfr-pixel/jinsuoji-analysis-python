"""Module 9. Figurative spans: whole phrases or passages that work as one image.
Kept apart from single expressions, so a word can be literal while the span around it is figurative."""
from .tables import read, current

TARGET_TYPES = {"expression", "phrase", "passage"}
STATUSES = {"figurative", "not_figurative", "undecided"}


def validate(spans, passages, expressions):
    """Problems in the span table: wrong offsets, unknown links, unknown types."""
    text = {p["passage_id"]: p for p in passages}
    exp = {e["expression_id"]: e for e in expressions}
    bad = []
    for s in spans:
        p, a, b = text.get(s["passage_id"]), int(s["start_in_passage"]), int(s["end_in_passage"])
        if s["target_type"] not in TARGET_TYPES:
            bad.append(f"{s['span_id']}: target type {s['target_type']}")
        if not p or p["normalised_text"][a:b] != s["span_text"] or p["source_id"] != s["source_id"]:
            bad.append(f"{s['span_id']}: text and position disagree")
        for i in filter(None, s["related_expression_ids"].split("; ")):
            e = exp.get(i)
            if not e or e["passage_id"] != s["passage_id"] or int(e["start_in_passage"]) < a or int(e["end_in_passage"]) > b:
                bad.append(f"{s['span_id']}: {i} is not inside the span")
    return bad


def decide(history, span_id, status, verification, reviewer, date, reason, evidence_ids=""):
    """Record one human decision about a span as a new event. Expression decisions are not touched."""
    if status not in STATUSES or not reviewer or not date or not reason:
        raise ValueError("A span decision needs a valid status, reviewer, date and reason")
    if status == "undecided" and verification != "unverified":
        raise ValueError("Undecided must be unverified")
    cur = next(c for c in history.current("span") if c["span_id"] == span_id)
    event = dict(span_decision_id=history.next_id("span"), track="B", span_id=span_id, sequence=str(int(cur["sequence"]) + 1), status=status, verification=verification,
                 decided_by=reviewer, decided_on=date, reason=reason, supersedes=cur["span_decision_id"])
    history.append("span", [event], {event["span_decision_id"]: evidence_ids})
    return event


def report(history, expression_status):
    """Span status beside the status of the words inside it. The two are never merged."""
    now = {c["span_id"]: c for c in history.current("span")}
    word = {e["expression_id"]: e for e in expression_status}
    rows = []
    for s in history.spans.values():
        d = now[s["span_id"]]
        inside = [word[i] for i in filter(None, s["related_expression_ids"].split("; "))]
        rows.append({k: s[k] for k in ("span_id", "track", "passage_id", "source_id", "target_type", "span_text", "char_start", "char_end", "figure_type", "figure_marker", "related_expression_ids")}
                    | dict(annotation_status=d["status"], verification=d["verification"], reviewer=d["decided_by"], words_inside="; ".join(f"{w['expression']}: {w['status']} ({w['result']})" for w in inside) or "none",
                           evidence=s["evidence"], notes=s["notes"]))
    return rows
