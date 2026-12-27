"""Excel workbooks for the manual annotation: export for the researcher, checked import of her answers.
An export records nothing. An import needs her name, a date and `yes` in the cell Approve import."""
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter as col
from openpyxl.worksheet.datavalidation import DataValidation
from . import __version__, annotate, localtext, sources, versions
from .annotate import DIMENSIONS, NONE, OPEN, WITHDRAWN
from .annotations import History
from .language import pipelines
from .review_sheets import FILL_IN, GROUP, HEAD, LINE, WRAP, _font
from .workbooks import _date, _text

FORMAT = "jinsuoji annotation workbook, version 1"
SINGLE = ("lexical_validation", "contextual_sense", "literal_figurative", "figurative_mechanism")
ANSWERS = [*SINGLE, "semantic_categories", "theoretical_framework", "theoretical_interpretation", "decision_state", "evidence", "note"]
SHOWN = ["unit_id", "source_ids", "expression", "sentence_before", "sentence", "sentence_after", "place", "dictionary_entry", "dictionary_category_information_only", "counting", "decisions_so_far", "earlier_sample_record", "based_on_event"]
V_SHOWN = ["unit_id", "expression", "sentence", "other_version", "programme_finding", "evidence_grade", "text_in_other_version", "decision_so_far", "based_on_event"]
V_ANSWERS = ["cross_version_result", "corresponding_text", "decision_state", "evidence", "note"]
N_ANSWERS = ["passage_id", "exact_text", "occurrence", "unit_kind", "note"]
KINDS = ("expression", "phrase", "passage")
FIRST = 4


@dataclass
class Result:
    """What an import did, or would do."""
    status: str = ""
    kind: str = "annotation"
    changes: list = field(default_factory=list)
    new_units: list = field(default_factory=list)
    problems: list = field(default_factory=list)
    unchanged: int = 0

    def problem(self, sheet, row, target, text):
        self.problems.append(dict(sheet=sheet, row=row, target_id=target, problem=text))


# --- export -----------------------------------------------------------------------------------------------
def choose(store, texts=(), terms=(), status=("not_reviewed",), limit=200, contained=False):
    """Units for one workbook, in the order of the text."""
    out = []
    for u in store.units.values():
        if texts and not any(u["text_version_id"] == t or u["text_version_id"].startswith(t) or t in u["source_ids"].split("; ") for t in texts):
            continue
        if terms and not set(terms) & set(u["term_ids"].split("; ")):
            continue
        if not contained and u["counting_status"] not in ("counted", "added_by_hand"):
            continue
        if status and "all" not in status and store.status(u["unit_id"]) not in status:
            continue
        out.append(u)
    out.sort(key=lambda u: (u["text_version_id"], int(u["start_offset"])))
    return out[:limit] if limit else out


def _sheet(wb, name, hint, shown, answers, rows, choices, widths, extra=0):
    s = wb.create_sheet(name)
    heads = shown + answers
    s["A1"] = hint
    s["A1"].font = _font(italic=True)
    for i, h in enumerate(heads, 1):
        s.cell(2, i, "For reading" if i == 1 and shown else "Your answers" if i == len(shown) + 1 else None)
        s.cell(3, i, h)
        for r in (2, 3):
            c = s.cell(r, i)
            c.font, c.fill, c.alignment, c.border = _font(bold=True, color="FFFFFF" if r == 3 else "000000"), HEAD if r == 3 else GROUP, WRAP, LINE
        s.column_dimensions[col(i)].width = widths.get(h, 18)
    last = FIRST + max(len(rows) + extra, 1) - 1
    for n in range(FIRST, last + 1):
        row = rows[n - FIRST] if n - FIRST < len(rows) else {}
        for i, h in enumerate(heads, 1):
            c = s.cell(n, i, row.get(h))
            c.font, c.alignment, c.border = _font(), WRAP, LINE
            c.data_type = "s" if isinstance(c.value, str) else c.data_type          # text that starts with = stays text
            if h in answers:
                c.fill = FILL_IN
        longest = max(sum(2 if ord(k) > 0x2e80 else 1 for k in str(row.get(h) or "")) / widths.get(h, 18) for h in heads)
        s.row_dimensions[n].height = min(300, max(32, 14 * (longest + 1)))
    for h, allowed in choices.items():
        v = DataValidation(type="list", formula1='"' + ",".join(allowed) + '"', allow_blank=True, showErrorMessage=True, errorTitle="Value not in the list", error="Choose a value from the list.")
        s.add_data_validation(v)
        k = col(heads.index(h) + 1)
        v.add(f"{k}{FIRST}:{k}{last}")
    s.freeze_panes = s.cell(FIRST, min(4, len(shown) + 1))
    s.auto_filter.ref = f"A3:{col(len(heads))}{last}"
    s.page_setup.orientation, s.page_setup.fitToWidth, s.page_setup.fitToHeight = "landscape", 1, 0
    s.sheet_properties.pageSetUpPr.fitToPage = True
    return s


