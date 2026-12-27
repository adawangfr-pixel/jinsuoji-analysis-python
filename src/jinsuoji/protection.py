"""The files that must never change, and the check that they did not.
`fixed`: the whole file stays as it is. `grows`: rows may be added at the end; the registered beginning must stay."""
import csv
import hashlib
from . import sources
from .tables import read

LIST = "protected_files_v1.csv"
FIXED_FOLDERS = ("outputs/RUN-S005", "outputs/RUN-S006", "outputs/RUN-C001", "outputs/RUN-C002", "outputs/RUN-C003", "outputs/RUN-C004", "outputs/RUN-C005", "outputs/RUN-C006", "outputs/RUN-C007", "outputs/RUN-C008", "derived/unique_text_statistics_C006-C008", "review/stage5D", "review/stage5G", "review/submissions", "review/pending", "data/track_a", "data/legacy")
FIXED_FILES = ("config/dictionary_v1.json", "config/dictionary_v1_1.json", "config/dictionary_v1_2.json", "config/sources.csv", "config/categories.csv", "config/lexicon.csv", "config/schemas.csv", "migrations/001_stage5_additive.sql", "data/annotations/v1/units.csv")
GROWING = ("review/author_acceptance_log.csv", "data/runs/runs.csv", "data/runs/imports.csv", "data/runs/import_events.csv")


class ProtectionError(RuntimeError):
    pass


def wanted(project):
    """(relative path, rule) of every file to protect. Complete texts are left out: they are not in the package and have their own check."""
    root, out = project.root, []
    for d in FIXED_FOLDERS:
        out += [(p.relative_to(root).as_posix(), "fixed") for p in sorted((root / d).rglob("*")) if p.is_file() and not {"full_text", "__pycache__"} & set(p.parts)]
    return out + [(f, "fixed") for f in FIXED_FILES] + [(f, "grows") for f in GROWING]


def register(project):
    """Written once. A registered list is never replaced."""
    path = project.integrity / LIST
    with open(path, "x", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "rule", "bytes", "sha256"])
        for name, rule in wanted(project):
            p = project.root / name
            w.writerow([name, rule, p.stat().st_size, sources.fingerprint(p)])
    return path


def check(project):
    rows = []
    for r in read(project.integrity / LIST):
        p = project.root / r["file"]
        if not p.exists():
            result = "MISSING"
        else:
            data = p.read_bytes()
            result = "unchanged" if hashlib.sha256(data[:int(r["bytes"])] if r["rule"] == "grows" else data).hexdigest() == r["sha256"] else "CHANGED"
        rows.append(dict(file=r["file"], rule=r["rule"], result=result))
    return rows


def stop_if_changed(project):
    bad = [r["file"] for r in check(project) if r["result"] != "unchanged"] + [r["file"] for t in (sources.verify_track_a(project), sources.verify_history(project)) for r in t if r["result"] == "CHANGED"]
    bad += [r["relative_path"] for r in sources.verify_originals(project) if r["result"] == "CHANGED"]
    if bad:
        raise ProtectionError(f"{len(bad)} protected files were changed or are missing, first: {bad[0]}. Nothing was written")
