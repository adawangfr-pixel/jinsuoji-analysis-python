"""Module 4. Original highlights, notes and red text. Historical evidence: read, located, never changed.
Input: data/track_a/original_markings_register.csv and the original files. Output: validation rows and passage links.
Same record, same text and known place are three questions; they are never reported as one."""
import re

def _clean(text, language):
    return re.sub(r"\s+", " " if language == "en" else "", text).strip()


def _pdf_text(page, annot, language):
    """Text under one PDF highlight, read from its corner points."""
    import pymupdf
    out = ""
    words = page.get_text("words") if language == "en" else None
    v = annot.vertices
    for q in range(0, len(v), 4):
        xs, ys = [p[0] for p in v[q:q + 4]], [p[1] for p in v[q:q + 4]]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        inside = lambda b: x0 - 1 <= (b[0] + b[2]) / 2 <= x1 + 1 and y0 <= (b[1] + b[3]) / 2 <= y1
        if words is not None:
            out += " ".join(w[4] for w in words if inside(w)) + " "
        else:
            d = page.get_text("rawdict", clip=pymupdf.Rect(x0 - 1, y0 - 3, x1 + 1, y1 + 3))
            out += "".join(c["c"] for b in d["blocks"] for l in b.get("lines", []) for s in l["spans"] for c in s["chars"] if inside(c["bbox"]))
    return _clean(out, language)


COLOURS = {(1.0, .82, 0.0): "yellow", (.22, .9, 1.0): "cyan", (0.0, 0.0, 1.0): "blue", (.9, .13, .22): "red", (1.0, 0.0, 0.0): "red",
           (1.0, .44, .01): "orange", (1.0, .5, .62): "pink", (0.0, .75, 1.0): "light blue", (1.0, 1.0, 1.0): "white"}


def _day(info):
    d = info.get("creationDate") or info.get("modDate") or ""
    return f"{d[2:6]}-{d[6:8]}-{d[8:10]}" if d.startswith("D:") else ""


def read_pdf_marks(path, prefix, language):
    import pymupdf
    marks, n = {}, 0
    with pymupdf.open(path) as d:
        for page in d:
            for a in page.annots():
                n += 1
                marks[f"{prefix}-{n:03d}"] = dict(unit=page.number + 1, text=_pdf_text(page, a, language) if a.type[0] in (8, 9) else "",
                                                  note=(a.info["content"] or "").replace("\r", " / "),
                                                  marking_type=f"PDF {a.type[1].lower()}", colour=COLOURS.get(tuple(round(v, 2) for v in a.colors["stroke"] or ()), "unknown"),
                                                  date=_day(a.info), user=a.info["title"] or "")
    return marks


def read_docx_marks(path):
    """Continuous red or highlighted runs, in document order."""
    import docx
    runs, cur = [], None
    for n, p in enumerate(docx.Document(path).paragraphs, 1):
        for r in p.runs:
            if not r.text.strip():
                continue
            red = bool(r.font.color and r.font.color.type and str(r.font.color.rgb) == "FF0000")
            kind = "highlight" if r.font.highlight_color else "red text" if red else None
            if cur and (kind, n) == (cur["kind"], cur["unit"]):
                cur["text"] += r.text
                continue
            if cur:
                runs.append(cur)
            cur = dict(kind=kind, unit=n, text=r.text, note="") if kind else None
    if cur:
        runs.append(cur)
    return [r | dict(text=_clean(r["text"], "zh"), marking_type=f"Word {r['kind']}", colour="red" if r["kind"] == "red text" else "yellow", date="", user="") for r in runs]


def _locate(x, unit, text):
    """Where the marked text stands. Looks on the marked page (and the next, for text that runs over), then counts it in the whole document.
    Returns span, status, places on the page, places in the document. Nothing is guessed: several places on a page give no span."""
    if not text:
        return None, "unlocated", 0, 0
    whole = [m.start() for m in re.finditer(f"(?={re.escape(text)})", x.normal.text)]
    near = (unit, unit + 1) if x.unit_kind == "page" else (unit,)
    hits = [i for i in whole if x.labels[x.normal.positions[i][0]] in near and x.labels[x.normal.positions[i + len(text) - 1][0]] in near]
    if len(hits) == 1:
        return (hits[0], hits[0] + len(text)), "unique_document_location" if len(whole) == 1 else "unique_page_location", 1, len(whole)
    return None, "ambiguous_on_page" if hits else "unlocated", len(hits), len(whole)