def _describe(events):
    return "\n".join(f"{e['dimension']}{' ' + e['slot'] if e['slot'] else ''}: {e['value']} ({e['decision_state']}, {e['decided_on']})" for e in events) or "none"


def export(project, path, units=None, **selection):
    """Write the workbook. It holds sentences of the texts, so it belongs in `local/` and is not for publication."""
    path = Path(path).resolve()
    if path.exists():
        raise FileExistsError(f"{path} already exists; choose another name")
    if (project.root / "outputs").resolve() in path.parents or path.suffix != ".xlsx":
        raise ValueError("Choose an .xlsx file outside the outputs folder, for example in local/workbooks")
    store, corpus = annotate.Store(project), localtext.load(project)
    units = units if units is not None else choose(store, **selection)
    if not units:
        raise ValueError("No unit fits this selection")
    v, fold = store.vocabulary, pipelines(project)["zh"].fold
    wanted = {u["unit_id"] for u in units}
    history = {r["expression_id"]: f"{r['expression_id']}: {r['status']} ({r['result']})" for r in History(project).metaphor_status()}
    rows, across = [], []
    fate, proposals, back = defaultdict(list), {}, defaultdict(list)
    if any(u["language"] == "zh" for u in units):
        places = versions.positions(project)
        known = {p["text_position_id"] for p in places}
        places += [dict(u, text_position_id=u["text_position_id"], matched_form=u["expression"], term_id=u["term_ids"], source_ids=u["source_ids"]) for u in units if u["text_position_id"] not in known]
        for work, a, b in versions.ZH_PAIRS:
            if any(u["source_ids"].split("; ")[0] in (a, b) for u in units):
                for f in versions.chinese_pair(corpus, places, work, a, b, fold)[2]:
                    fate[f["text_position_id"]].append(f)
        if any(u["source_ids"].startswith("JSJ") for u in units):
            proposals = {r["sentence_id"]: r for r in versions.english_proposals(project, corpus, fold)}
    if any(u["language"] == "en" for u in units):              # the same proposals, read from the English side
        for r in versions.english_proposals(project, corpus, fold):
            for i in r["english_sentence_ids"].split("; "):
                back[i, r["source_id"]].append(r)
    whole = lambda ids: "\n".join(corpus.by_id[i]["normalised_text"] for i in ids.split("; ") if i in corpus.by_id) or "none"
    for u in units:
        p = corpus.by_id[u["sentence_id"]]
        a, b = int(u["start_offset"]) - int(p["start_offset"]), int(u["end_offset"]) - int(p["start_offset"])
        t = p["normalised_text"]
        near = [corpus.around(p["passage_id"], k) if p["level"] == "sentence" else None for k in (-1, 1)]
        marked = t[:a] + "【" + t[a:b] + "】" + t[b:]
        place = ", ".join(f"{n} {p[k]}" for k, n in (("page_reference", "page"), ("chapter_reference", ""), ("research_scene", "")) if p[k] != "not_available")
        rows.append(dict(unit_id=u["unit_id"], source_ids=u["source_ids"], expression=u["expression"], sentence_before=near[0]["normalised_text"] if near[0] else "", sentence=marked, sentence_after=near[1]["normalised_text"] if near[1] else "", place=place or "no page number", dictionary_entry=u["term_ids"], dictionary_category_information_only=u["dictionary_category"],
                         counting=u["counting_status"], decisions_so_far=_describe(store.all_current(u["unit_id"])), earlier_sample_record="\n".join(history[i] for i in u["sample_expression_ids"].split("; ") if i in history) or "none", based_on_event=store.last_event(u["unit_id"])))

        def other(version, finding, grade, text):
            e = store.current(u["unit_id"], "cross_version", version)
            across.append(dict(unit_id=u["unit_id"], expression=u["expression"], sentence=marked, other_version=version, programme_finding=finding, evidence_grade=grade, text_in_other_version=text, decision_so_far=_describe([e] if e else []), based_on_event=store.last_event(u["unit_id"])))
        for f in fate.get(u["text_position_id"], []):
            if f["source_id"] == u["source_ids"].split("; ")[0]:
                other({"JSJ-PDF": "AT-JSJ-1", "JSJ-V2": "AT-JSJ-2", "YN-PDF": "AT-YN-PDF", "YN-DOCX": "AT-YN-DOCX"}[f["other_source_id"]], f["result"], f["evidence"], whole(f["other_sentence_id"]))
        q = proposals.get(u["sentence_id"])
        if q:
            other("AT-GC-1", "no correspondence claimed" if q["evidence_grade"] == "insufficient" else "proposed English sentences", q["evidence_grade"], whole(q["english_sentence_ids"]))
        for source, version in (("JSJ-PDF", "AT-JSJ-1"), ("JSJ-V2", "AT-JSJ-2")) if u["source_ids"] == "GC-PDF" else ():
            rs = [r for r in back[u["sentence_id"], source] if r["evidence_grade"] != "insufficient"]
            order = ("weak", "medium", "strong")
            other(version, "proposed Chinese sentences" if rs else "no correspondence claimed", min((r["evidence_grade"] for r in rs), key=order.index) if rs else "insufficient", whole("; ".join(r["sentence_id"] for r in rs)))
    wb = Workbook()
    s = wb.active
    s.title = "Start here"
    s.page_setup.orientation, s.page_setup.fitToWidth, s.page_setup.fitToHeight = "landscape", 1, 0
    s.sheet_properties.pageSetUpPr.fitToPage = True
    s.column_dimensions["A"].width, s.column_dimensions["B"].width = 34, 110
    lines = [("Annotation workbook", ""), ("Format", FORMAT), ("", ""), ("Reviewer", None), ("Decision date (YYYY-MM-DD)", None), ("Approve import (yes or no)", None), ("", ""),
             ("How to use it", "Yellow cells are yours. A blank cell changes nothing. Nothing is recorded until you import the workbook with `yes` above."),
             ("A match is no metaphor", "Every row starts as a match of a listed form. You decide what it is, step by step."),
             ("Order of the steps", "1. lexical_validation. 2. contextual_sense. 3. literal_figurative. 4. figurative_mechanism, only if it is figurative or both. 5. semantic_categories. 6. sheet Cross-version. 7. theoretical_interpretation."),
             ("decision_state", "provisional or verified. It applies to all answers in the row. If your answers in one row differ in certainty, copy the row and split the answers. Choose verified only for what you have checked yourself."),
             ("unresolved", "Allowed in every step. Say in the note what is missing."), ("withdrawn", "Takes an earlier decision back. The history keeps it. Add a note."),
             ("semantic_categories", "One or more codes, separated by a semicolon, for example SPACE; TIME. Your list replaces the earlier list. Write `not SPACE` to reject a category."),
             ("dictionary category", "Shown for information only. It comes from the dictionary and is no decision about this place."),
             ("theoretical_framework", "Name the framework, for example Simon: metaphorical gender. Needed together with an interpretation."),
             ("Sheet Cross-version", "Shows what the programme found in the other texts. These are proposals. A missing form is no proof of an omission."),
             ("Sheet New places", "For an expression the search did not find. Give the passage ID and the exact words. After the import it appears in your next workbook."),
             ("Not for publication", "This workbook holds sentences of the literary texts. Keep it on your computer."), ("", ""), ("Allowed values", "")]
    lines += [(f"{r['dimension']}: {r['value']}", r["meaning"]) for r in v.rows if r["value"]] + [(f"category {k}", t) for k, t in v.categories.items()]
    for n, (x, y) in enumerate(lines, 1):
        s.cell(n, 1, x or None).font, s.cell(n, 2, y or None).font = _font(bold=True, size=14 if n == 1 else 10), _font()
        for c in (s.cell(n, 1), s.cell(n, 2)):
            c.alignment = WRAP
        if y is None:
            s.cell(n, 2).fill, s.cell(n, 2).border = FILL_IN, LINE
    yes = DataValidation(type="list", formula1='"yes,no"', allow_blank=True)
    s.add_data_validation(yes)
    yes.add("B6")
    wide = dict(unit_id=26, sentence=52, sentence_before=30, sentence_after=30, decisions_so_far=30, earlier_sample_record=26, contextual_sense=30, theoretical_interpretation=40, theoretical_framework=24, note=34, evidence=30, text_in_other_version=52, corresponding_text=30, exact_text=40, passage_id=24, semantic_categories=22, dictionary_category_information_only=20, based_on_event=14)
    more = [OPEN, WITHDRAWN]
    _sheet(wb, "Annotation", "Yellow cells are for your answers. Leave the other cells as they are.", SHOWN, ANSWERS, rows, {**{d: v.values(d) + more for d in SINGLE if v.values(d)}, "decision_state": annotate.STATES}, wide)
    _sheet(wb, "Cross-version", "Programme findings for the same units. They are proposals and need your decision.", V_SHOWN, V_ANSWERS, across, {"cross_version_result": v.values("cross_version") + more, "decision_state": annotate.STATES}, wide)
    _sheet(wb, "New places", "Expressions that the search did not find. One row for each.", [], N_ANSWERS, [], {"unit_kind": KINDS}, wide, extra=40)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return len(rows), len(across)


