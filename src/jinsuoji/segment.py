"""Stage 5B. Complete texts as chapters, paragraphs and sentences, each with a permanent ID and a way back to the file.
Says where every textual unit comes from. Says nothing about what it means."""
import bisect
import re
from collections import Counter, defaultdict
from . import corpus, extract, language, markings, passages, sources
from .sources import text_fingerprint
from .tables import read, NA

ORDER = {f"第{n}章": i for i, n in enumerate("一 二 三 四 五 六 七 八 九 十 十一 十二 十三 十四 十五".split(), 1)}
CLOSED = {"zh": "。！？”“」』’…：—*", "en": ".!?\"”'’:—"}
LEVELS = {"paragraph": "P", "sentence": "S"}


def _name(rel): return rel.rsplit("/", 1)[-1]


def load(project):
    """Every approved source in reading order: list of (registered file, extraction)."""
    chosen = {r["file_id"]: r for r in project.table("corpus_sources")}
    waiting = [f for f, r in chosen.items() if r["eligibility"] in corpus.USED and r["author_review"] != "approved"]
    if waiting:
        raise ValueError(f"Sources not approved by the author: {', '.join(waiting)}")
    rules = {r["source_id"]: r for r in project.table("extraction_rules")}
    used = [s for s in project.table("sources") if chosen[s["file_id"]]["eligibility"] in corpus.USED]
    used.sort(key=lambda s: (list(project.settings["segmentation"]["paragraphs"]).index(s["source_id"]), ORDER.get(_name(s["relative_path"])[:-5], 0)))
    return [(s, extract.extract(sources.path_of(project, s), s, rules[s["source_id"]])) for s in used]


