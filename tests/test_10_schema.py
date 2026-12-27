import csv
import pytest
from jinsuoji import schema
from jinsuoji.config import ScopeError
from jinsuoji.tables import header, read


def test_new_tables_match_the_migration_and_hold_no_violation(project):
    assert schema.check(project) == []
    for t, cols in schema.columns(project).items():
        p = project.root / schema.PLACE[t] / f"{t}.csv"
        assert p.exists() and header(p) == cols


def test_only_the_expected_tables_are_filled(project):
    filled = {t for t in schema.PLACE if read(project.root / schema.PLACE[t] / f"{t}.csv")}
    assert filled == {"corpus_sources", "corpus_ids", "corpus_links", "example_records"}
    assert {r["record_type"] for r in read(project.track_b / "corpus_ids.csv")} == {"passage"}


def test_migration_never_rewrites_a_table(project):
    p = project.config / "corpus_sources.csv"
    before = p.read_bytes()
    assert schema.apply(project) == [] and p.read_bytes() == before
    (project.config / "name_pairs.csv").unlink()
    assert schema.apply(project) == ["name_pairs"]
    (project.track_a / "example_records.csv").unlink()
    assert schema.apply(project) == []          # Track A is never filled by a migration


def test_migration_only_creates_new_tables(project):
    sql = "\n".join(l.split("--")[0] for l in schema.definition(project).upper().splitlines())
    assert not any(w in sql for w in ("DROP ", "ALTER ", "DELETE ", "UPDATE ", "INSERT "))


def add(path, row):
    with open(path, "a", encoding="utf-8", newline="") as f:
        csv.writer(f).writerow(row)


def test_wrong_rows_are_found(project):
    add(project.track_b / "span_reviews.csv", ["SR-1", "FS-001", 1, "IMP-999", "confirm"] + [""] * 8 + ["reason", "Ada", "2027-01-01", ""])
    add(project.config / "candidate_terms.csv", ["CT-1", "月亮", "zh", "NOT_A_CATEGORY", "newly_proposed", "", "new", "", "r", "proposed", "", ""])
    add(project.config / "figure_markers.csv", ["FM-1", "像", "zh", "像", "simile", "", "yes"])
    add(project.config / "figure_markers.csv", ["FM-2", "像", "zh", "像", "simile", "", "yes"])
    bad = schema.check(project)
    assert len(bad) == 3 and sum("FOREIGN KEY" in b for b in bad) == 2 and sum("UNIQUE" in b for b in bad) == 1


def test_later_stages_are_closed(project):
    for s in ("5A", "5B", "5C", "5D", "5F", "5G", "5H", "annotation"):      # 5F, 5H and annotation: opened by the author's master task
        project.require_stage(s)
    with pytest.raises(ScopeError):
        project.require_stage("5E")