# --- import -----------------------------------------------------------------------------------------------
def _rows(book, name, head=3):
    s = book[name]
    names = [c.value for c in s[head]]
    return [(n, {k: _text(x) for k, x in zip(names, r) if k}) for n, r in enumerate(s.iter_rows(min_row=head + 1, values_only=True), head + 1)]


def is_annotation(book):
    return "Start here" in book.sheetnames and _text(book["Start here"]["B2"].value) == FORMAT


def _answers(x, store):
    """The decisions of one row of the sheet Annotation: (dimension, slot, value)."""
    out = [(d, "", x[d]) for d in SINGLE if x[d]]
    if x["semantic_categories"]:
        word = x["semantic_categories"]
        if word in (OPEN, WITHDRAWN):
            held = [e["slot"] for e in store.all_current(x["unit_id"]) if e["dimension"] == "semantic_category"]
            out += [("semantic_category", s, word) for s in held] or [("semantic_category", "?", word)]
        else:
            new = {}
            for c in filter(None, (c.strip() for c in word.replace("；", ";").split(";"))):
                new[c.removeprefix("not ").strip()] = "rejected" if c.startswith("not ") else "assigned"
            old = [e["slot"] for e in store.all_current(x["unit_id"]) if e["dimension"] == "semantic_category"]
            out += [("semantic_category", s, val) for s, val in new.items()] + [("semantic_category", s, WITHDRAWN) for s in old if s not in new]
    if x["theoretical_interpretation"] or x["theoretical_framework"]:
        out.append(("theoretical_interpretation", x["theoretical_framework"], x["theoretical_interpretation"]))
    return out


