"""The manual annotation store (version 1). The researcher decides; the programme records and checks.

A unit is one textual position: an accepted match of RUN-C008, or a place the researcher added herself.
A decision is an event for one unit and one dimension. Events are only ever added; a revision supersedes the event before it.
Values that every dimension accepts: `unresolved` (looked at, still open) and `withdrawn` (the earlier decision no longer holds)."""
import csv
import re
from collections import defaultdict
from . import sources
from .tables import append, read

OPEN, WITHDRAWN, NONE = "unresolved", "withdrawn", "none"
STATES = ("provisional", "verified")
DIMENSIONS = ("lexical_validation", "contextual_sense", "literal_figurative", "figurative_mechanism", "semantic_category", "cross_version", "theoretical_interpretation")
SLOTTED = ("semantic_category", "cross_version", "theoretical_interpretation")          # several decisions side by side: per category, other version, framework
EVENT_COLUMNS = ["event_id", "batch_id", "unit_id", "dimension", "slot", "sequence", "value", "decision_state", "evidence", "note", "decided_by", "decided_on", "supersedes"]
BATCH_COLUMNS = ["batch_id", "kind", "workbook_name", "workbook_sha256", "reviewer", "decided_on", "events_added", "units_added", "rows_with_problems", "programme_version", "events_bytes_after", "events_sha256_after", "manual_units_bytes_after", "manual_units_sha256_after"]
UNIT_COLUMNS = ["unit_id", "unit_kind", "text_position_id", "text_version_id", "language", "source_ids", "sentence_id", "start_offset", "end_offset", "expression", "term_ids", "counting_status", "contained_in_position", "dictionary_category", "match_ids", "sample_expression_ids", "added_by", "added_on", "note"]


class AnnotationError(ValueError):
    pass


def folder(project):
    return project.data / "annotations" / "v1"


# --- units ------------------------------------------------------------------------------------------------
def build_units(project, corpus):
    """The units of RUN-C008: one per textual position. Written once; protected afterwards."""
    from . import versions
    matches = {m["match_id"]: m for m in read(project.root / "outputs" / versions.SOURCE_RUN / "raw_matches.csv")}
    inside = {l["from_id"]: l["to_id"] for l in read(project.track_b / "corpus_links.csv") if l["from_type"] == "expression" and l["relation"] in ("inside", "same_text") and "-S" in l["to_id"]}
    sample = defaultdict(list)
    for e in read(project.track_b / "expressions.csv"):
        sample[inside.get(e["expression_id"]), e["surface_form"].lower()].append(e)
    rows = []
    for p in versions.positions(project):
        ids = [i for k in ("jsj_pdf_match_id", "jsj_rtf_match_id", "other_match_id") for i in p[k].split("; ") if i != "none"]
        ms = [matches[i] for i in ids]
        near = []
        for m in ms:
            same = sample.get((m["sentence_id"], m["surface_form"].lower()), [])
            twins = sum(x["sentence_id"] == m["sentence_id"] and x["surface_form"].lower() == m["surface_form"].lower() and x["source_id"] == m["source_id"] for x in matches.values()) if same else 0
            near += [e["expression_id"] for e in same if twins == 1 or e["char_start"] == m["start_offset"]]
        shared = p["shared_with_term_ids"]
        rows.append(dict(unit_id="AU-" + p["text_position_id"], unit_kind="accepted_match", text_position_id=p["text_position_id"], text_version_id=p["text_version_id"], language=p["language"], source_ids=p["source_ids"], sentence_id=ms[0]["sentence_id"], start_offset=p["start_offset"], end_offset=p["end_offset"], expression=p["matched_form"],
                         term_ids=p["term_id"] + ("" if shared == "none" else "; " + shared), counting_status=p["counting_status"], contained_in_position=p["contained_in_position"], dictionary_category=ms[0]["possible_category"], match_ids="; ".join(ids), sample_expression_ids="; ".join(sorted(set(near))) or "none", added_by="RUN-C008", added_on="2026-12-27", note="none"))
    return rows


def write_new(path, columns, rows=()):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, columns)
        w.writeheader()
        w.writerows(rows)


def initialise(project, corpus):
    """Create the empty store. Refuses to touch one that exists."""
    f = folder(project)
    write_new(f / "units.csv", UNIT_COLUMNS, build_units(project, corpus))
    write_new(f / "manual_units.csv", UNIT_COLUMNS)
    write_new(f / "annotation_events.csv", EVENT_COLUMNS)
    write_new(f / "annotation_batches.csv", BATCH_COLUMNS)


