"""Module 8a. Append-only decision history. Metaphor status, categories, interpretation, review state and
span status are independent dimensions, each in its own table. Current values are derived, never stored."""
from .tables import read, append, current, HISTORY, header, NA

UNVERIFIED = "unverified"
METAPHOR_VALUES = {"metaphorical", "literal", "false_match", "undecided"}
VERIFICATION_VALUES = {"verified_by_author", "verified_by_second_reader", UNVERIFIED}
REVIEW_STATES = {"pending", "reviewed", "requires_further_evidence"}


class History:
    def __init__(self, project):
        self.project = project
        self.folder = project.track_b
        self.expressions = {e["expression_id"]: e for e in read(self.folder / "expressions.csv")}
        self.spans = {s["span_id"]: s for s in read(self.folder / "figurative_spans.csv")}
        self.reload()

    def reload(self):
        self.rows = {d: read(self.folder / f"{t}.csv") for d, (t, _, _) in HISTORY.items()}
        self.batches = {e["event_id"]: e["import_id"] for e in read(self.project.runs / "import_events.csv")}
        self.evidence = {e["event_id"]: e["evidence_ids"] for e in read(self.folder / "event_evidence.csv")}

    def current(self, dimension):
        return current(self.rows[dimension], HISTORY[dimension][1])

    def next_id(self, dimension, offset=0):
        return f"{HISTORY[dimension][2]}-{len(self.rows[dimension]) + offset + 1:04d}"

    def append(self, dimension, rows, evidence=None):
        """Add events. evidence: {event_id: 'EV-01; EV-02'}."""
        table, key, _ = HISTORY[dimension]
        have = {r[key] for r in self.rows[dimension]}
        for r in rows:
            if r[key] in have:
                raise ValueError(f"Event already exists: {r[key]}")
            if r["supersedes"] and r["supersedes"] not in have:
                raise ValueError(f"Unknown earlier event: {r['supersedes']}")
            have.add(r[key])
        append(self.folder / f"{table}.csv", rows)
        if evidence:
            append(self.folder / "event_evidence.csv", [dict(event_id=k, evidence_ids=v) for k, v in evidence.items() if v])
        self.reload()

    def counted_verification(self, event_id, entered):
        """Rule PL-01: verification counts only when it was given for that individual decision."""
        early = self.project.settings["annotations"]["batches_counted_as_unverified"]
        return UNVERIFIED if self.batches.get(event_id) in early else entered

    @staticmethod
    def _value(d, r):
        return {"metaphor": lambda: r["use"], "category": lambda: f"{r['action']} {r['category_code']}", "interpretation": lambda: f"{r['action']} {r['reading_id']}",
                "progress": lambda: r["state"], "span": lambda: r["status"]}[d]()

    def events(self):
        """All dimensions in one layout, with previous and new decision, evidence and import batch."""
        out = []
        for d, (_, key, _) in HISTORY.items():
            by = {r[key]: r for r in self.rows[d]}
            for r in self.rows[d]:
                entered = r.get("verification") or NA
                target = r.get("target_id") or r.get("expression_id") or r.get("span_id")
                out.append(dict(event_id=r[key], track=r["track"], dimension=d,
                                target_type=r.get("target_type") or (self.spans[target]["target_type"] if d == "span" else "expression"), target_id=target,
                                previous_decision=self._value(d, by[r["supersedes"]]) if r["supersedes"] else "none", new_decision=self._value(d, r),
                                reviewer=r["decided_by"], date=r["decided_on"], reason=r.get("reason") or r.get("note") or r.get("evidence_needed") or "not recorded",
                                evidence_reference=self.evidence.get(r[key]) or r.get("basis") or "not recorded",
                                verification_as_entered=entered, verification_counted=self.counted_verification(r[key], entered) if entered != NA else UNVERIFIED,
                                import_batch=self.batches.get(r[key], "none"), supersedes=r["supersedes"] or "none"))
        return out

    def metaphor_status(self):
        """Current metaphor status per expression, with the verification that counts."""
        rows = []
        for m in sorted(self.current("metaphor"), key=lambda m: m["expression_id"]):
            e = self.expressions[m["expression_id"]]
            v = self.counted_verification(m["decision_id"], m["verification"])
            rows.append(dict(expression_id=e["expression_id"], track="B", source_id=e["source_id"], expression=e["surface_form"], group=e["group"],
                             extraction_method=e["extraction_method"], scope=e["scope"], status=m["use"], verification_as_entered=m["verification"], verification_counted=v,
                             result="undecided" if m["use"] == "undecided" else "verified" if v != UNVERIFIED else "provisional", decision_id=m["decision_id"]))
        return rows

    def verified_counts(self):
        """Verified results only. Provisional and undecided rows are shown as such and never added in."""
        out, rows = {}, self.metaphor_status()
        for r in rows:
            k = (r["source_id"], r["group"] if r["extraction_method"] == "dictionary_search" else "manual entry, no group")
            c = out.setdefault(k, dict(scope="SAMPLE PASSAGES ONLY", source_id=k[0], group=k[1], expressions=0, verified_metaphorical=0, verified_literal=0,
                                       verified_false_match=0, provisional=0, undecided=0))
            c["expressions"] += 1
            c["undecided" if r["result"] == "undecided" else "provisional" if r["result"] == "provisional" else "verified_" + r["status"]] += 1
        return [out[k] for k in sorted(out)]
