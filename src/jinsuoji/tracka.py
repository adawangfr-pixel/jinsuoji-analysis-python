"""The only way into Track A: a new table with approved records, one entry in the additions log, and nothing else.
Existing tables are never opened for writing, except that the log grows by one row."""
import csv
from . import schema, sources
from .tables import read, header, ProtectedTableError


def add_examples(project, rows, approval):
    """Create example_records with the approved rows. A second call changes nothing and only checks that the content is the same."""
    aid, target = approval["addition_id"], project.track_a / "example_records.csv"
    if aid not in project.settings["track_a"]["approved_additions"]:
        raise ProtectedTableError(f"{aid} is not an approved addition")
    cols = schema.columns(project)["example_records"]
    rows = [{c: str(r.get(c, "")) for c in cols} | {"addition_id": aid} for r in rows]
    if target.exists():
        if read(target) != rows:
            raise ProtectedTableError("example_records exists with other content; a correction needs a new approved addition")
        return "already added"
    if any(r["result"] != "unchanged" for r in sources.verify_track_a(project)):
        raise ProtectedTableError("Track A differs from its manifest")
    log, manifest = project.track_a / "additions_log.csv", project.integrity / "track_a_manifest.csv"
    if any(r["addition_id"] == aid for r in read(log)):
        raise ProtectedTableError(f"{aid} is already in the additions log")
    with open(target, "x", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows(rows)
    before = log.read_bytes()
    with open(log, "a", encoding="utf-8", newline="") as f:
        if not before.endswith(b"\n"):
            f.write("\r\n")
        csv.DictWriter(f, header(log)).writerow(dict(addition_id=aid, file="track_a/example_records.csv", record_id=f"{rows[0]['example_record_id']} to {rows[-1]['example_record_id']}", change=f"new table with {len(rows)} records; no earlier table or row changed",
                                                     approved_by=approval["approved_by"], approved_on=approval["approved_on"], sha256_before="file did not exist", sha256_after=sources.fingerprint(target)))
    if not log.read_bytes().startswith(before):
        raise ProtectedTableError("Earlier rows of the additions log changed")
    listed = {r["file"]: r["sha256"] for r in read(manifest)} | {p.name: sources.fingerprint(p) for p in (log, target)}
    with open(manifest, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "sha256"])
        w.writerows(sorted(listed.items()))
    return "added"
