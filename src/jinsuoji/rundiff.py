"""Stage 5D after the first run: details the author asked for, and the comparison of two runs place by place."""
import json
import re
from collections import Counter
from .tables import read

DAMAGE = re.compile(r"[\ue000-\uf8ff\ufffd□*]")
PHRASE = re.compile(r"(微微一|扑嗤一|嗤的一|格的一|勉强一|冷|微|一)$")          # what may stand before 笑道; describes the match, never decides it
SMILE = ("ST-097", "ST-098")
NO_EFFECT = ("RQ-01, 笑道: already found after 冷笑 and 一笑. The complete phrase is now recorded.", "RQ-02, smiled and smiling: all places stay. Places with and without \"said\" are now told apart.", "RQ-04, 规矩: all places stay. A possible sense is recorded as a proposal.", "RQ-06.7 and RQ-06.8, 窗户 and 玻璃窗: already found.", "RQ-07, damaged text: the match stays, and the damage is recorded in `source_quality_issues.csv`.")


def load(project, run_id):
    folder = project.root / "outputs" / run_id
    meta = json.loads((folder / "run_metadata.json").read_text(encoding="utf-8"))
    earlier = meta.get("previous_run", "none")
    ids = known_ids(load(project, earlier)) if earlier != "none" else {}
    matches = read(folder / "raw_matches.csv")
    return dict(run_id=run_id, version=meta["dictionary"]["version"], matches=matches, ids=ids | {place(m): m["match_id"] for m in matches})


def changes(project, name):
    return read(project.root / "review" / "stage5D" / name)


def place(m):
    return m["source_id"], m["sentence_id"], int(m["start_offset"]), int(m["end_offset"])


def known_ids(old):
    """Match IDs of the earlier run and of the runs before it. A place that comes back gets its old ID."""
    return old["ids"]


def ids(m):
    return tuple([m["term_id"]] + ([] if m["shared_with_term_ids"] == "none" else m["shared_with_term_ids"].split("; ")))


def details(project, matches, sentences, excluded):
    """Complete phrase, construction, possible sense and damaged text. Formal facts or marked proposals, never an interpretation."""
    sense = {(r["source_id"], r["sentence_id"], int(r["start_offset"])): r for r in read(project.root / "review" / "stage5D" / "sense_notes_v1_1.csv")}
    rows, damage = [], []
    for m in matches:
        r = sentences[m["sentence_id"]]
        text, a = r["normalised_text"], m["start_offset"] - int(r["start_offset"])
        b = a + len(m["surface_form"])
        note, phrase, kind = sense.pop(place(m)[:3], None), m["surface_form"], "not_applicable"
        if m["term_id"] == "ST-096":
            kind, before = "speech_reporting_verb", PHRASE.search(text[:a])
            phrase = (before.group(1) if before else "") + phrase
        elif m["term_id"] in SMILE:
            kind = "saying_verb_in_sentence" if re.search(r"\bsaid\b", text) else "smile_only"
        if phrase != m["surface_form"] or kind != "not_applicable" or note:
            rows.append(dict(match_id=m["match_id"], source_id=m["source_id"], term_id=m["term_id"], surface_form=m["surface_form"], complete_phrase=phrase, construction=kind, possible_sense=note["possible_sense"] if note else "none", possible_sense_status=note["status"] if note else "none"))
        bad = [i for i, c in enumerate(text) if DAMAGE.match(c)]
        if bad:
            damage.append(dict(match_id=m["match_id"], source_id=m["source_id"], sentence_id=m["sentence_id"], surface_form=m["surface_form"], match_readable="yes" if not any(a <= i < b for i in bad) else "no", damage_signs=len(bad), first_damage_after_match=min((i - b for i in bad if i >= b), default="none after the match"), page_reference=m["page_reference"], issue="The sentence holds signs of damaged or missing characters. Garbled ordinary characters are not counted, so the damage can be larger", action="recorded; the text was not changed or completed"))
    if sense:
        raise ValueError(f"Sense notes without a match: {list(sense)[:3]}")
    gone = [{k: r[k] for k in ("source_id", "sentence_id", "start_offset", "term_id", "surface_form", "reason", "basis", "read_by")} | r.get("found", dict(context_before="", context_after="")) for r in excluded.values()]
    return {"match_details": rows, "source_quality_issues": damage, "excluded_matches": gone}