def compare_record(r, m):
    """Fields of the register entry that differ from the mark in the file. An empty list means the same mark."""
    if not m:
        return ["mark not found in the file"]
    location = f"PDF p.{m['unit']}" if r["location"].startswith("PDF") else f"{r['source_file'][:-5]}, para {m['unit']}"
    now = dict(location=location, marking_type=m["marking_type"], colour=m["colour"], date_in_file=m["date"], user_in_file=m["user"], original_note=m["note"])
    return [k for k, v in now.items() if r[k].strip() != v.strip()]


def compare_text(r, text):
    """How far the marked text can be compared with the register, which keeps the whole text only for shorter marks."""
    start, end, stored = r["marked_text_start"].strip(), r["marked_text_end"].strip(), int(r["marked_text_length"])
    if not start and not text:
        return "no_comparable_text", "The mark covers no text"
    if not end:
        return ("exact_match", "Whole text compared") if text == start else ("mismatch", "Whole text compared")
    # The register counted one space at the edge of each English mark
    if text.startswith(start) and text.endswith(end) and 0 <= stored - len(text) <= 1:
        return "partial_match", f"Start, end and length agree; {len(text) - len(start) - len(end)} characters in the middle are not in the register"
    return "mismatch", "Start, end or length differs"


def validate(register, extractions, paths):
    """One row per registered mark with three separate results: same record, same text, known place."""
    found = {}
    for rel, x in extractions.items():
        if rel.endswith(".pdf") and x.source_id in ("JSJ-PDF", "GC-PDF"):
            found |= read_pdf_marks(paths[rel], "M-JSJ" if x.source_id == "JSJ-PDF" else "M-GC", x.language)
    names = {r["source_file"] for r in register}
    n = 0
    for rel, x in extractions.items():
        if rel.endswith(".docx") and rel.rsplit("/", 1)[-1] in names:
            for m in read_docx_marks(paths[rel]):
                n += 1
                found[f"M-YN-{n:03d}"] = m
    by_name = {rel.rsplit("/", 1)[-1]: x for rel, x in extractions.items()}
    rows = []
    for r in register:
        x, m = by_name[r["source_file"]], found.get(r["marking_id"])
        text = m["text"] if m else ""
        differ = compare_record(r, m)
        match, basis = compare_text(r, text)
        span, status, page, document = _locate(x, m["unit"], text) if m else (None, "unlocated", 0, 0)
        reason = {"unique_document_location": "Found once in the document", "unique_page_location": f"Found once on the marked page, {document} times in the document",
                  "ambiguous_on_page": f"Found {page} times at the marked page; the place is left open"}.get(status, "The mark covers no text" if not text else "Text not found at the marked page")
        rows.append(r | dict(track="A", source_id=x.source_id, marked_text_full=text, register_match="no" if differ else "yes", register_fields_different="; ".join(differ) or "none",
                             text_match=match, text_match_basis=basis, location_status=status, location_basis=reason,
                             char_start=span[0] if span else "", char_end=span[1] if span else "", authorship_status="awaiting_confirmation"))
    return rows


def sample_position(marks, links):
    """Whether each mark touches a validation passage. Without a known place the question stays open."""
    inside = {l["marking_id"] for l in links}
    return [m | dict(validation_sample="overlaps a sample passage" if m["marking_id"] in inside else "outside the sample" if m["char_start"] != "" else "position unknown") for m in marks]


def summary(marks):
    """Counts for the three results, kept in separate rows. No combined success figure."""
    values = {"register_match": ("yes", "no"), "text_match": ("exact_match", "partial_match", "no_comparable_text", "mismatch"),
              "location_status": ("unique_document_location", "unique_page_location", "ambiguous_on_page", "unlocated"),
              "validation_sample": ("overlaps a sample passage", "outside the sample", "position unknown")}
    sources = ("JSJ-PDF", "GC-PDF", "YN-DOCX")
    return [dict(question=q, result=v) | {s: sum(m[q] == v and m["source_id"] == s for m in marks) for s in sources} | dict(all_markings=sum(m[q] == v for m in marks)) for q, vs in values.items() for v in vs]


def link(marks, spans, id_field):
    """Every overlap between markings and spans of the same file. Many-to-many; partial overlaps kept."""
    out = []
    for m in marks:
        if m["char_start"] == "":
            continue
        a, b = m["char_start"], m["char_end"]
        for s in spans:
            if s["relative_path"].rsplit("/", 1)[-1] != m["source_file"]:
                continue
            lo, hi = max(a, s["char_start"]), min(b, s["char_end"])
            if lo < hi:
                rel = "marking_contains_passage" if a <= s["char_start"] and b >= s["char_end"] else \
                      "passage_contains_marking" if a >= s["char_start"] and b <= s["char_end"] else "partial_overlap"
                out.append({"marking_id": m["marking_id"], id_field: s[id_field], "overlap_start": lo, "overlap_end": hi, "relation": rel})
    return out