def indented_lines(path, x, share):
    """Paragraph starts of a PDF: lines set in from the left margin of their page, by position or by spaces."""
    import pymupdf
    first = {}
    for i, p in enumerate(x.normal.positions):
        first.setdefault(p, i)
    starts = {0}
    with pymupdf.open(path) as d:
        for u, label in enumerate(x.labels):
            page = d[label - 1]
            a = page.first_annot
            while a:
                a = page.delete_annot(a)       # in memory only, as in extract.read_pdf
            lines = [(l["bbox"], "".join(s["text"] for s in l["spans"])) for b in page.get_text("dict")["blocks"] if b["type"] == 0 for l in b["lines"]]
            raw = x.raw[u].split("\n")
            if [t for _, t in lines] != raw[:len(lines)]:
                raise ValueError(f"Lines of page {label} cannot be matched to the extracted text")
            wide = sorted(b[2] - b[0] for b, _ in lines)
            full = [b[0] for b, _ in lines if b[2] - b[0] >= 0.97 * wide[int(0.9 * (len(wide) - 1))]]
            margin, pos = sorted(full)[len(full) // 2], 0
            for (b, _), t in zip(lines, raw):
                lead = pos + len(t) - len(t.lstrip())
                if (corpus.HAN.search(t) if x.language == "zh" else t.strip()) and (b[0] > margin + share * page.rect.width or t[:1].isspace()) and (u, lead) in first:
                    starts.add(first[(u, lead)])
                pos += len(t) + 1
    return sorted(starts)


def paragraph_starts(project, s, x):
    """Paragraph starts inside the literary text, and the layout breaks that were not accepted."""
    rule, cfg = project.settings["segmentation"]["paragraphs"][s["source_id"]], project.settings["segmentation"]
    found = indented_lines(sources.path_of(project, s), x, cfg["indent_share"][s["source_id"]]) if rule == "indented_line" else extract._paragraph_starts(x.raw, x.normal, rule)
    a, b = x.bounds
    keep, refused, t = [a], [], x.normal.text
    for q in found:
        if not a < q < b:
            continue
        if s["source_id"] in cfg["check_layout_breaks"] and t[:q].rstrip()[-1] not in CLOSED[x.language]:
            refused.append(dict(source_id=s["source_id"], relative_path=s["relative_path"], position=q, unit=x.labels[x.normal.positions[q][0]], text_before=t[max(a, q - 12):q], text_after=t[q:q + 12], reason="The text before the break does not end a sentence or a speech"))
        else:
            keep.append(q)
    return keep, refused


def sentences(text, lang, abbreviations=()):
    """Offsets of sentences. A sentence ends at 。！？ or . ! ? with the closing marks that follow."""
    guard = "".join(rf"(?<!\b{a})" for a in abbreviations)
    end = re.compile(r"[^。！？]*[。！？]+[”’」』]*|[^。！？]+$") if lang == "zh" else re.compile(rf".*?{guard}[.!?]+[\"”’')]*(?=\s|$)|.+$", re.S)
    out = []
    for m in end.finditer(text):
        t = m.group()
        if not t.strip():
            continue
        a, b = m.start() + len(t) - len(t.lstrip()), m.end() - len(t) + len(t.rstrip())
        if out and not any(c.isalnum() for c in t):
            out[-1] = (out[-1][0], b)              # stray marks alone are not a sentence: they stay with the one before
        else:
            out.append((a, b))
    return out


def original(x, a, b):
    """The untouched text of the file behind a span, line breaks included. Page headers and numbers, listed as exclusions, are left out."""
    (u1, r1), (u2, r2) = x.normal.raw_span(a, b)
    out = []
    for u in range(u1, u2 + 1):
        lo, hi = r1 if u == u1 else 0, r2 + 1 if u == u2 else len(x.raw[u])
        for s, e in sorted((s, e) for v, s, e, *_ in x.normal.excluded if v == u and s < hi and e > lo):
            out.append(x.raw[u][lo:s])
            lo = e
        out.append(x.raw[u][lo:hi])
    return "".join(out)


def unresolved(x, issues):
    """Characters that stand in the literary text but cannot be trusted. Position -> kind. Each character once."""
    a, b, t, out = *x.bounds, x.normal.text, {}
    for k in issues:
        if k["source_id"] == x.source_id and k["kind"] == "garbled" and k["before"].endswith("*"):
            i = t.index(k["before"] + k["after"]) + len(k["before"])
            out |= dict.fromkeys(range(i, t.index("*", i)), f"unreadable speech ({k['issue_id']})")
    for i, *_ in extract.unusual_characters(x):
        out.setdefault(i, "unexpected character")
    if x.unit_kind == "page" and x.language == "zh":
        at = {p: i for i, p in enumerate(x.normal.positions)}
        for label, pos, sign in extract.isolated_symbols(x):
            u = x.labels.index(label)
            for i in (at.get((u, pos + d)) for d in range(len(x.raw[u][pos:].split("\n")[0]))):
                if i is not None:
                    out.setdefault(i, "isolated sign")
    if x.language == "zh":
        for i, c in enumerate(t):
            if c in "□*":
                out.setdefault(i, "placeholder sign")
    if x.language == "en":
        for m in re.finditer(r"\S*\d\S*", t):
            for i in range(*m.span()):
                out.setdefault(i, "word with a digit")
    return {i: k for i, k in out.items() if a <= i < b}


def chapters(project, loaded):
    """Chapter starts per file, and for YN-PDF the start of every Word chapter as well."""
    parts = [x for s, x in loaded if s["source_id"] == "YN-DOCX"]
    pdf = next(x for s, x in loaded if s["source_id"] == "YN-PDF")
    fold = language.pipelines(project)["zh"].fold
    ya, yb, rows, _, table, _ = corpus.yuannu(parts, pdf, fold)
    begin = _word_starts(ya, yb, parts, rows)
    printed = []
    for u, s, e, kind, t in pdf.normal.excluded:
        if kind == "chapter_number":
            i = next(i for i, p in enumerate(pdf.normal.positions) if p[0] == u and p[1] > s or p[0] > u)
            printed.append((f"第{t}章", i, "number in the recognised text"))
    for n, words in project.settings["segmentation"]["yn_pdf_chapters"].items():
        if pdf.normal.text.count(words) != 1:
            raise ValueError(f"First words of chapter {n} are not unique")
        printed.append((f"第{n}章", pdf.normal.text.index(words), "number seen in the page image; not in the recognised text"))
    printed.sort(key=lambda c: c[1])
    if [c[0] for c in printed] != list(ORDER):
        raise ValueError("Chapters of YN-PDF are not complete or not in order")
    return printed, begin, ya, yb, rows, table


def _word_starts(ya, yb, parts, rows):
    """Where the text of each Word chapter begins in the PDF. Taken from the comparison of the two copies."""
    out = []
    for n, x in enumerate(parts):
        out.append((_name(x.relative_path)[:-5], yb.at[0 if n == 0 else corpus.place_in_b(rows, bisect.bisect_left(ya.at, (n, 0)))][1]))
    return out


def scene_of(project):
    """Chapter file -> original scene folder."""
    return {_name(s["relative_path"])[:-5]: s["relative_path"].split("/")[1] for s in project.table("sources") if s["source_id"] == "YN-DOCX"}


def inventory(project, loaded, printed, begin, missing=()):
    """Paragraph and sentence rows for every source, without IDs, in reading order."""
    cfg, scene, issues = project.settings["segmentation"], scene_of(project), project.table("known_issues")
    rows, refused, doubt = [], [], {}
    counter = Counter()
    for s, x in loaded:
        sid, t = s["source_id"], x.normal.text
        a, b = x.bounds
        keep, no = paragraph_starts(project, s, x)
        refused += no
        doubt[s["file_id"]] = un = unresolved(x, issues)
        located = [k for k in extract.known_issues(x, issues) if k["char_position"] != "not_located"]
        if sid == "YN-PDF":
            keep = sorted(set(keep) | {i for _, i, _ in printed})
        variants = [v for v in project.settings["search_variants"] if sid in v["sources"]]
        rule = cfg["paragraphs"][sid]
        for q, e in zip(keep, keep[1:] + [b]):
            counter[sid] += 1
            text = t[q:e]
            q2, e2 = q + len(text) - len(text.lstrip()), e - len(text) + len(text.rstrip())
            chapter = _name(s["relative_path"])[:-5] if sid == "YN-DOCX" else next(c for c, i, _ in reversed(printed) if i <= q2) if sid == "YN-PDF" else NA
            place = scene[chapter] if sid == "YN-DOCX" else scene[next(c for c, i in reversed(begin) if i <= q2)] if sid == "YN-PDF" else NA
            basis = "scene folder of the file" if sid == "YN-DOCX" else "same text in the Word chapter of this scene" if sid == "YN-PDF" else "no scene division for this text"
            whole = [("paragraph", q2, e2, "")] + [("sentence", q2 + i, q2 + j, n) for n, (i, j) in enumerate(sentences(t[q2:e2], x.language, cfg["abbreviations_en"]), 1)]
            for level, i, j, n in whole:
                kinds = Counter(un[k] for k in range(i, j) if k in un)
                warn = [f"{k}: {v} characters" for k, v in sorted(kinds.items())]
                warn += [f"{k['kind'].replace('_', ' ')} ({k['issue_id']})" for k in located if i <= int(k["char_position"]) < j or (int(k["char_position"]) == j == b)]
                warn += [f"YN-PDF has {n} more characters here" for f, k, n in missing if f == _name(s["relative_path"]) and (i <= k < j)] if sid == "YN-DOCX" else []
                warn += [f"contains {v['raw']} ({v['variant_id']})" for v in variants if v["raw"] in t[i:j]]
                (u1, r1), (u2, r2) = x.normal.raw_span(i, j)
                paged = x.unit_kind == "page"
                off = cfg["printed_page_offset"].get(sid)
                span = lambda p, r: str(p) if p == r else f"{p}-{r}"
                rows.append(dict(level=level, source_id=sid, file_id=s["file_id"], text_version=f"{s['version']}; {s['analytical_text_id']}; edition: {s['edition'].replace('not_available', 'unknown')}", original_text=original(x, i, j), normalised_text=t[i:j], start_offset=i, end_offset=j,
                                 raw_start=f"{x.labels[u1]}:{r1}", raw_end=f"{x.labels[u2]}:{r2 + 1}", page_reference=span(x.labels[u1], x.labels[u2]) if paged else NA, printed_page=span(x.labels[u1] - off, x.labels[u2] - off) if off else NA,
                                 chapter_reference=chapter, research_scene=place, scene_basis=basis, paragraph_number=counter[sid], sentence_number=n or NA,
                                 segmentation_method=f"paragraph: {rule.replace('_', ' ')}" + ("; sentence: final punctuation" if n else ""), extraction_warning="; ".join(warn) or "none", provenance=f"{s['relative_path']} [{s['sha256'][:12]}]"))
    return rows, refused, doubt


def key_of(r):
    """What makes a passage the same passage in a later run: its level, file, place and text."""
    return f"{r['level']}|{r['file_id']}|{r['start_offset']}|{r['end_offset']}|{text_fingerprint(r['normalised_text'])[:16]}"


def assign_ids(rows, registry, run_id, date):
    """Permanent IDs. A passage already in corpus_ids keeps its ID; a new one gets the next free number. Returns rows to add."""
    known = {r["natural_key"]: r["corpus_id"] for r in registry}
    last = defaultdict(int)
    for r in registry:
        m = re.fullmatch(r"(FC-.+-[PS])(\d+)", r["corpus_id"])
        if m:
            last[m[1]] = max(last[m[1]], int(m[2]))
    new, parent = [], None
    for r in rows:
        k = key_of(r)
        if k not in known:
            stem = f"FC-{r['source_id']}-{LEVELS[r['level']]}"
            last[stem] += 1
            known[k] = f"{stem}{last[stem]:0{4 if r['level'] == 'paragraph' else 5}d}"
            new.append(dict(corpus_id=known[k], record_type="passage", natural_key=k, file_id=r["file_id"], char_start=r["start_offset"], char_end=r["end_offset"], text_sha256=text_fingerprint(r["normalised_text"]), first_run_id=run_id, created_on=date))
        parent = known[k] if r["level"] == "paragraph" else parent
        r["passage_id"], r["parent_passage_id"] = known[k], NA if r["level"] == "paragraph" else parent
    return new


def _relation(a, b, i, j):
    return "same_text" if (a, b) == (i, j) else "inside" if i <= a and b <= j else "contains" if a <= i and j <= b else "partial_overlap"


def links(project, rows, loaded, run_id, date):
    """Existing records -> new passages, by file and position. Wording alone never makes a link."""
    texts = {s["relative_path"]: x for s, x in loaded}
    sample = passages.build(read(project.track_b / "passages.csv"), texts, project.table("sources"), [])
    first = {p["passage_id"]: p for p in sample}
    by = defaultdict(list)
    for r in rows:
        by[(r["provenance"].rsplit(" [", 1)[0], r["level"])].append(r)
    items = [("passage", p["passage_id"], p["relative_path"], p["char_start"], p["char_end"], ("paragraph", "sentence")) for p in sample]
    for table, kind, key in (("expressions", "expression", "expression_id"), ("figurative_spans", "span", "span_id")):
        for e in read(project.track_b / f"{table}.csv"):
            p = first[e["passage_id"]]
            items.append((kind, e[key], p["relative_path"], p["char_start"] + int(e["start_in_passage"]), p["char_start"] + int(e["end_in_passage"]), ("sentence",)))
    marks = markings.validate(read(project.track_a / "original_markings_register.csv"), {r: x for r, x in texts.items() if x.source_id != "YN-PDF"}, {r: project.originals / r for r in texts})
    where = {_name(r): r for r in texts}
    items += [("marking", m["marking_id"], where[m["source_file"]], m["char_start"], m["char_end"], ("sentence",)) for m in marks if m["char_start"] != ""]
    out = []
    for kind, i, rel, a, b, levels in items:
        for level in levels:
            for r in by[(rel, level)]:
                if a < r["end_offset"] and r["start_offset"] < b:
                    out.append(dict(from_type=kind, from_id=i, to_type="passage", to_id=r["passage_id"], relation=_relation(a, b, r["start_offset"], r["end_offset"]), basis="same file and position"))
    old = read(project.track_b / "corpus_links.csv")
    have = {(l["from_type"], l["from_id"], l["to_type"], l["to_id"], l["relation"]) for l in old}
    new = [l for l in out if tuple(list(l.values())[:5]) not in have]
    for n, l in enumerate(new, len(old) + 1):
        l |= dict(link_id=f"LK-{n:06d}", run_id=run_id, created_on=date)
    return sample, out, [{k: l[k] for k in ("link_id", "from_type", "from_id", "to_type", "to_id", "relation", "basis", "run_id", "created_on")} for l in new]


def mapping(project, loaded, printed, begin):
    """Yuannü: Word chapters, PDF chapters and the six research scenes. The scenes follow the Word folders."""
    pdf = next(x for s, x in loaded if s["source_id"] == "YN-PDF")
    scene, t, end = scene_of(project), pdf.normal.text, pdf.bounds[1]
    han = lambda a, b: len(corpus.HAN.findall(t[a:b]))
    page = lambda i: pdf.labels[pdf.normal.positions[i][0]]
    pstart, wstart = {c: i for c, i, _ in printed}, dict(begin)
    names = list(ORDER)
    stop = lambda starts, c: starts[names[names.index(c) + 1]] if c != names[-1] else end
    size = {_name(s["relative_path"])[:-5]: len(corpus.HAN.findall(x.normal.text)) for s, x in loaded if s["source_id"] == "YN-DOCX"}
    word, printed_rows, moved = [], [], []
    for c, i in begin:
        d = i - pstart[c]
        word.append(dict(research_scene=scene[c], word_chapter=c, chinese_characters_word=size[c], begins_on_pdf_page=page(i), begins_on_printed_page=page(i) - 8, position_in_pdf_text=i, pdf_chapter_begins_on_pdf_page=page(pstart[c]), same_beginning="yes" if d == 0 else "no"))
        if d:
            lo, hi = sorted((i, pstart[c]))
            moved.append(dict(chapter=c, pdf_chapter_begins=f"PDF page {page(pstart[c])}", word_chapter_begins=f"PDF page {page(i)}", chinese_characters_between=han(lo, hi), text_between_belongs_to=f"{names[names.index(c) - 1]} in the Word files, {c} in the PDF" if d > 0 else f"{c} in the Word files, {names[names.index(c) - 1]} in the PDF",
                              scene_kept=scene[names[names.index(c) - 1]] if d > 0 else scene[c], scene_if_pdf_chapters_were_used=scene[c] if d > 0 else scene[names[names.index(c) - 1]], effect_on_scene="different scene" if scene[c] != scene[names[names.index(c) - 1]] else "none: same scene"))
    for c, i, basis in printed:
        e = stop(pstart, c)
        inside = [w for w, k in begin if k < e and (stop(wstart, w)) > i]
        printed_rows.append(dict(pdf_chapter=c, basis=basis, begins_on_pdf_page=page(i), begins_on_printed_page=page(i) - 8, position_in_pdf_text=i, chinese_characters_pdf=han(i, e), word_chapters_with_this_text="; ".join(inside), research_scenes="; ".join(dict.fromkeys(scene[w] for w in inside))))
    scenes = []
    for f in dict.fromkeys(scene[c] for c in names):
        cs = [c for c in names if scene[c] == f]
        a, b = wstart[cs[0]], stop(wstart, cs[-1])
        scenes.append(dict(research_scene=f, word_chapters="; ".join(cs), chinese_characters_word=sum(size[c] for c in cs), pdf_pages=f"{page(a)}-{page(b - 1)}", printed_pages=f"{page(a) - 8}-{page(b - 1) - 8}", chinese_characters_pdf=han(a, b), definition="original scene folder; unchanged"))
    return scenes, word, printed_rows, moved


def clarifications(project, loaded, ya, yb, rows):
    """The two questions left open at Gate 2, answered from the files. What the files do not show stays open."""
    x = {s["source_id"]: x for s, x in loaded}
    word, pdf = "".join(ya.chars), "".join(yb.chars)
    kinds, places = Counter(), []
    for m in re.finditer("银梯", pdf):
        q = m.start() + 1
        r = next((r for r in rows if r[3] <= q < r[4]), None)
        a = "" if r is None else "".join(ya.chars[r[1]:r[2]])
        kind = "paired one to one with 娣 in the Word text" if r and r[0] == "different_characters" and a[q - r[3]] == "娣" else \
               "longer stretch only in the PDF; no Word text to pair with" if r and "娣" not in a else "longer stretch in the PDF; the Word text has 娣 in the shorter version" if r else "same in both"
        kinds[kind] += 1
        _, page, p = yb.place(m.start())
        places.append(dict(position=p, pdf_page=page, printed_page=page - 8, relation_to_word_text=kind, context=x["YN-PDF"].normal.text[max(0, p - 10):p + 12]))
    name = [dict(group=k, occurrences=n) for k, n in sorted(kinds.items(), key=lambda i: -i[1])] + [dict(group="all occurrences of 银梯 in YN-PDF", occurrences=sum(kinds.values()))]
    known = set(re.findall("银.", word))
    other = []
    for m in re.finditer("银.", pdf):
        if m.group() not in known and m.group() != "银梯":
            q = m.start() + 1
            r = next((r for r in rows if r[3] <= q < r[4]), None)
            same = r and r[0] == "different_characters" and "".join(ya.chars[r[1]:r[2]])[q - r[3]] == "娣"
            _, page, p = yb.place(m.start())
            other.append(dict(form=m.group(), position=p, pdf_page=page, printed_page=page - 8, word_text_here="银娣" if same else "no paired text", context=x["YN-PDF"].normal.text[max(0, p - 10):p + 12], treatment="not normalised; possible misreading of the name, unresolved"))
    fold = language.pipelines(project)["zh"].fold
    ja, jb = corpus.Text([x["JSJ-PDF"]], fold), corpus.Text([x["JSJ-V2"]], fold)
    jrows, _ = corpus.compare(ja, jb)
    speeches, t = [], x["JSJ-V2"].normal.text
    for k in project.table("known_issues"):
        if k["source_id"] == "JSJ-V2" and k["kind"] == "garbled" and k["before"].endswith("*"):
            i = t.index(k["before"] + k["after"]) + len(k["before"])
            j = t.index("*", i)
            lo, hi = corpus.place_in_a(jrows, bisect.bisect_left(jb.at, (0, i)) - 1) + 1, corpus.place_in_a(jrows, bisect.bisect_left(jb.at, (0, j)))
            p1, p2 = ja.at[lo][1], ja.at[hi][1]
            _, u, _ = jb.place(bisect.bisect_left(jb.at, (0, i)))
            speeches.append(dict(issue_id=k["issue_id"], jsj_v2_page=u, jsj_v2_start=i, jsj_v2_end=j, jsj_v2_text="".join(c if c.isprintable() else "□" for c in t[i:j]), jsj_v2_condition="source_garbling", jsj_pdf_page=ja.place(lo)[1], jsj_pdf_start=p1, jsj_pdf_end=p2,
                                 jsj_pdf_text=x["JSJ-PDF"].normal.text[p1:p2], jsj_pdf_condition="normal: readable", treatment="JSJ-V2 is left as it is; the readable text of JSJ-PDF is shown for comparison and not copied into it"))
    return name, places, other, speeches
