"""Controlled handling of the waiting revision workbook (IMP-002): map, export, check, import.
The registered workbook in review/pending is never written. A returned copy is compared with it before anything is imported."""
import shutil
from openpyxl import load_workbook
from . import sources, workrun
from .annotations import History
from .tables import read, HISTORY
from .workbooks import Import, _date, _text

NAME = "jinsuoji_revision_workbook_IMP-002.xlsx"
HEAD = 4                                       # header row of the four answer sheets
CHAIN = {"Flagged Metaphors": "metaphor", "Other Metaphors": "metaphor", "Categories": "category", "Reading Links": "interpretation"}


def pending(project):
    return project.root / "review" / "pending" / NAME


def is_revision(book):
    return "Flagged Metaphors" in book.sheetnames


def export(project, target):
    """An exact copy to fill in. All sheets, notes and hidden lists are kept."""
    if target.exists():
        raise FileExistsError(f"{target} already exists; choose another name")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(pending(project), target)
    return target


def _table(book, name):
    s = book[name]
    names = [c.value for c in s[HEAD]]
    return names, [(n, [_text(v) for v in r]) for n, r in enumerate(s.iter_rows(min_row=HEAD + 1, max_col=len(names), values_only=True), HEAD + 1)]


def inspect(project, path=None):
    """Compare a returned copy with the registered workbook and the decision history. Writes nothing.
    Returns (columns, answers, issues). An issue marked `blocks` stops the import."""
    path = path or pending(project)
    mine, theirs = load_workbook(pending(project), data_only=True), load_workbook(path, data_only=True)
    field_map = project.table("imp002_field_map_v1")
    role = {(r["sheet"], r["column"]): r for r in field_map}
    history = History(project)
    heads = {d: {r[HISTORY[d][1]] for r in history.current(d)} for d in ("metaphor", "category", "interpretation")}
    columns, answers, issues = [], [], []

    def issue(sheet, row, column, text, blocks):
        issues.append(dict(sheet=sheet, row=row, column=column, issue=text, blocks_import="yes" if blocks else "no"))
    for s in theirs.sheetnames:
        if s not in mine.sheetnames:
            issue(s, "all", "all", "sheet is not in the registered workbook; it is kept in the file and not imported", False)
    for s in mine.sheetnames:
        if s not in theirs.sheetnames:
            issue(s, "all", "all", "sheet is missing in the returned file", s != "Lists")
    for s in [x for x in CHAIN if x in theirs.sheetnames]:
        names, before = _table(mine, s)
        now_names, now = _table(theirs, s)
        for c in names:
            if c not in now_names:
                issue(s, HEAD, c, "column is missing in the returned file", True)
        for c in now_names:
            if c and (s, c) not in role:
                issue(s, HEAD, c, "column has no mapping; it is kept in the file and not imported", False)
        if any(c not in now_names for c in names):
            continue
        at = {c: now_names.index(c) for c in names}
        filled = {c: 0 for c in names}
        seen = [r[at["Expression ID"]] for _, r in now if r[at["Expression ID"]]]
        if seen != [r[names.index("Expression ID")] for _, r in before if r[names.index("Expression ID")]]:
            issue(s, "all", "Expression ID", "rows were added, removed or put in another order", True)
            continue
        for (n, old), (_, new) in zip(before, now):
            if not new[at["Expression ID"]]:
                continue
            for i, c in enumerate(names):
                r, value = role[s, c]["role"], new[at[c]]
                filled[c] += bool(value)
                if r in ("key", "evidence", "reference") and value != old[i]:
                    issue(s, n, c, "a cell for reading was changed", True)
                if r == "answer" and value:
                    answers.append(dict(sheet=s, row=n, expression_id=new[at["Expression ID"]], column=c, value=value, origin="already in the registered workbook, taken from your message of 26 December" if value == old[i] else "filled in after the export", target=role[s, c]["target"]))
            ref = next(c for c in names if role[s, c]["role"] == "reference")
            if new[at[ref]].startswith(("MD-", "ST-", "IN-")) and new[at[ref]] not in heads[CHAIN[s]]:
                issue(s, n, ref, "a newer decision exists in the history; the import tests whether it came from another reviewer", False)
        columns += [dict(sheet=s, column=c, role=role[s, c]["role"], target=role[s, c]["target"], filled_cells=filled[c]) for c in names]
    columns += [dict(sheet=r["sheet"], column=r["column"], role=r["role"], target=r["target"], filled_cells="not counted") for r in field_map if r["sheet"] not in CHAIN]
    return columns, answers, issues


def import_returned(project, path, dry_run=False):
    """The guarded import. Stops at the first sign that the workbook is not a filled copy of the registered one."""
    job = Import(project, path)
    before = next((i for i in read(project.runs / "imports.csv") if i["workbook_sha256"] == job.sha), None)
    if before:
        job.status = f"already imported as {before['import_id']}"
        return job
    if job.sha == sources.fingerprint(pending(project)):
        job.status = "refused: this is the empty registered workbook"
        return job
    blocking = [i for i in inspect(project, path)[2] if i["blocks_import"] == "yes"]
    if blocking:
        for i in blocking:
            job.problem(i["sheet"], i["row"], i["column"], i["issue"])
        job.status = "refused: the workbook differs from the registered one outside the answer cells"
        return job
    return job.run(dry_run)


def run(project, path=None, run_id=None, date=None):
    """Writes a mapping and conflict report as outputs/RUN-I…. Imports nothing."""
    w = workrun.start(project, "I", "annotation", run_id, date)
    columns, answers, issues = inspect(project, path)
    file = path or pending(project)
    book = load_workbook(file, data_only=True)
    g = book["Start Here"]
    ready = dict(reviewer=_text(g["B5"].value) or "missing", date=_date(g["B6"].value)[0] or "missing", approved=_text(g["B8"].value) or "no")
    state = "imported" if any(i["import_id"] == "IMP-002" for i in read(project.runs / "imports.csv")) else "waiting; nothing imported"
    text = ["# IMP-002: field mapping and check", "", f"- File: `{file.name}`, SHA-256 `{sources.fingerprint(file)[:16]}`", f"- State of IMP-002: {state}", f"- Reviewer: {ready['reviewer']}. Date: {ready['date']}. Approved for import: {ready['approved']}", f"- Answers in the file: {len(answers)} cells, {sum(a['origin'].startswith('already') for a in answers)} of them already stood in the registered workbook and need your check", f"- Issues: {len(issues)}, of which {sum(i['blocks_import'] == 'yes' for i in issues)} would stop an import", "",
            "This report imports nothing. The registered workbook, its sheets and its notes are unchanged.", "", "## Fields", "", workrun.markdown(columns), "", "## Answers", "", workrun.markdown(answers), "", "## Issues", "", workrun.markdown(issues) if issues else "None.", ""]
    return w.finish({"imp002_field_mapping": columns, "imp002_answers": answers, "imp002_issues": issues}, "imp002_report.md", text)
