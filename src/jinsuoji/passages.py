"""Module 3. Passages and their provenance. Every passage maps to a page or paragraph of one file.
Input: data/track_b/passages.csv (sample windows) and extractions. Output: passage and segment inventories."""
import re
from .extract import paragraph_index
from .tables import NA

_END = {"zh": re.compile(r"[^。！？]*[。！？]+[”’」』]*|[^。！？]+$"),
        "en": re.compile(r".*?[.!?]+[\"”’')]*(?=\s|$)|.+$", re.S)}


def unit_start(x, unit_index):
    """Normalised offset at which a page or paragraph begins."""
    for i, (u, _) in enumerate(x.normal.positions):
        if u == unit_index:
            return i
    raise ValueError(f"No text in unit {unit_index}")


def bounds(window, x):
    """Start and end in the file's normalised text. Chapter files store offsets inside one paragraph."""
    base = unit_start(x, x.labels.index(int(window["paragraph"]))) if window["offset_base"] == "chapter_paragraph" else 0
    return base + int(window["char_start"]), base + int(window["char_end"])


def extraction_for(window, extractions):
    return next(x for x in extractions.values()
                if x.source_id == window["source_id"] and x.relative_path.rsplit("/", 1)[-1] == window["file_name"])


def original_text(x, start, end):
    """Untouched raw text behind a normalised span, line breaks included."""
    (u1, r1), (u2, r2) = x.normal.raw_span(start, end)
    if u1 == u2:
        return x.raw[u1][r1:r2 + 1]
    return x.raw[u1][r1:] + "".join(x.raw[u1 + 1:u2]) + x.raw[u2][:r2 + 1]


def build(windows, extractions, sources, issues):
    """One row per passage. Fails loudly if stored text and extracted text disagree."""
    text_id = {s["relative_path"]: s["analytical_text_id"] for s in sources}
    rows = []
    for w in windows:
        x = extraction_for(w, extractions)
        a, b = bounds(w, x)
        text = x.normal.text[a:b]
        near = [k["issue_id"] for k in issues if k["source_id"] == x.source_id and k["char_position"] != "not_located" and a <= int(k["char_position"]) <= b]
        (u1, r1), (u2, r2) = x.normal.raw_span(a, b)
        status = "TEXT_DIFFERS" if text != w["text"] else "known_issue: " + ", ".join(near) if near else "ok"
        page = x.unit_kind == "page"
        rows.append(dict(passage_id=w["passage_id"], track=w["track"], source_id=x.source_id, relative_path=x.relative_path,
                         analytical_text_id=text_id[x.relative_path], version=w["version"], language=x.language,
                         chapter=w["chapter"], scene=w["scene_label"], page_start=x.labels[u1] if page else NA,
                         page_end=x.labels[u2] if page else NA,
                         paragraph_index=paragraph_index(x, a), paragraph_basis="Word paragraph" if x.unit_kind == "paragraph" else "detected from layout",
                         char_start=a, char_end=b, raw_start=f"{x.labels[u1]}:{r1}", raw_end=f"{x.labels[u2]}:{r2 + 1}",
                         original_text=original_text(x, a, b), normalised_text=text, extraction_status=status, note=w["note"]))
    return rows


def segments(passage_rows):
    """Sentence segments inside each passage. Their boundaries are the programme's own."""
    out = []
    for p in passage_rows:
        n = 0
        for m in _END[p["language"]].finditer(p["normalised_text"]):
            t = m.group()
            a = m.start() + len(t) - len(t.lstrip())
            if not t.strip():
                continue
            n += 1
            out.append(dict(segment_id=f"{p['passage_id']}-S{n:02d}", passage_id=p["passage_id"], source_id=p["source_id"], relative_path=p["relative_path"],
                            char_start=p["char_start"] + a, char_end=p["char_start"] + m.end(), text=t.strip()))
    return out
