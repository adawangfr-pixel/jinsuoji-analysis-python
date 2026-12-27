"""The complete literary texts on the researcher's own computer: rebuild them, check them, look places up.
Everything here is written to `local/`, which is never packaged and never published."""
from collections import defaultdict
from dataclasses import dataclass, field, replace
import csv
import json
import re
from . import fullcorpus, segment, sources
from .tables import read

BASE = "RUN-C002"                      # the approved segmentation; every later run refers to its passages


class LocalTextError(RuntimeError):
    pass


def folder(project):
    return project.root / "local"


def passages_path(project):
    """The stored passages of the approved segmentation, wherever they are on this computer; None if absent."""
    for p in (project.root / "outputs" / BASE / "full_text" / "passages.csv", folder(project) / BASE / "passages.csv"):
        if p.exists():
            return p
    return None


def registered_fingerprint(project):
    return json.loads((project.root / "outputs" / BASE / "run_metadata.json").read_text(encoding="utf-8"))["passages_sha256"]


def prepare(project):
    """Rebuild the passages of RUN-C002 from the originals. The file must be identical to the approved one, byte for byte."""
    have = passages_path(project)
    if have:
        if sources.fingerprint(have) != registered_fingerprint(project):
            raise LocalTextError(f"{have} differs from the approved passages. Delete it and run `prepare-text` again")
        return have, "already present and unchanged"
    if any(r["result"] != "unchanged" for r in sources.verify_originals(project)):
        raise LocalTextError("Add your original files first: `setup ARCHIVE --dissertation FILE`")
    # Settings of the approved run, not of today: later search variants would add warnings that RUN-C002 does not have.
    project = replace(project, settings=json.loads((project.root / "outputs" / BASE / "run_metadata.json").read_text(encoding="utf-8"))["settings"])
    loaded = segment.load(project)
    printed, begin, _, _, _, table = segment.chapters(project, loaded)
    missing = [(r["file_word"], r["position_word"], r["characters_pdf"] - r["characters_word"]) for r in table if r["characters_pdf"] - r["characters_word"] >= 6]
    rows, _, _ = segment.inventory(project, loaded, printed, begin, missing)
    new = segment.assign_ids(rows, read(project.track_b / "corpus_ids.csv"), BASE, "")
    if new:
        raise LocalTextError(f"{len(new)} passages do not have a permanent ID. The texts or the settings differ from the approved ones")
    path = folder(project) / BASE / "passages.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fullcorpus.COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    if sources.fingerprint(path) != registered_fingerprint(project):
        path.unlink()
        raise LocalTextError("The rebuilt passages differ from the approved ones. Check that the installed packages match requirements.txt")
    return path, "rebuilt; identical to the approved passages"


@dataclass
class Corpus:
    """All passages with quick access by ID, by position and by text version."""
    rows: list
    by_id: dict = field(default_factory=dict)
    sentences: dict = field(default_factory=lambda: defaultdict(list))      # source ID -> sentences in order

    def __post_init__(self):
        for r in self.rows:
            self.by_id[r["passage_id"]] = r
            if r["level"] == "sentence":
                self.sentences[r["source_id"]].append(r)
        self._place = {r["passage_id"]: (r["source_id"], n) for rs in self.sentences.values() for n, r in enumerate(rs)}

    @staticmethod
    def version(row):
        """Registered text version, for example AT-JSJ-1."""
        return row["text_version"].split("; ")[1]

    def around(self, passage_id, step):
        """The sentence before (-1) or after (+1) in the same source; None at the edge."""
        source, n = self._place[passage_id]
        rows = self.sentences[source]
        return rows[n + step] if 0 <= n + step < len(rows) else None

    def at(self, version, start, end, source=None):
        """The sentence that holds these characters of a text version."""
        for s, rows in self.sentences.items():
            if source in (None, s):
                for r in rows:
                    if self.version(r) == version and int(r["start_offset"]) <= start and end <= int(r["end_offset"]):
                        return r
        return None


def load(project):
    path = passages_path(project)
    if not path:
        raise LocalTextError("The complete texts are not on this computer yet. Run `prepare-text` first")
    if sources.fingerprint(path) != registered_fingerprint(project):
        raise LocalTextError(f"{path} was changed. Delete it and run `prepare-text` again")
    return Corpus(read(path))


def look_up(project, wanted):
    """A passage ID (FC-...), or a text position such as AT-JSJ-1:7767-7769. Returns readable lines."""
    corpus = load(project)
    m = re.fullmatch(r"(AT-.+):(\d+)-(\d+)", wanted)
    row = corpus.at(m[1], int(m[2]), int(m[3])) if m else corpus.by_id.get(wanted)
    if not row:
        raise LocalTextError(f"Nothing found for {wanted}")
    text = row["normalised_text"]
    if m:
        a, b = int(m[2]) - int(row["start_offset"]), int(m[3]) - int(row["start_offset"])
        text = text[:a] + "【" + text[a:b] + "】" + text[b:]
    lines = [f"{k}: {row[k]}" for k in ("passage_id", "level", "source_id", "text_version", "start_offset", "end_offset", "page_reference", "chapter_reference", "research_scene", "extraction_warning", "provenance")]
    if row["level"] == "sentence":
        near = [corpus.around(row["passage_id"], k) for k in (-1, 1)]
        return lines + [f"before: {near[0]['normalised_text'] if near[0] else '(beginning)'}", f"TEXT:   {text}", f"after:  {near[1]['normalised_text'] if near[1] else '(end)'}"]
    return lines + [f"TEXT: {text}"]


def same_texts(project):
    """Source records whose complete literary text is the same, letter for letter. Found by comparison, not by file name."""
    texts = {s: sources.text_fingerprint(re.sub(r"\s", "", "".join(r["normalised_text"] for r in rows))) for s, rows in load(project).sentences.items()}
    groups = defaultdict(list)
    for s, f in texts.items():
        groups[f].append(s)
    return [dict(text_sha256=f, source_ids="; ".join(g), records=len(g), result="same text in several records" if len(g) > 1 else "text of its own") for f, g in groups.items()]
