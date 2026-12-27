"""Module 1. Source registration, fingerprints and integrity checks.
Input: config/sources.csv and data/originals. Output: inventory and integrity rows."""
import hashlib
import os
import shutil
import zipfile
from pathlib import Path
from .tables import read, HISTORY, NA


def fingerprint(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def text_fingerprint(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def import_archive(project, archive, dissertation=None):
    """Copy the author's files into data/originals and set them read-only. Existing files are never replaced."""
    wanted = {s["relative_path"]: s for s in project.table("sources")}
    done = []

    def place(rel, reader):
        target = project.originals / rel
        if target.exists():
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        with reader() as src, open(target, "wb") as out:
            shutil.copyfileobj(src, out)
        if fingerprint(target) != wanted[rel]["sha256"]:
            target.unlink()
            raise ValueError(f"Fingerprint differs from the registered one: {rel}")
        os.chmod(target, 0o444)
        done.append(rel)

    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            rel = info.filename.split("/", 1)[-1]
            if not info.is_dir() and rel in wanted:
                place(rel, lambda info=info: z.open(info))
    if dissertation:
        rel = next(s["relative_path"] for s in wanted.values() if s["source_id"] == "DISS")
        place(rel, lambda: open(dissertation, "rb"))
    return done


def path_of(project, source):
    return project.originals / source["relative_path"]


def verify_originals(project):
    """One row per registered file: does it still match its registered fingerprint?"""
    rows = []
    for s in project.table("sources"):
        p = path_of(project, s)
        now = fingerprint(p) if p.exists() else NA
        rows.append(dict(file_id=s["file_id"], source_id=s["source_id"], relative_path=s["relative_path"],
                         registered_sha256=s["sha256"], current_sha256=now,
                         read_only="yes" if p.exists() and not (p.stat().st_mode & 0o222) else "no",
                         result="unchanged" if now == s["sha256"] else "missing" if now == NA else "CHANGED"))
    return rows


def verify_track_a(project):
    rows = []
    listed = {r["file"]: r["sha256"] for r in read(project.integrity / "track_a_manifest.csv")}
    present = {p.name: fingerprint(p) for p in sorted(project.track_a.glob("*.csv"))}
    for name in sorted(set(listed) | set(present)):
        a, b = listed.get(name, NA), present.get(name, NA)
        rows.append(dict(file=name, registered_sha256=a, current_sha256=b, result="unchanged" if a == b else "CHANGED"))
    return rows


def verify_history(project):
    """The first N bytes of each history table must equal the registered baseline (append-only proof)."""
    rows = []
    for r in read(project.integrity / "history_baseline.csv"):
        p = project.data / r["file"]
        head = p.read_bytes()[:int(r["bytes"])] if p.exists() else b""
        ok = hashlib.sha256(head).hexdigest() == r["sha256"]
        rows.append(dict(file=r["file"], baseline_bytes=r["bytes"], current_bytes=p.stat().st_size if p.exists() else 0,
                         result="earlier rows unchanged" if ok else "CHANGED"))
    return rows


def source_inventory(project, texts):
    """File identity and text identity side by side. texts: {relative_path: fingerprint of the analytical text}."""
    groups = {}
    for rel, fp in texts.items():
        groups.setdefault(fp, []).append(rel)
    rows = []
    for s in project.table("sources"):
        fp = texts.get(s["relative_path"], NA)
        twins = [r for r in groups.get(fp, []) if r != s["relative_path"]]
        rows.append({k: s[k] for k in ("file_id", "source_id", "relative_path", "format", "language", "version", "edition",
                                       "research_role", "analytical_text_id", "use_in_stage4", "sha256")}
                    | dict(analytical_text_sha256=fp, identical_text_in="; ".join(twins) or "none"))
    return rows
