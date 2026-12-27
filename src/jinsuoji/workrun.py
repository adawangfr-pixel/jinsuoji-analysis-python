"""Small helper for the new output runs (V: versions, R: reports, I: IMP-002 checks).
Each run gets a new folder. Nothing that exists is written again, and protected files are checked before and after."""
import datetime
import json
import platform
from importlib.metadata import version as installed
from . import __version__, protection, sources
from .pipeline import PACKAGES
from .tables import check_schema, write_report


def next_id(project, letter):
    n = 1
    while (project.root / "outputs" / f"RUN-{letter}{n:03d}").exists():
        n += 1
    return f"RUN-{letter}{n:03d}"


def markdown(rows):
    if not rows:
        return "No rows."
    cell = lambda v: str(v).replace("|", "/").replace("\n", " ")
    return "\n".join(["| " + " | ".join(rows[0]) + " |", "| " + " | ".join("---" for _ in rows[0]) + " |", *("| " + " | ".join(cell(v) for v in r.values()) + " |" for r in rows)])


class start:
    def __init__(self, project, letter, stage, run_id=None, date=None):
        project.require_stage(stage)
        self.project, self.stage = project, stage
        self.run_id = run_id or next_id(project, letter)
        self.date = date or datetime.date.today().isoformat()
        self.folder = project.root / "outputs" / self.run_id
        if self.folder.exists():
            raise FileExistsError(f"{self.run_id} already exists; choose a new run ID")
        protection.stop_if_changed(project)

    def finish(self, named, report_name, lines, **more):
        """Write the tables, the report and the provenance record. Returns (folder, tables, problems)."""
        spec, problems = self.project.table("schemas_v1"), []
        for k, rows in named.items():
            problems += check_schema(rows, spec, k)
        self.folder.mkdir(parents=True)
        for k, rows in named.items():
            write_report(self.folder / f"{k}.csv", rows, [s["column"] for s in spec if s["table"] == k])
        head = [f"- Run: {self.run_id}", f"- Date: {self.date}", f"- Programme version: {__version__}", ""]
        (self.folder / report_name).write_text("\n".join(lines[:2] + head + lines[2:]), encoding="utf-8")
        protection.stop_if_changed(self.project)
        root = self.project.root
        inputs = [p for d in ("config", "data/annotations/v1", "data/track_a", "data/track_b", "data/runs", "derived") for p in sorted((root / d).rglob("*")) if p.is_file() and "__pycache__" not in p.parts]
        meta = dict(run_id=self.run_id, stage=self.stage, date=self.date, programme_version=__version__, python_version=platform.python_version(), packages={p: installed(p) for p in PACKAGES}, problems=problems, search_was_run=False, author_decisions_written=0,
                    inputs_sha256={p.relative_to(root).as_posix(): sources.fingerprint(p) for p in inputs}, results_sha256={p.name: sources.fingerprint(p) for p in sorted(self.folder.glob("*")) if p.is_file()}) | more
        (self.folder / "run_metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return self.folder, named, problems
