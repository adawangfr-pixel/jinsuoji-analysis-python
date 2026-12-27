"""Every test works on a temporary copy. Originals are linked, never copied over or written to."""
import datetime
import os
import shutil
import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from jinsuoji.config import Project  # noqa: E402


def _registered_state(target):
    """Tests start from the registered data, not from decisions the researcher imported later. The real project is not touched."""
    import csv
    with open(ROOT / "data" / "integrity" / "test_state_v1.csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            p = target / r["file"]
            p.write_bytes(p.read_bytes()[:int(r["bytes"])])


def copy_project(target):
    for part in ("config", "review", "migrations"):
        shutil.copytree(ROOT / part, target / part)
    shutil.copytree(ROOT / "data", target / "data", ignore=shutil.ignore_patterns("originals", "legacy"))
    _registered_state(target)
    for f in (ROOT / "data" / "originals").rglob("*"):
        if f.is_file():
            t = target / "data" / "originals" / f.relative_to(ROOT / "data" / "originals")
            t.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.symlink(f, t)
            except OSError:          # Windows without link permission
                shutil.copy2(f, t)
    return Project.load(target)


def pytest_addoption(parser):
    parser.addoption("--no-skips", action="store_true", help="count a skipped test as a failure")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    r = outcome.get_result()
    if r.skipped and item.config.getoption("--no-skips"):
        r.outcome, r.longrepr = "failed", f"skipped although --no-skips was given: {call.excinfo.value}"


def need_originals():
    if not any(p.suffix == ".pdf" for p in (ROOT / "data" / "originals").rglob("*")):
        pytest.skip("original files are not installed; see README, step 2")


_LOCAL_TEXT = []


def local_text():
    """File with the complete passages; None without originals. Rebuilt once in a temporary folder if `prepare-text` was not run yet."""
    from jinsuoji import localtext
    have = localtext.passages_path(Project.load(ROOT))
    if have or not any(p.suffix == ".pdf" for p in (ROOT / "data" / "originals").rglob("*")):
        return have
    if not _LOCAL_TEXT:
        import tempfile
        p = copy_project(Path(tempfile.mkdtemp()))
        (p.root / "outputs" / localtext.BASE).mkdir(parents=True)
        shutil.copy(ROOT / "outputs" / localtext.BASE / "run_metadata.json", p.root / "outputs" / localtext.BASE)
        _LOCAL_TEXT.append(localtext.prepare(p)[0])
    return _LOCAL_TEXT[0]


@pytest.fixture
def project(tmp_path):
    return copy_project(tmp_path)


@pytest.fixture(scope="session")
def run(tmp_path_factory):
    """One complete sample run, shared by the read-only tests."""
    need_originals()
    from jinsuoji import pipeline
    p = copy_project(tmp_path_factory.mktemp("run"))
    folder, named, problems = pipeline.run(p, "TEST-RUN", date="2026-12-26")
    return dict(project=p, folder=folder, tables=named, problems=problems)


@pytest.fixture(scope="session")
def prepared(tmp_path_factory):
    """One complete Stage 5A run, shared by the read-only tests."""
    need_originals()
    from jinsuoji import corpus
    p = copy_project(tmp_path_factory.mktemp("corpus"))
    folder, named, problems = corpus.run(p, "TEST-CORPUS", date="2026-12-26")
    return dict(project=p, folder=folder, tables=named, problems=problems)


@pytest.fixture(scope="session")
def full(tmp_path_factory):
    """Stage 5B and 5C on the complete texts, shared by the read-only tests."""
    need_originals()
    from jinsuoji import counts, fullcorpus
    p = copy_project(tmp_path_factory.mktemp("full"))
    b = fullcorpus.run(p, "TEST-5B", date="2026-12-26")
    c = counts.run(p, "TEST-5C", "TEST-5B", date="2026-12-26")
    texts, pipes, _ = counts.load(p, "TEST-5B")
    return dict(project=p, b_folder=b[0], b=b[1], b_problems=b[2], c_folder=c[0], c=c[1], c_problems=c[2], texts=texts, pipes=pipes)


@pytest.fixture(scope="session")
def texts():
    need_originals()
    from jinsuoji import extract, sources
    p = Project.load(ROOT)
    rules = {r["source_id"]: r for r in p.table("extraction_rules")}
    return {s["relative_path"]: extract.extract(sources.path_of(p, s), s, rules[s["source_id"]]) for s in p.table("sources") if s["use_in_stage4"] == "text"}


@pytest.fixture
def revision(project, tmp_path):
    """Fill the waiting revision workbook with invented answers. Returns a function."""
    from openpyxl import load_workbook

    def make(changes=(), approve=True, name="filled.xlsx"):
        w = load_workbook(ROOT / "review" / "pending" / "jinsuoji_revision_workbook_IMP-002.xlsx", data_only=True)
        g = w["Start Here"]
        g["B6"], g["B8"] = datetime.date(2026, 12, 27), "yes" if approve else None
        for sheet, target, values, where in changes:
            s = w[sheet]
            col = {c.value: c.column for c in s[4]}
            for r in range(5, s.max_row + 1):
                if s.cell(r, 1).value == target and all(s.cell(r, col[k]).value == v for k, v in where.items()):
                    for k, v in values.items():
                        s.cell(r, col[k]).value = v
        w.save(tmp_path / name)
        return tmp_path / name
    return make