def check(project, path, corpus=None):
    """Read a returned workbook and test every row. Writes nothing."""
    r, store = Result(), annotate.Store(project)
    sha = sources.fingerprint(path)
    before = next((b for b in store.batches if b["workbook_sha256"] == sha), None)
    if before:
        r.status = f"already imported as {before['batch_id']}"
        return r, store, None, None, sha
    book = load_workbook(path, data_only=True)
    g = book["Start here"]
    reviewer, (date, _), approved = _text(g["B4"].value), _date(g["B5"].value), _text(g["B6"].value).lower() == "yes"
    if not approved:
        r.status = "refused: not approved for import"
    elif reviewer not in store.vocabulary.reviewers:
        r.status = f"refused: reviewer '{reviewer}' is not listed in config/reviewers.csv"
    elif not date:
        r.status = "refused: decision date missing or not a date"
    by = defaultdict(list)

    def row(sheet, n, x, decisions, evidence):
        u = store.units.get(x["unit_id"])
        if not u:
            return r.problem(sheet, n, x["unit_id"], "unknown unit")
        if x["expression"] != u["expression"]:
            return r.problem(sheet, n, x["unit_id"], "the expression in the row was changed")
        found, bad = [], []
        for d, slot, value in decisions:
            c = dict(unit_id=x["unit_id"], dimension=d, slot=slot, value=value, decision_state="provisional" if value in (OPEN, WITHDRAWN) else x["decision_state"], evidence=evidence, note=x["note"] or ("Not in the new list of categories" if value == WITHDRAWN and d == "semantic_category" else ""))
            old = store.current(x["unit_id"], d, slot)
            if old and all(old[k] == c[k] for k in ("value", "decision_state", "evidence", "note")):
                r.unchanged += 1
                continue
            bad += store.check_change(c)
            found.append(c)
        if found and x["based_on_event"] != store.last_event(x["unit_id"]):
            return r.problem(sheet, n, x["unit_id"], "a newer decision exists; export the unit again")
        if bad:
            return r.problem(sheet, n, x["unit_id"], "; ".join(dict.fromkeys(bad)))
        by[x["unit_id"]] += [(sheet, n, c) for c in found]
    for n, x in _rows(book, "Annotation"):
        if x.get("unit_id") and any(x[a] for a in ANSWERS):
            decisions = _answers(x, store)
            if not decisions:
                r.problem("Annotation", n, x["unit_id"], "a state, evidence or note without a decision")
            else:
                row("Annotation", n, x, decisions, x["evidence"])
    for n, x in _rows(book, "Cross-version"):
        if x.get("unit_id") and any(x[a] for a in V_ANSWERS):
            if not x["cross_version_result"]:
                r.problem("Cross-version", n, x["unit_id"], "cross_version_result is missing")
            else:
                row("Cross-version", n, x, [("cross_version", x["other_version"], x["cross_version_result"])], "; ".join(filter(None, (f"Corresponding text: {x['corresponding_text']}" if x["corresponding_text"] else "", x["evidence"]))))
    for u, items in by.items():
        keys = [(c["dimension"], c["slot"]) for _, _, c in items]
        twice = {k for k in keys if keys.count(k) > 1}
        bad = [f"{d} is answered twice" for d, _ in twice] + store.conflicts(u, [c for _, _, c in items])
        if bad:
            for sheet, n in dict.fromkeys((s, n) for s, n, _ in items):
                r.problem(sheet, n, u, "; ".join(dict.fromkeys(bad)))
        else:
            r.changes += [c for _, _, c in items]
    new = [(n, x) for n, x in _rows(book, "New places") if any(x.values())]
    if new:
        corpus = corpus or localtext.load(project)
    ids = set(store.units)
    for n, x in new:
        p = corpus.by_id.get(x["passage_id"])
        k = int(x["occurrence"] or 1) if (x["occurrence"] or "1").isdigit() else 0
        at = -1
        for _ in range(k if p and x["exact_text"] else 0):
            at = p["normalised_text"].find(x["exact_text"], at + 1)
            if at < 0:
                break
        if not p or at < 0 or x["unit_kind"] not in KINDS:
            r.problem("New places", n, x["passage_id"], "the passage ID, the exact words or the kind is not right")
            continue
        start, version = int(p["start_offset"]) + at, corpus.version(p)
        pos = f"{version}:{start}-{start + len(x['exact_text'])}"
        if "AU-" + pos in ids:
            r.problem("New places", n, x["passage_id"], f"this place is already a unit: AU-{pos}")
            continue
        ids.add("AU-" + pos)
        r.new_units.append(dict(unit_id="AU-" + pos, unit_kind=x["unit_kind"], text_position_id=pos, text_version_id=version, language="en" if p["source_id"] == "GC-PDF" else "zh", source_ids="JSJ-PDF; JSJ-RTF" if version == "AT-JSJ-1" else p["source_id"], sentence_id=p["passage_id"], start_offset=str(start), end_offset=str(start + len(x["exact_text"])), expression=x["exact_text"],
                                term_ids=NONE, counting_status="added_by_hand", contained_in_position=NONE, dictionary_category=NONE, match_ids=NONE, sample_expression_ids=NONE, added_by=reviewer, added_on=date, note=x["note"] or NONE))
    return r, store, reviewer, date, sha


def import_book(project, path, dry_run=False):
    r, store, reviewer, date, sha = check(project, path)
    if r.status:
        return r
    if not r.changes and not r.new_units:
        r.status = "no new decisions"
    elif dry_run:
        r.status = "dry run: nothing written"
    else:
        r.status = f"imported as {store.record(r.changes, r.new_units, reviewer, date, 'annotation workbook', Path(path).name, sha, len(r.problems), __version__)}"
    return r


assert set(SINGLE) < set(DIMENSIONS)
