"""Module 8b. Import of review workbooks (first review and revision layouts).
Only complete rows become events. Incomplete rows are reported; blank rows add nothing; nothing is overwritten."""
import datetime
import re
from pathlib import Path
from openpyxl import load_workbook
from . import __version__
from .annotations import History, METAPHOR_VALUES, VERIFICATION_VALUES, REVIEW_STATES
from .sources import fingerprint
from .tables import read, append, HISTORY, NA


def _text(v): return "" if v is None else str(v).strip()


def _rows(book, name, head):
    s = book[name]
    names = [c.value for c in s[head]]
    return [(n, dict(zip(names, map(_text, r)))) for n, r in enumerate(s.iter_rows(min_row=head + 1, values_only=True), head + 1)]


def _date(v):
    if isinstance(v, (datetime.datetime, datetime.date)):
        return v.strftime("%Y-%m-%d"), "date cell"
    if re.fullmatch(r"\d{4}-\d\d-\d\d", _text(v)):
        datetime.date.fromisoformat(_text(v))
        return _text(v), "text cell in ISO format"
    return "", "missing or not a date"


class Import:
    def __init__(self, project, path):
        self.project, self.path = project, Path(path)
        self.history = History(project)
        self.new = {d: [] for d in ("metaphor", "category", "interpretation", "progress")}
        self.evidence, self.problems = {}, []
        self.blank = self.unchanged = 0
        self.status = self.reviewer = self.date = self.note = self.date_kind = ""
        self.sha = fingerprint(self.path)
        self.notes = read(project.track_b / "evidence_notes.csv")
        self.categories = {c["category_code"] for c in project.table("categories")}
        self.readings = {r["reading_id"]: r for r in read(project.track_a / "readings.csv")}

    # --- shared steps -------------------------------------------------------------------------
    def problem(self, sheet, row, target, text):
        self.problems.append(dict(sheet=sheet, row=row, target_id=target, problem=text))

    def evidence_in(self, cell):
        """Evidence notes whose wording is quoted in the workbook cell."""
        return "; ".join(n["evidence_id"] for n in self.notes if n["wording"] in cell)

    def add(self, dimension, values, cur, evidence=""):
        key = HISTORY[dimension][1]
        event = {key: self.history.next_id(dimension, len(self.new[dimension])), "track": "B", **values,
                 "decided_by": self.reviewer, "decided_on": self.date, "supersedes": cur[key] if cur else ""}
        self.new[dimension].append(event)
        if evidence:
            self.evidence[event[key]] = evidence

    def changed_by_others(self, dimension, base, cur):
        """Has another reviewer decided since the workbook was made?"""
        key = HISTORY[dimension][1]
        by, x = {r[key]: r for r in self.history.rows[dimension]}, cur
        while x and x[key] != base:
            if x["decided_by"] != self.reviewer:
                return True
            x = by.get(x["supersedes"])
        return False

    def ready(self, sheet, row, x, fields):
        if not any(x[f] for f in fields):
            self.blank += 1
            return False
        if x["Expression ID"] not in self.history.expressions:
            self.problem(sheet, row, x["Expression ID"], "unknown expression ID")
            return False
        if x["Check"] != "OK":
            self.problem(sheet, row, x["Expression ID"], x["Check"] or "Check column is blank")
            return False
        return True

    def metaphor(self, sheet, row, target, use, verification, reason, base, explicit, evidence=""):
        cur = next(c for c in self.history.current("metaphor") if c["expression_id"] == target)
        if use not in METAPHOR_VALUES or verification not in VERIFICATION_VALUES or not reason or (use == "undecided" and verification != "unverified"):
            return self.problem(sheet, row, target, "incomplete or invalid value")
        if use == "false_match" and explicit and self.history.expressions[target]["extraction_method"] != "dictionary_search":
            return self.problem(sheet, row, target, "false_match is not allowed for a manual entry")
        same = (cur["use"], cur["verification"], cur["reason"]) == (use, verification, reason)
        settled = self.history.counted_verification(cur["decision_id"], cur["verification"]) == verification
        if same and (settled or not explicit):
            self.unchanged += 1
            return
        if self.changed_by_others("metaphor", base, cur):
            return self.problem(sheet, row, target, "another reviewer decided after this workbook was made")
        self.add("metaphor", dict(expression_id=target, sequence=str(int(cur["sequence"]) + 1), use=use, verification=verification, reason=reason), cur, evidence)

    def category(self, sheet, row, target, code, action, reason, evidence=""):
        cur = next((c for c in self.history.current("category") if (c["target_id"], c["category_code"]) == (target, code)), None)
        if code not in self.categories or not reason or (not cur and action != "confirm"):
            return self.problem(sheet, row, target, "incomplete or invalid value")
        if cur and (cur["action"], cur["reason"]) == (action, reason):
            self.unchanged += 1
            return
        self.add("category", dict(target_type="expression", target_id=target, category_code=code, action=action, basis=cur["basis"] if cur else "Reviewer decision", reason=reason), cur, evidence)

    def link(self, sheet, row, target, reading, framework, kind, action, note, evidence=""):
        q = reading or NA
        cur = next((c for c in self.history.current("interpretation") if (c["target_id"], c["reading_id"], c["interpretation_type"]) == (target, q, kind) and (reading or c["note"] == note)), None)
        if not note or not framework or action not in ("confirm", "withdraw") or (reading and reading not in self.readings) or (not cur and action == "withdraw"):
            return self.problem(sheet, row, target, "incomplete or invalid value")
        if cur and (cur["action"], cur["note"]) == (action, note):
            self.unchanged += 1
            return
        self.add("interpretation", dict(target_type="expression", target_id=target, reading_id=q, interpretation_type=kind, framework=framework, action=action, note=note), cur, evidence)

    def progress(self, sheet, row, target, state, needed):
        cur = next(c for c in self.history.current("progress") if c["expression_id"] == target)
        if state not in REVIEW_STATES or (state == "requires_further_evidence" and not needed):
            return self.problem(sheet, row, target, "incomplete or invalid value")
        if (cur["state"], cur["evidence_needed"]) == (state, needed):
            self.unchanged += 1
            return
        self.add("progress", dict(expression_id=target, state=state, evidence_needed=needed), cur)

    # --- the two layouts ----------------------------------------------------------------------
    def first_review(self, w):
        for n, x in _rows(w, s := "Metaphor Review", 4):
            if x["Expression ID"] and self.ready(s, n, x, ("Metaphor status", "Verification", "Decision reason")):
                self.metaphor(s, n, x["Expression ID"], x["Metaphor status"], x["Verification"], x["Decision reason"], x["Based on decision"], False)
        for n, x in _rows(w, s := "Semantic Categories", 4):
            if (x["Expression ID"] or x["Category"]) and self.ready(s, n, x, ("Your decision", "Decision reason")):
                self.category(s, n, x["Expression ID"], x["Category"], x["Your decision"], x["Decision reason"])
        for n, x in _rows(w, s := "Interpretation", 4):
            if (x["Expression ID"] or x["Explanatory note"]) and self.ready(s, n, x, ("Your decision", "Explanatory note")):
                self.link(s, n, x["Expression ID"], x["Reading ID"], x["Framework"], x["Interpretation type"], x["Your decision"], x["Explanatory note"])
        for n, x in _rows(w, s := "Review Progress", 7):
            if x["Expression ID"]:
                if x["Check"] not in ("", "OK"):
                    self.problem(s, n, x["Expression ID"], x["Check"])
                else:
                    self.progress(s, n, x["Expression ID"], x["Review state"], x["Evidence still needed"])

    def revision(self, w):
        for n, x in _rows(w, s := "Flagged Metaphors", 4):
            t = x["Expression ID"]
            if t and self.ready(s, n, x, ("Revised status", "Verification", "Revised reason", "Review state", "Evidence still needed")):
                if x["Revised status"]:
                    self.metaphor(s, n, t, x["Revised status"], x["Verification"], x["Revised reason"], x["Based on decision"], True, self.evidence_in(x["Dissertation page and wording"]))
                if x["Review state"]:
                    self.progress(s, n, t, x["Review state"], x["Evidence still needed"])
        for n, x in _rows(w, s := "Other Metaphors", 4):
            t = x["Expression ID"]
            if t and self.ready(s, n, x, ("Your action", "Revised status", "Verification", "Revised reason")):
                cur = next(c for c in self.history.current("metaphor") if c["expression_id"] == t)
                keep = x["Your action"] == "confirm_current"
                self.metaphor(s, n, t, cur["use"] if keep else x["Revised status"], "verified_by_author" if keep else x["Verification"], cur["reason"] if keep else x["Revised reason"], x["Based on decision"], True)
        for n, x in _rows(w, s := "Categories", 4):
            if x["Expression ID"] and self.ready(s, n, x, ("Revised decision", "Revised reason")):
                self.category(s, n, x["Expression ID"], x["Category"], {"keep_open": "propose"}.get(x["Revised decision"], x["Revised decision"]), x["Revised reason"], self.evidence_in(x["Dissertation page and wording"]))
        for n, x in _rows(w, s := "Reading Links", 4):
            if x["Expression ID"] and self.ready(s, n, x, ("Revised decision", "Revised note")):
                self.link(s, n, x["Expression ID"], x["Reading ID"], x["Framework"], "link_to_dissertation_reading", x["Revised decision"], x["Revised note"], self.evidence_in(x["Dissertation page and wording"]))

    def run(self, dry_run=False, name=None):
        imports = read(self.project.runs / "imports.csv")
        before = next((i for i in imports if i["workbook_sha256"] == self.sha), None)
        if before:
            self.status = f"already imported as {before['import_id']}"
            return self
        w = load_workbook(self.path, data_only=True)
        g, revision = w["Start Here"], "Flagged Metaphors" in w.sheetnames
        self.reviewer, self.note = _text(g["B5"].value), _text(g["B7"].value)
        self.date, self.date_kind = _date(g["B6"].value)
        if revision and _text(g["B8"].value) != "yes":
            self.status = "refused: not approved for import"
            return self
        if not self.reviewer or not self.date:
            self.status = "refused: reviewer name or date missing"
            return self
        (self.revision if revision else self.first_review)(w)
        total = sum(map(len, self.new.values()))
        if dry_run or not total:
            self.status = "dry run: nothing written" if dry_run else "no new decisions"
            return self
        used = {i["import_id"] for i in imports}
        batch = next(b for b in (f"IMP-{n:03d}" for n in range(1, len(used) + 2)) if b not in used)      # the first free number
        log = []
        for d, rows in self.new.items():
            for r in rows:
                log.append(dict(import_id=batch, dimension=d, table_name="track_b/" + HISTORY[d][0], event_id=r[HISTORY[d][1]], expression_id=r.get("expression_id") or r["target_id"],
                                value=History._value(d, r), decided_by=self.reviewer, decided_on=self.date, supersedes=r["supersedes"]))
        for d, rows in self.new.items():
            if rows:
                self.history.append(d, rows, {k: v for k, v in self.evidence.items() if k in {r[HISTORY[d][1]] for r in rows}})
        append(self.project.runs / "import_events.csv", log)
        self.history.reload()
        append(self.project.runs / "imports.csv", [dict(import_id=batch, workbook_name=name or self.path.name, workbook_sha256=self.sha, reviewer=self.reviewer, submission_date=self.date,
               date_cell=self.date_kind, submission_note=self.note, events_added=total, rows_with_problems=len(self.problems), importer_version=__version__, **{f"events_{d}": len(r) for d, r in self.new.items()})])
        self.status = f"imported as {batch}"
        return self