def compare(old, matches, d, excluded, listed):
    """Every place of either run. A place is source, sentence and exact position."""
    before, now = {place(m): m for m in old["matches"]}, {place(m): m for m in matches}
    why = {}
    for c in listed:
        if c["action"] != "no_change":
            why.setdefault(c["term_id"], []).append(c)
    rows = []
    for k in sorted(set(before) | set(now), key=lambda k: (list(dict.fromkeys(p[0] for p in before)).index(k[0]), k[1], k[2], k[3])):
        a, b = before.get(k), now.get(k)
        kind = "added" if not a else "removed" if not b else "moved_to_other_entry" if ids(a) != ids(b) else "overlap_changed" if (a["overlap_status"], a["contained_in"]) != (b["overlap_status"], b["contained_in"]) else None
        other = a and b and [f for f in ("surface_form", "listed_form", "form_role", "evidence_class", "reporting_group", "possible_category", "category_level", "keyword_status", "false_positive_risk", "matching_rules", "normalised_form") if str(a[f]) != str(b[f])]
        if not kind and not other:
            continue
        m, terms = b or a, dict.fromkeys(ids(a or b) + ids(b or a))
        basis = sorted({c["basis"] for t in terms for c in why.get(t, []) if explains(c, k, kind, a, b, excluded)})
        rows.append(dict(change=kind or "entry_details_changed", match_id=m["match_id"], source_id=k[0], sentence_id=k[1], start_offset=k[2], end_offset=k[3], surface_form=m["surface_form"], context_before=m["context_before"], context_after=m["context_after"], old_term_id="; ".join(ids(a)) if a else "none", new_term_id="; ".join(ids(b)) if b else "none", old_overlap=a["overlap_status"] if a else "none", new_overlap=b["overlap_status"] if b else "none", contained_in=b["contained_in"] if b else "none", basis="; ".join(basis) or "NOT EXPLAINED"))
    count = lambda rows_, f: Counter(t for m in rows_ if m["source_id"] == f for t in ids(m))
    free = lambda rows_: [m for m in rows_ if m["overlap_status"] != "contained" and not m["contained_in"].startswith("same entry")]
    terms, table = {e["term_id"]: e for e in d["entries"]}, []
    for s in dict.fromkeys(m["source_id"] for m in old["matches"]):
        o1, n1, o2, n2 = count(old["matches"], s), count(matches, s), count(free(old["matches"]), s), count(free(matches), s)
        table += [dict(source_id=s, term_id=t, term=terms[t]["term"], raw_before=o1[t], raw_now=n1[t], independent_before=o2[t], independent_now=n2[t], basis="; ".join(sorted({c["basis"] for c in why.get(t, [])})) or "NOT EXPLAINED") for t in sorted(set(o1) | set(n1)) if (o1[t], o2[t]) != (n1[t], n2[t])]
    return {"run_differences": rows, "difference_by_entry": table}


def explains(c, k, kind, a, b, excluded):
    """Does this change of the dictionary account for this place?"""
    if kind is None:                      # only a detail of the entry changed, such as its list of rules
        return c["term_id"] in ids(b)
    if c["action"] == "exclude_places":
        return k in excluded
    m, form = b or a, c["form"].lower()
    if c["action"] in ("add_form", "new_entry"):
        return m["surface_form"].lower() == form or kind == "overlap_changed" and m["surface_form"].lower() in form and b["overlap_status"] == "contained" and not b["contained_in"].startswith("compound")
    if c["action"] == "remove_form":
        return m["surface_form"].lower() == form
    if c["action"] == "add_compound":
        return b is not None and b["contained_in"] == f"compound: {c['form']}"
    return c["term_id"] in (ids(a) if a else ()) and b is None or c["term_id"] in ids(m)


def report(old, matches, named, d, previous, run_id, date, no_effect):
    rows, table = named["run_differences"], named["difference_by_entry"]
    free = lambda ms: sum(m["overlap_status"] != "contained" and not m["contained_in"].startswith("same entry") for m in ms)
    src = list(dict.fromkeys(m["source_id"] for m in old["matches"]))
    of = lambda ms, s: [m for m in ms if m["source_id"] == s]
    kinds = {"added": "New place", "removed": "No longer found", "moved_to_other_entry": "Same place, other entry", "overlap_changed": "Same place, now contained or freed", "entry_details_changed": "Same match, only the list of rules of its entry changed"}
    n, same = Counter(r["change"] for r in rows), len({place(m) for m in old["matches"]} & {place(m) for m in matches}) - sum(r["change"] not in ("added", "removed") for r in rows)
    by = {}
    for r in rows:
        by.setdefault((r["change"], r["surface_form"], r["old_term_id"], r["new_term_id"], r["basis"]), Counter())[r["source_id"]] += 1
    L = [f"# Difference report: {previous} and {run_id}", "", f"- Date: {date}", f"- Dictionary: V{old['version']} in {previous}, V{d['version']} in {run_id}", "- Compared place by place: source, sentence and exact position", f"- {previous} is unchanged. A place that stands in both runs keeps its match ID.", "- Every match stays a `raw_match`.", "",
         "## Totals", "", f"| Source | Raw, {previous} | Raw, {run_id} | Independent, {previous} | Independent, {run_id} |", "| --- | --- | --- | --- | --- |", *[f"| {s} | {len(of(old['matches'], s))} | {len(of(matches, s))} | {free(of(old['matches'], s))} | {free(of(matches, s))} |" for s in src], f"| All six records | {len(old['matches'])} | {len(matches)} | {free(old['matches'])} | {free(matches)} |", "",
         "JSJ-PDF and JSJ-RTF hold the same text, so their changes are the same.", "", "## Kinds of change", "", "| Change | Places |", "| --- | --- |", f"| No change | {same} |", *[f"| {t} | {n[k]} |" for k, t in kinds.items()], "", f"Changes without an explanation in your decisions: {sum(r['basis'] == 'NOT EXPLAINED' for r in rows)}.", "",
         "## Every change by form", "", f"| Change | Form | Entry before | Entry now | {' | '.join(src)} | Basis |", f"| --- | --- | --- | --- | {' | '.join('---' for _ in src)} | --- |", *[f"| {kinds[k[0]]} | {k[1]} | {k[2]} | {k[3]} | {' | '.join(str(c[s]) for s in src)} | {k[4]} |" for k, c in by.items()], "",
         "## Change by entry", "", "| Source | Entry | Term | Raw before | Raw now | Independent before | Independent now | Basis |", "| --- | --- | --- | --- | --- | --- | --- | --- |", *[f"| {r['source_id']} | {r['term_id']} | {r['term']} | {r['raw_before']} | {r['raw_now']} | {r['independent_before']} | {r['independent_now']} | {r['basis']} |" for r in table], "",
         "## Decisions without an effect on the counts", "", *[f"- {t}" for t in no_effect], "",
         "A number that rises or falls here shows a change in the dictionary. It says nothing about the texts.", ""]
    return "\n".join(L)
