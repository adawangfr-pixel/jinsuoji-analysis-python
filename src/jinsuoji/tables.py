"""CSV reading and writing. History tables can only grow; Track A cannot be written at all."""
import csv
from pathlib import Path

NA = "not_available"
HISTORY = {
    "metaphor": ("metaphor_decisions", "decision_id", "MD"),
    "category": ("semantic_tags", "tag_event_id", "ST"),
    "interpretation": ("interpretations", "interpretation_event_id", "IN"),
    "progress": ("review_progress", "review_event_id", "RP"),
    "span": ("span_decisions", "span_decision_id", "SD"),
}


class ProtectedTableError(RuntimeError):
    pass


def _guard(path):
    if "track_a" in Path(path).parts:
        raise ProtectedTableError(f"Track A is frozen: {path}")


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def header(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return next(csv.reader(f))


def write_report(path, rows, columns=None):
    """Write a new output table. Never used for data/ tables."""
    _guard(path)
    path = Path(path)
    if "outputs" not in path.parts:
        raise ProtectedTableError(f"Reports belong in an outputs folder: {path}")
    columns = columns or (list(rows[0]) if rows else ["note"])
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, columns)
        w.writeheader()
        w.writerows(rows)


def append(path, rows, columns=None):
    """Add rows to the end of a table. Existing bytes are never touched."""
    _guard(path)
    path = Path(path)
    if not rows:
        return
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerow(columns or list(rows[0]))
    cols = header(path)
    unknown = set(rows[0]) - set(cols)
    if unknown:
        raise ValueError(f"Columns not in {path.name}: {sorted(unknown)}")
    with open(path, "a", encoding="utf-8", newline="") as f:
        csv.DictWriter(f, cols, restval="").writerows(rows)


def current(rows, key):
    """Latest row of each chain: rows that no later row replaces."""
    replaced = {r["supersedes"] for r in rows if r["supersedes"]}
    return [r for r in rows if r[key] not in replaced]


def check_schema(rows, schema, table):
    """Compare rows with the data dictionary. Returns a list of problems."""
    spec = [s for s in schema if s["table"] == table]
    problems = []
    if not spec:
        return [f"{table}: not in the data dictionary"]
    if rows and list(rows[0]) != [s["column"] for s in spec]:
        problems.append(f"{table}: columns differ from the data dictionary")
    for n, r in enumerate(rows, 2):
        for s in spec:
            v = r.get(s["column"], "")
            if s["required"] == "yes" and v in ("", None):
                problems.append(f"{table} row {n}: {s['column']} is blank")
            allowed = [a for a in s["allowed_values"].split("; ") if a]
            if v and allowed and v not in allowed:
                problems.append(f"{table} row {n}: {s['column']} = {v}")
    return problems
