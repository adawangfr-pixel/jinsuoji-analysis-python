"""Module 7. Differences between copies and versions. Describes text; never names a translation strategy or an intention."""
from difflib import SequenceMatcher
import unicodedata
from .normalise import comparable
from .sources import text_fingerprint

REVIEW = "needs human review"


def analytical_fingerprints(extractions):
    out = {}
    for rel, x in extractions.items():
        a, b = x.bounds
        out[rel] = text_fingerprint(comparable(x.normal.text[a:b]))
    return out


def _punctuation(s):
    return bool(s) and all(unicodedata.category(c)[0] in "PSZ" for c in s)


def classify(a, b, fold, ratio):
    """Neutral label for one difference between text a and text b."""
    if (not a or _punctuation(a)) and (not b or _punctuation(b)):
        return "punctuation"
    if fold(a) == fold(b):
        return "orthographic_variant"
    if not a:
        return "only_in_b"
    if not b:
        return "only_in_a"
    if len(b) >= ratio * len(a) and len(b) - len(a) > 3:
        return "longer_in_b"
    if len(a) >= ratio * len(b) and len(a) - len(b) > 3:
        return "longer_in_a"
    return "wording"


def characters(pa, pb, fold, ratio, issues=()):
    """Character differences between two passages in the same language."""
    if pa["language"] != pb["language"]:
        raise ValueError("Character comparison needs one language; use the alignment table for translations")
    a, b = pa["normalised_text"], pb["normalised_text"]
    gap = any("known_issue" in p["extraction_status"] for p in (pa, pb))
    rows = []
    for op, i, j, k, l in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        kind = classify(a[i:j], b[k:l], fold, ratio)
        rows.append(dict(source_a=pa["source_id"], passage_a=pa["passage_id"], source_b=pb["source_id"], passage_b=pb["passage_id"], difference=kind,
                         text_a=a[i:j], text_b=b[k:l], context=a[max(0, i - 6):i] + "[…]" + a[j:j + 6], char_start_a=pa["char_start"] + i, char_start_b=pb["char_start"] + k,
                         source_condition="known gap or garbling nearby" if gap else "no known problem",
                         review="descriptive only" if kind in ("punctuation", "orthographic_variant") else REVIEW))
    return rows


def pair_summary(pa, pb, diffs):
    m = SequenceMatcher(None, pa["normalised_text"], pb["normalised_text"], autojunk=False)
    return dict(source_a=pa["source_id"], passage_a=pa["passage_id"], source_b=pb["source_id"], passage_b=pb["passage_id"], identical="yes" if not diffs else "no",
                similarity=round(m.ratio(), 3), differences=len(diffs), needing_review=sum(d["review"] == REVIEW for d in diffs))


CANDIDATE = {"candidate_addition", "candidate_omission", "no_match_in_this_source", "partial", "not_comparable"}


def alignment_report(alignments, passages):
    """Cross-version alignments with sizes in their own units. Unconfirmed rows stay marked as proposals."""
    text = {p["passage_id"]: p for p in passages}
    rows = []
    for a in alignments:
        pa, pb = text[a["passage_a"]], text.get(a["passage_b"])
        rows.append({k: a[k] for k in ("alignment_event_id", "track", "source_a", "passage_a", "source_b", "passage_b", "alignment_result", "source_condition")}
                    | dict(length_a=len(pa["normalised_text"]), length_b=len(pb["normalised_text"]) if pb else "", languages=f"{pa['language']} / {pb['language'] if pb else 'none'}",
                           status="confirmed" if a["action"] == "confirm" else "proposal, not confirmed",
                           unresolved="yes" if a["action"] != "confirm" or a["alignment_result"] in CANDIDATE or a["source_condition"] != "no_problem_seen" else "no", note=a["note"]))
    return rows