class Vocabulary:
    def __init__(self, project):
        self.rows = project.table("annotation_schema_v1")
        self.categories = {c["category_code"]: c["label"] for c in project.table("categories")}
        self.versions = sorted({s["analytical_text_id"] if not s["analytical_text_id"].startswith("AT-YN-第") else "AT-YN-DOCX" for s in project.table("sources") if s["analytical_text_id"].startswith("AT-")})
        self.reviewers = {r["reviewer"] for r in project.table("reviewers")}
        self.needs = {r["dimension"]: r["needs"] for r in self.rows}

    def values(self, dimension):
        return [r["value"] for r in self.rows if r["dimension"] == dimension and r["value"]]

    def problem(self, dimension, slot, value):
        """Why this value is not allowed; empty text if it is."""
        if dimension not in DIMENSIONS:
            return f"unknown dimension {dimension}"
        if dimension == "semantic_category" and slot not in self.categories:
            return f"{slot} is not one of the 12 categories"
        if dimension == "cross_version" and slot not in self.versions:
            return f"{slot} is not a registered text version"
        if dimension == "theoretical_interpretation" and not slot:
            return "the framework is missing"
        if dimension not in SLOTTED and slot:
            return f"{dimension} takes one decision only"
        if value in (OPEN, WITHDRAWN):
            return ""
        if not value:
            return "the value is missing"
        if dimension == "semantic_category":
            return "" if value in ("assigned", "rejected") else "a category is assigned or rejected"
        allowed = self.values(dimension)
        return "" if not allowed or value in allowed else f"{value} is not an allowed value for {dimension}"


