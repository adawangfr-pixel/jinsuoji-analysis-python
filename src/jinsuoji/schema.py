"""Schema migrations. New tables only: an existing file is never rewritten, and nothing is moved.
The SQL file is the formal definition; the project itself keeps its tables as CSV."""
import csv
import sqlite3
from .tables import read, header

MIGRATION = "001_stage5_additive.sql"
PLACE = {"corpus_sources": "config", "candidate_terms": "config", "figure_markers": "config", "name_pairs": "config",
         "corpus_ids": "data/track_b", "corpus_links": "data/track_b", "span_reviews": "data/track_b", "alignment_reviews": "data/track_b",
         "example_records": "data/track_a"}
LATER = {"example_records"}                    # created only by tracka.add_examples, never by `migrate`
REVIEWS = ("span_reviews", "alignment_reviews")
EXISTING = {"sources": ("config", "file_id"), "categories": ("config", "category_code"), "lexicon": ("config", "lexicon_id"),
            "runs": ("data/runs", "run_id"), "imports": ("data/runs", "import_id"), "additions_log": ("data/track_a", "addition_id")}


def definition(project):
    return (project.root / "migrations" / MIGRATION).read_text(encoding="utf-8")


def _database(project):
    """Temporary database: the referenced existing tables, then the migration."""
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys = ON")
    for t, (folder, key) in EXISTING.items():
        cols = header(project.root / folder / f"{t}.csv")
        db.execute(f"CREATE TABLE {t} (" + ", ".join(f'"{c}" TEXT' + (" PRIMARY KEY" if c == key else "") for c in cols) + ")")
    db.executescript(definition(project))
    return db


def columns(project):
    db = _database(project)
    return {t: [r[1] for r in db.execute(f"PRAGMA table_info({t})")] for t in PLACE}


def apply(project):
    """Create the approved tables that do not exist yet, with a header and no rows. Returns the names created."""
    done = []
    for t, cols in columns(project).items():
        p = project.root / PLACE[t] / f"{t}.csv"
        if t in LATER or p.exists():
            continue
        with open(p, "x", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerow(cols)
        done.append(t)
    return done


def check(project):
    """Load every table under the rules of the migration. Returns a list of violations."""
    db, bad = _database(project), []
    for t, folder in [(t, f) for t, (f, _) in EXISTING.items()] + list(PLACE.items()):
        p = project.root / folder / f"{t}.csv"
        if not p.exists():
            continue
        if t in PLACE and header(p) != columns(project)[t]:
            bad.append(f"{t}: columns differ from the migration")
            continue
        for n, r in enumerate(read(p), 2):
            try:
                db.execute(f"INSERT INTO {t} ({', '.join(chr(34) + c + chr(34) for c in r)}) VALUES ({', '.join('?' * len(r))})", [v or None for v in r.values()])
            except sqlite3.IntegrityError as e:
                bad.append(f"{t} row {n}: {e}")
    return bad
