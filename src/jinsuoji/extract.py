"""Module 2a. Text extraction for PDF, DOCX, RTF and plain text. Originals are opened read-only.
Page notes and highlights are kept apart from the literary text, and nothing missing is filled in."""
import re
import unicodedata
from dataclasses import dataclass, field
from .normalise import normalise, analytical, NormalText


@dataclass
class Extraction:
    source_id: str
    relative_path: str
    language: str
    unit_kind: str                         # page, paragraph or file
    labels: list                           # page or paragraph number per unit
    raw: list                              # raw text per unit
    notes: list = field(default_factory=list)      # (page, note text) from page notes
    normal: NormalText = None
    bounds: tuple = (0, 0)
    paragraph_starts: list = field(default_factory=list)
    errors: list = field(default_factory=list)


def read_pdf(path, first=1, last=None):
    import pymupdf
    labels, raw, notes = [], [], []
    with pymupdf.open(path) as d:
        for n in range(first, (last or len(d)) + 1):
            page = d[n - 1]
            a = page.first_annot
            while a:
                if a.info.get("content", "").strip():
                    notes.append((n, a.info["content"].replace("\r", " / ").strip()))
                a = page.delete_annot(a)   # in memory only; the file is never saved
            labels.append(n)
            raw.append(page.get_text())
    return labels, raw, notes


def read_docx(path):
    import docx
    paragraphs = [p.text for p in docx.Document(path).paragraphs]
    return list(range(1, len(paragraphs) + 1)), paragraphs, []


def read_rtf(path):
    from striprtf.striprtf import rtf_to_text
    with open(path, "rb") as f:
        return [1], [rtf_to_text(f.read().decode("latin-1"), errors="strict")], []


def read_txt(path):
    with open(path, "rb") as f:
        data = f.read()
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return [1], [data.decode(enc)], []
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Unknown text encoding: {path}")


def _paragraph_starts(raw, normal, rule):
    """Normalised offsets where a paragraph begins, from layout. A detection, not a statement by the source."""
    first = {}
    for i, p in enumerate(normal.positions):
        first.setdefault(p, i)
    starts = set()
    for u, text in enumerate(raw):
        pos, fresh, first_line = 0, False, True
        for line in text.split("\n"):
            begins = {"line_starts_with_space": line[:1].isspace(), "line_ends_with_space": fresh,
                      "every_line": True, "every_paragraph": first_line, "not_detected": False}[rule]
            if begins and line.strip():
                j = pos + len(line) - len(line.lstrip())
                if (u, j) in first:
                    starts.add(first[(u, j)])
            if line.strip():
                fresh, first_line = line[-1:].isspace(), False
            pos += len(line) + 1
    return sorted(starts | {0}) if normal.text else []


def extract(path, source, rule):
    """Read one registered file and normalise it by its rule from config/extraction_rules.csv."""
    fmt = source["format"]
    n = lambda k: int(rule[k]) if rule.get(k) else None
    if fmt == "pdf":
        labels, raw, notes = read_pdf(path, n("page_from") or 1, n("page_to"))
        kind = "page"
    else:
        labels, raw, notes = {"docx": read_docx, "rtf": read_rtf, "txt": read_txt}[fmt](path)
        kind = "paragraph" if fmt == "docx" else "file"
    x = Extraction(source["source_id"], source["relative_path"], source["language"], kind, labels, raw, notes)
    x.normal = normalise(raw, source["language"], rule["drop_line_pattern"])
    x.bounds = analytical(x.normal.text, rule["text_start"], rule["text_end"])
    for k in ("text_start", "text_end"):
        if rule[k] and rule[k] not in x.normal.text:
            x.errors.append(f"{k} not found: {rule[k]}")
    x.paragraph_starts = _paragraph_starts(raw, x.normal, rule["paragraph_rule"])
    return x


def unusual_characters(x):
    """Characters that do not belong in running Chinese or English text. Reported, never corrected."""
    out = []
    for i, c in enumerate(x.normal.text):
        cat = unicodedata.category(c)
        odd = c == "\ufffd" or cat in ("Co", "Cn", "Cc") or (x.language == "zh" and (c.isascii() and c.isalnum()))
        if odd:
            u, r = x.normal.positions[i]
            out.append((i, x.labels[u], c, x.normal.text[max(0, i - 8):i + 9]))
    return out


def isolated_symbols(x):
    """Lines of one to four signs without any letter or Chinese character: often specks read by recognition software. Kept in the text and reported."""
    out = []
    dropped = {(u, a) for u, a, *_ in x.normal.excluded}
    for u, raw in enumerate(x.raw):
        pos = 0
        for line in raw.split("\n"):
            t = line.strip()
            if 0 < len(t) <= 4 and (u, pos) not in dropped and not any(c.isalnum() for c in t) and not set(t) & set("“”。，？！…—"):
                out.append((x.labels[u], pos, t))
            pos += len(line) + 1
    return out


def known_issues(x, issues):
    """Locate the suspected gaps and garbled places listed in config/known_issues.csv."""
    rows = []
    for k in issues:
        if k["source_id"] != x.source_id:
            continue
        i = x.normal.text.find(k["before"] + k["after"])
        at = i + len(k["before"]) if i >= 0 else None
        rows.append(dict(issue_id=k["issue_id"], source_id=x.source_id, kind=k["kind"],
                         unit=x.labels[x.normal.positions[at][0]] if at is not None else "not_located",
                         char_position=at if at is not None else "not_located",
                         context=k["before"] + " ‖ " + k["after"], note=k["note"]))
    return rows


def paragraph_index(x, offset):
    """1-based index of the detected paragraph that contains the offset."""
    import bisect
    return bisect.bisect_right(x.paragraph_starts, offset)