# --- the store --------------------------------------------------------------------------------------------
class Store:
    def __init__(self, project):
        self.project, self.folder, self.vocabulary = project, folder(project), Vocabulary(project)
        self.reload()

    def reload(self):
        self.manual = read(self.folder / "manual_units.csv")
        self.units = {u["unit_id"]: u for u in read(self.folder / "units.csv") + self.manual}
        self.events, self.batches = read(self.folder / "annotation_events.csv"), read(self.folder / "annotation_batches.csv")
        self.now = {}
        for e in self.events:
            self.now[e["unit_id"], e["dimension"], e["slot"]] = e

    def current(self, unit_id, dimension, slot=""):
        """The decision that holds now, or None. A withdrawn decision does not hold."""
        e = self.now.get((unit_id, dimension, slot))
        return e if e and e["value"] != WITHDRAWN else None

    def all_current(self, unit_id):
        return [e for (u, _, _), e in self.now.items() if u == unit_id and e["value"] != WITHDRAWN]

    def last_event(self, unit_id):
        return next((e["event_id"] for e in reversed(self.events) if e["unit_id"] == unit_id), NONE)

    def status(self, unit_id):
        """One word for the whole unit: not_reviewed, rejected_candidate, unresolved, provisional or verified."""
        es = self.all_current(unit_id)
        if not es:
            return "not_reviewed"
        lex = self.current(unit_id, "lexical_validation")
        if lex and lex["value"] == "not_valid":
            return "rejected_candidate"
        if any(e["value"] == OPEN for e in es):
            return "unresolved"
        return "verified" if all(e["decision_state"] == "verified" for e in es) else "provisional"

    # rules -------------------------------------------------------------------------------------------------
    def conflicts(self, unit_id, changes=()):
        """Problems of one unit after the changes: a later step needs the earlier step, and cannot be more certain than it."""
        state = {(e["dimension"], e["slot"]): e for e in self.all_current(unit_id)}
        for c in changes:
            state.pop((c["dimension"], c["slot"]), None)
            if c["value"] != WITHDRAWN:
                state[c["dimension"], c["slot"]] = c
        out = []
        for (d, slot), e in state.items():
            need = self.vocabulary.needs.get(d)
            if not need:
                continue
            first, allowed = need.split("=")
            base = state.get((first, ""))
            if not base or base["value"] not in allowed.split("|"):
                if e["value"] != OPEN or (base and base["value"] == "not_valid"):
                    out.append(f"{d} needs {first} = {allowed.replace('|', ' or ')}")
            elif e["decision_state"] == "verified" and base["decision_state"] != "verified":
                out.append(f"{d} is verified, but {first} is only provisional")
        return out

    def check_change(self, c):
        """Problems of one new decision on its own."""
        out = []
        if c["unit_id"] not in self.units:
            out.append(f"unknown unit {c['unit_id']}")
        p = self.vocabulary.problem(c["dimension"], c["slot"], c["value"])
        if p:
            out.append(p)
        if c["decision_state"] not in STATES:
            out.append("the decision state must be provisional or verified")
        if c["value"] == OPEN and c["decision_state"] == "verified":
            out.append("an unresolved case cannot be verified")
        if c["value"] in (OPEN, WITHDRAWN, "not_valid", "other", "not_comparable") and not (c["note"] or c["evidence"]):
            out.append(f"{c['value']} needs a note")
        if c["value"] == WITHDRAWN and not self.current(c["unit_id"], c["dimension"], c["slot"]):
            out.append("there is no decision to withdraw")
        return out

    # writing -----------------------------------------------------------------------------------------------
    def record(self, changes, new_units, reviewer, date, kind, name, sha, problems, version):
        """Append one approved batch. Every change was checked before; it is checked again here."""
        if reviewer not in self.vocabulary.reviewers:
            raise AnnotationError(f"{reviewer} is not listed in config/reviewers.csv")
        by = defaultdict(list)
        for c in changes:
            by[c["unit_id"]].append(c)
        known = set(self.units) | {u["unit_id"] for u in new_units}
        for u, cs in by.items():
            if u not in known:
                raise AnnotationError(f"unknown unit {u}")
            bad = [p for c in cs if u in self.units for p in self.check_change(c)] + self.conflicts(u, cs)
            if bad:
                raise AnnotationError(f"{u}: {bad[0]}")
        batch, n, rows, latest = f"AB-{len(self.batches) + 1:04d}", len(self.events), [], dict(self.now)
        for c in changes:
            key = c["unit_id"], c["dimension"], c["slot"]
            old = latest.get(key)
            n += 1
            latest[key] = dict(event_id=f"AN-{n:06d}", batch_id=batch, unit_id=key[0], dimension=key[1], slot=key[2], sequence=int(old["sequence"]) + 1 if old else 1, value=c["value"], decision_state=c["decision_state"], evidence=c["evidence"], note=c["note"], decided_by=reviewer, decided_on=date, supersedes=old["event_id"] if old else "")
            rows.append(latest[key])
        append(self.folder / "manual_units.csv", new_units)
        append(self.folder / "annotation_events.csv", rows)
        size = {f: (self.folder / f"{f}.csv").stat().st_size for f in ("annotation_events", "manual_units")}
        append(self.folder / "annotation_batches.csv", [dict(batch_id=batch, kind=kind, workbook_name=name, workbook_sha256=sha, reviewer=reviewer, decided_on=date, events_added=len(rows), units_added=len(new_units), rows_with_problems=problems, programme_version=version, events_bytes_after=size["annotation_events"], events_sha256_after=sources.fingerprint(self.folder / "annotation_events.csv"),
                                                              manual_units_bytes_after=size["manual_units"], manual_units_sha256_after=sources.fingerprint(self.folder / "manual_units.csv"))])
        self.reload()
        return batch

    # checking ----------------------------------------------------------------------------------------------
    def audit(self):
        """Every rule of the store, applied to what is stored. Returns a list of problems."""
        import hashlib
        bad, seen, last = [], set(), {}
        batches = {b["batch_id"] for b in self.batches}
        for n, e in enumerate(self.events, 1):
            key = e["unit_id"], e["dimension"], e["slot"]
            if e["event_id"] != f"AN-{n:06d}" or e["event_id"] in seen:
                bad.append(f"event {n}: ID {e['event_id']} is out of order")
            seen.add(e["event_id"])
            before = last.get(key)
            if e["supersedes"] != (before["event_id"] if before else "") or int(e["sequence"]) != (int(before["sequence"]) + 1 if before else 1):
                bad.append(f"{e['event_id']}: broken revision history")
            last[key] = e
            if e["batch_id"] not in batches:
                bad.append(f"{e['event_id']}: unknown batch {e['batch_id']}")
            if e["unit_id"] not in self.units:
                bad.append(f"{e['event_id']}: unknown unit {e['unit_id']}")
            if self.vocabulary.problem(e["dimension"], e["slot"], e["value"]) or e["decision_state"] not in STATES or not e["decided_by"] or not re.fullmatch(r"\d{4}-\d\d-\d\d", e["decided_on"]):
                bad.append(f"{e['event_id']}: value, state, reviewer or date is not valid")
        bad += [f"{u}: {c}" for u in {e["unit_id"] for e in self.events} if u in self.units for c in self.conflicts(u)]
        if len(self.units) != len(read(self.folder / "units.csv")) + len(self.manual):
            bad.append("a unit ID occurs twice")
        for f, k in (("annotation_events", "events"), ("manual_units", "manual_units")):
            data = (self.folder / f"{f}.csv").read_bytes()
            for b in self.batches:
                if hashlib.sha256(data[:int(b[f"{k}_bytes_after"])]).hexdigest() != b[f"{k}_sha256_after"]:
                    bad.append(f"{f}: rows of {b['batch_id']} or earlier were changed after the import")
            if (self.batches and len(data) != int(self.batches[-1][f"{k}_bytes_after"])) or (not self.batches and (self.events or self.manual)):
                bad.append(f"{f}: rows were added outside an approved import")
        return bad
