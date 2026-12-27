"""Stage 5A. Source preparation for the complete texts: inventory, eligibility, extraction, exclusions and comparison of copies.
Describes files. Counts characters and words as sizes only; keyword and word frequencies belong to Stage 5C."""
import bisect
import datetime
import json
import platform
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from importlib.metadata import version
from . import __version__, extract, language, report, schema, sources
from .normalise import comparable
from .pipeline import PACKAGES, _stop_if_changed
from .tables import read, append, check_schema, write_report, NA

HAN = re.compile(r"[\u3400-\u9fff]")
QUOTES = "“”＂\"「」『』"
USED = ("eligible", "eligible_with_warning")
NOTE = "Source preparation only. Nothing here is a finding about the texts. Eligibility is a proposal until the author approves it."


def _name(rel): return rel.rsplit("/", 1)[-1]


def text_layer(path, fmt):
    """Where the machine-readable text comes from, as far as the file itself shows."""
    if fmt != "pdf":
        return {"docx": "Word text", "rtf": "RTF text", "jpg": "none: image"}[fmt], ""
    import pymupdf
    with pymupdf.open(path) as d:
        fonts = {f[3] for n in range(0, len(d), max(1, len(d) // 12)) for f in d[n].get_fonts()}
        text = any(d[n].get_text().strip() for n in range(0, len(d), max(1, len(d) // 12)))
        maker = d.metadata.get("producer") or NA
    kind = "none: page images only" if not text else "recognised from page images (OCR)" if any("OCR" in f for f in fonts) else "digital text"
    return kind, maker


def coverage(project, source, x, en):
    """Account for every non-blank character of a file: literary text or a named exclusion. The two sides must be equal."""
    rows = []
    note = lambda kind, unit, text, reason, start="": rows.append(dict(source_id=source["source_id"], relative_path=source["relative_path"], kind=kind, unit=unit, raw_start=start, characters=len(comparable(text)), chinese_characters=len(HAN.findall(text)),
                                                                     text_begins=" ".join(text.split())[:60], text_ends=" ".join(text.split())[-40:], reason=reason))
    if source["format"] == "pdf":
        import pymupdf
        with pymupdf.open(sources.path_of(project, source)) as d:
            pages = {}
            for n, page in enumerate(d, 1):
                a = page.first_annot
                while a:
                    a = page.delete_annot(a)   # in memory only, as in extract.read_pdf
                pages[n] = page.get_text()
        whole = sum(len(comparable(t)) for t in pages.values())
        before, after = [n for n in pages if n < x.labels[0]], [n for n in pages if n > x.labels[-1]]
        for group in (before, after):
            if group:
                note("other_pages", f"{group[0]}-{group[-1]}" if len(group) > 1 else str(group[0]), "\n".join(pages[n] for n in group), "Outside the literary text")
    else:
        whole = sum(len(comparable(t)) for t in x.raw)
    for u, a, b, kind, t in x.normal.excluded:
        note(kind, x.labels[u], t, "Line outside the running text", a)
    a, b = x.bounds
    n = len(x.normal.text)
    if a:
        note("title_or_heading", x.labels[x.normal.positions[0][0]], x.normal.text[:a], "Before the first words of the literary text", x.normal.positions[0][1])
    if comparable(x.normal.text[b:]):
        note("after_the_text", x.labels[x.normal.positions[b][0]], x.normal.text[b:n], "After the last words of the literary text", x.normal.positions[b][1])
    literary = x.normal.text[a:b]
    left_out = sum(r["characters"] for r in rows)
    kept = len(comparable(literary))
    size = dict(source_id=source["source_id"], relative_path=source["relative_path"], unit_kind=x.unit_kind, units_used=len(x.raw), all_characters=whole, literary_characters=kept, excluded_characters=left_out,
                unaccounted_characters=whole - kept - left_out, chinese_characters=len(HAN.findall(literary)), punctuation_and_other=kept - len(HAN.findall(literary)) if source["language"] == "zh" else "not_applicable",
                english_words=en.count(literary) if source["language"] == "en" else "not_applicable", quotation_marks=sum(literary.count(q) for q in QUOTES),
                size_for_later_rates=en.count(literary) if source["language"] == "en" else len(HAN.findall(literary)), unit="English words" if source["language"] == "en" else "Chinese characters")
    for page, t in x.notes:
        note("marking_note", page, t, "Note text of an original marking; kept in Track A, never in the literary text")
    return size, rows


class Text:
    """One version as a run of Chinese characters, each traceable to its file, unit and position."""
    def __init__(self, parts, fold):
        self.parts, self.chars, self.at = parts, [], []
        for n, x in enumerate(parts):
            a, b = x.bounds
            for i in range(a, b):
                if HAN.match(x.normal.text[i]):
                    self.chars.append(x.normal.text[i])
                    self.at.append((n, i))
        self.folded = fold("".join(self.chars))

    def text(self, a, b): return "".join(self.chars[a:b])

    def place(self, i):
        """File, page or paragraph, and position in the normalised text."""
        n, p = self.at[min(i, len(self.at) - 1)]
        x = self.parts[n]
        return _name(x.relative_path), x.labels[x.normal.positions[p][0]], p

    def written(self, a, b):
        """The stretch as the file has it, punctuation included."""
        if a == b:
            return ""
        (n, i), (m, j) = self.at[a], self.at[b - 1]
        return self.parts[n].normal.text[i:j + 1] if n == m else self.text(a, b)


def compare(a, b):
    """Differences between two versions, on Chinese characters only. Neutral labels; the cause is not decided."""
    rows, same = [], 0
    for op, i, j, k, l in SequenceMatcher(None, a.folded, b.folded, autojunk=False).get_opcodes():
        if op == "equal":
            same += j - i
            for d in range(j - i):
                if a.chars[i + d] != b.chars[k + d]:
                    rows.append(("orthographic_variant", i + d, i + d + 1, k + d, k + d + 1))
            continue
        kind = "only_in_b" if i == j else "only_in_a" if k == l else "different_characters" if j - i == l - k else "longer_in_b" if l - k > j - i else "longer_in_a"
        rows.append((kind, i, j, k, l))
    return rows, same


def place_in_b(rows, s):
    """Position in b that corresponds to position s in a. Text that only b has before s is passed over."""
    d = 0
    for kind, i, j, k, l in rows:
        if kind == "orthographic_variant":
            continue
        if i > s:
            break
        if s < j:
            return l
        d = l - j
    return s + d


def place_in_a(rows, q): return place_in_b([(kind, k, l, i, j) for kind, i, j, k, l in rows], q)


def difference_table(rows, a, b, na, nb, chapter=None):
    out = []
    for kind, i, j, k, l in rows:
        fa, ua, pa = a.place(i)
        fb, ub, pb = b.place(k)
        r = {"difference": kind.replace("_a", f"_{na}").replace("_b", f"_{nb}"), f"text_{na}": a.written(i, j), f"text_{nb}": b.written(k, l), "context_before": a.text(max(0, i - 8), i) or b.text(max(0, k - 8), k), "context_after": a.text(j, j + 8),
             f"characters_{na}": j - i, f"characters_{nb}": l - k, f"file_{na}": fa, f"unit_{na}": ua, f"position_{na}": pa, f"unit_{nb}": ub, f"position_{nb}": pb}
        out.append(({"chapter": chapter(i)} if chapter else {}) | r | dict(cause="not decided"))
    return out


def character_pairs(rows, a, b, na, nb):
    """Single characters that regularly stand for another in the second copy, for example a name misread throughout."""
    c = Counter((x, y) for kind, i, j, k, l in rows if kind == "different_characters" for x, y in zip(a.chars[i:j], b.chars[k:l]) if x != y)
    return [{f"character_{na}": x, f"character_{nb}": y, "places": n, "cause": "not decided"} for (x, y), n in sorted(c.items(), key=lambda i: (-i[1], i[0]))]


def surplus(rows, side):
    """Characters one version has beyond the other, in stretches of at least six."""
    n = [(l - k) - (j - i) if side == "b" else (j - i) - (l - k) for _, i, j, k, l in rows]
    big = [v for v in n if v >= 6]
    return len(big), sum(big)


def yuannu(parts, pdf, fold):
    """YN-DOCX beside YN-PDF. Two witnesses compared; nothing is copied from one to the other."""
    a, b = Text(parts, fold), Text([pdf], fold)
    rows, same = compare(a, b)
    starts = [bisect.bisect_left(a.at, (n, 0)) for n in range(len(parts))]
    names = [_name(x.relative_path)[:-5] for x in parts]
    chapter = lambda i: names[bisect.bisect_right(starts, min(i, len(a.at) - 1)) - 1]
    begin = [0] + [place_in_b(rows, s) for s in starts[1:]] + [len(b.at)]
    ends = starts[1:] + [len(a.at)]
    table = difference_table(rows, a, b, "word", "pdf", chapter)
    ptext = pdf.normal.text
    for r, (kind, i, j, k, l) in zip(table, rows):
        extra = (l - k) - (j - i) >= 6
        lo, hi = b.at[k][1] if k < len(b.at) else 0, b.at[max(k, l - 1)][1] if l <= len(b.at) and l else 0
        near = ptext[max(0, lo - 3):lo] + ptext[hi + 1:hi + 4] if extra else ""
        r["pdf_printed_page"] = r["unit_pdf"] - 8
        r["next_to_quotation_mark_in_pdf"] = ("yes" if set(near) & set(QUOTES) else "no") if extra else "not_applicable"
    numbered = {f"第{t}章": pdf.labels[u] for u, _, _, kind, t in pdf.normal.excluded if kind == "chapter_number"}
    chapters = []
    for n, name in enumerate(names):
        inside = [q for q in rows if starts[n] <= min(q[1], len(a.at) - 1) < ends[n]]
        lo, hi = b.at[begin[n]][1], b.at[begin[n + 1] - 1][1] + 1
        more, size = surplus(inside, "b")
        less, lost = surplus(inside, "a")
        word = parts[n].normal.text
        chapters.append(dict(chapter=name, pdf_page_start=b.place(begin[n])[1], printed_page_start=b.place(begin[n])[1] - 8, chinese_characters_word=ends[n] - starts[n], chinese_characters_pdf=begin[n + 1] - begin[n],
                             chapter_number_printed_on_pdf_page=numbered.get(name, "not recognised"), stretches_only_in_pdf=more, characters_only_in_pdf=size, stretches_only_in_word=less, characters_only_in_word=lost,
                             places_with_different_characters=sum(q[0] == "different_characters" for q in inside), quotation_marks_word=sum(word.count(q) for q in QUOTES), quotation_marks_pdf=sum(ptext[lo:hi].count(q) for q in QUOTES)))
    return a, b, rows, same, table, chapters


def _summary(pair, a, b, rows, same, unit_a, unit_b):
    c = Counter(r[0] for r in rows)
    more_b, size_b = surplus(rows, "b")
    more_a, size_a = surplus(rows, "a")
    item = lambda m, v, n="": dict(comparison=pair, measure=m, value=v, note=n)
    return [item(f"Chinese characters in {unit_a}", len(a.at)), item(f"Chinese characters in {unit_b}", len(b.at)), item("Characters in both, in the same order", same, "Listed variants such as 陽 and 阳 count as the same"),
            item(f"Share of {unit_a} found in {unit_b}", f"{100 * same / len(a.at):.1f}%"), item(f"Share of {unit_b} found in {unit_a}", f"{100 * same / len(b.at):.1f}%"),
            item(f"Longer stretches only in {unit_b}", more_b, f"{size_b} characters; stretches of six or more"), item(f"Longer stretches only in {unit_a}", more_a, f"{size_a} characters; stretches of six or more"),
            item("Places with different characters, same length", c["different_characters"], "Reading error, damage or a different edition; not decided"), item("Orthographic variants", c["orthographic_variant"])]


def run(project, run_id, date=None, log=True):
    """Prepare all eligible sources and write outputs/<run_id>. No segmentation, no frequency, no decision."""
    project.require_stage("5A")
    folder = project.root / "outputs" / run_id
    if folder.exists():
        raise FileExistsError(f"{run_id} already exists; choose a new run ID")
    date = date or datetime.date.today().isoformat()
    before = sources.verify_originals(project)
    _stop_if_changed(before, "Original files")
    _stop_if_changed(sources.verify_track_a(project), "Track A")
    _stop_if_changed(sources.verify_history(project), "Decision history")
    registered, chosen = project.table("sources"), {r["file_id"]: r for r in project.table("corpus_sources")}
    rules, pipes = {r["source_id"]: r for r in project.table("extraction_rules")}, language.pipelines(project)
    fold = pipes["zh"].fold
    used = [s for s in registered if chosen[s["file_id"]]["eligibility"] in USED]
    texts = {s["relative_path"]: extract.extract(sources.path_of(project, s), s, rules[s["source_id"]]) for s in used}
    issues = [i for x in texts.values() for i in extract.known_issues(x, project.table("known_issues"))]
    sizes, excluded = {}, []
    for s in used:
        sizes[s["file_id"]], rows = coverage(project, s, texts[s["relative_path"]], pipes["en"])
        excluded += rows
    doubt = [dict(source_id=i["source_id"], relative_path=next(r for r, x in texts.items() if x.source_id == i["source_id"]), kind=i["kind"], unit=i["unit"], position=i["char_position"], characters="", context=i["context"], action="reported, not repaired") for i in issues]
    for rel, x in texts.items():
        doubt += [dict(source_id=x.source_id, relative_path=rel, kind="unexpected_character", unit=u, position=i, characters=c if c.isprintable() else f"U+{ord(c):04X}", context="".join(k if k.isprintable() else "□" for k in t), action="reported, not corrected")
                  for i, u, c, t in extract.unusual_characters(x) if x.bounds[0] <= i < x.bounds[1]]
        doubt += [dict(source_id=x.source_id, relative_path=rel, kind="isolated_symbol", unit=u, position=f"raw {i}", characters=t, context="", action="kept in the text and reported") for u, i, t in extract.isolated_symbols(x)] if x.unit_kind == "page" and x.language == "zh" else []
    warnings = Counter((d["relative_path"], d["kind"]) for d in doubt)

    inventory, stats = [], []
    for s in registered:
        c, z = chosen[s["file_id"]], sizes.get(s["file_id"])
        layer, maker = text_layer(sources.path_of(project, s), s["format"])
        warn = "; ".join(f"{k.replace('_', ' ')}: {n}" for (rel, k), n in sorted(warnings.items()) if rel == s["relative_path"]) or "none"
        method = {"pdf": "PyMuPDF " + version("PyMuPDF"), "docx": "python-docx " + version("python-docx"), "rtf": "striprtf " + version("striprtf")}.get(s["format"], NA)
        inventory.append(dict(file_id=s["file_id"], source_id=s["source_id"], source_title=c["source_title"], relative_path=s["relative_path"], edition=s["edition"], language=s["language"], file_format=s["format"], research_role=s["research_role"],
                              extraction_method=method if z else "not extracted", text_layer=layer, file_made_with=maker or NA, chinese_characters=z["chinese_characters"] if z else NA, english_words=z["english_words"] if z else NA,
                              excluded_material=c["excluded_material"], extraction_warnings=warn if z else NA, sha256=s["sha256"], processing_status="extracted" if z else "registered only"))
        if z:
            stats.append(dict(file_id=s["file_id"]) | z)
    totals = []
    for sid in dict.fromkeys(s["source_id"] for s in used):
        rows = [z for f, z in sizes.items() if z["source_id"] == sid]
        totals.append(dict(source_id=sid, files=len(rows), literary_characters=sum(z["literary_characters"] for z in rows), size=sum(z["size_for_later_rates"] for z in rows), unit=rows[0]["unit"], quotation_marks=sum(z["quotation_marks"] for z in rows),
                           excluded_characters=sum(z["excluded_characters"] for z in rows), unaccounted_characters=sum(z["unaccounted_characters"] for z in rows),
                           counted_in_totals=next(c["count_in_totals"] for c in chosen.values() if c["source_id"] == sid), note="complete eligible text; each source reported on its own"))

    by = defaultdict(list)
    for rel, x in texts.items():
        by[x.source_id].append(x)
    order = {f"第{n}章": i for i, n in enumerate("一 二 三 四 五 六 七 八 九 十 十一 十二 十三 十四 十五".split())}
    by["YN-DOCX"].sort(key=lambda x: order[_name(x.relative_path)[:-5]])
    pdf, rtf, v2 = (by[k][0] for k in ("JSJ-PDF", "JSJ-RTF", "JSJ-V2"))
    lit = lambda x: x.normal.text[x.bounds[0]:x.bounds[1]]
    duplicates = [dict(measure=m, jsj_pdf=p, jsj_rtf=q, identical="yes" if p == q else "no") for m, p, q in (
        ("File fingerprint", next(s["sha256"] for s in used if s["source_id"] == "JSJ-PDF"), next(s["sha256"] for s in used if s["source_id"] == "JSJ-RTF")),
        ("Literary text, all characters", len(lit(pdf)), len(lit(rtf))), ("Fingerprint of the literary text", sources.text_fingerprint(lit(pdf)), sources.text_fingerprint(lit(rtf))),
        ("Paragraphs detected", len(pdf.paragraph_starts), len(rtf.paragraph_starts)), ("Original markings in the file", sum(r["source_file"] == _name(pdf.relative_path) for r in read(project.track_a / "original_markings_register.csv")), 0))]
    ja, jb = Text([pdf], fold), Text([v2], fold)
    jrows, jsame = compare(ja, jb)
    jtable = difference_table(jrows, ja, jb, "jsj_pdf", "jsj_v2")
    ya, yb, yrows, ysame, ytable, chapters = yuannu(by["YN-DOCX"], by["YN-PDF"][0], fold)
    summary = _summary("JSJ-PDF and JSJ-V2", ja, jb, jrows, jsame, "JSJ-PDF", "JSJ-V2") + _summary("YN-DOCX and YN-PDF", ya, yb, yrows, ysame, "YN-DOCX", "YN-PDF")
    summary += [dict(comparison="YN-DOCX and YN-PDF", measure="Longer stretches only in YN-PDF that touch a quotation mark there", value=sum(r["next_to_quotation_mark_in_pdf"] == "yes" for r in ytable), note="Within three characters"),
                dict(comparison="YN-DOCX and YN-PDF", measure="Quotation marks in YN-DOCX", value=sum(c["quotation_marks_word"] for c in chapters), note=""), dict(comparison="YN-DOCX and YN-PDF", measure="Quotation marks in YN-PDF", value=sum(c["quotation_marks_pdf"] for c in chapters), note="As recognised, including ＂ and \"")]
    named = {"source_inventory_full": inventory, "source_eligibility": [chosen[s["file_id"]] | dict(relative_path=s["relative_path"]) for s in registered], "corpus_size": totals, "extraction_statistics": stats, "exclusions": excluded,
             "extraction_doubts": doubt, "duplicate_text_report": duplicates, "copy_comparison_summary": summary, "jsj_pdf_and_v2_differences": jtable, "yuannu_differences": ytable, "yuannu_by_chapter": chapters, "yuannu_character_pairs": character_pairs(yrows, ya, yb, "word", "pdf"),
             "unresolved_source_risks": risks(totals, summary, warnings, jtable, chapters, [lit(x) for x in by["YN-PDF"]][0])}
    problems = [f"{z['relative_path']}: {z['unaccounted_characters']} characters unaccounted for" for z in stats if z["unaccounted_characters"]] + [f"{rel}: {e}" for rel, x in texts.items() for e in x.errors]
    problems += schema.check(project)
    dictionary = project.table("schemas")
    for name, rows in named.items():
        problems += check_schema(rows, dictionary, f"outputs/{name}")

    folder.mkdir(parents=True)
    report.tables(folder, named)
    report.workbook(folder / "stage5a_source_review.xlsx", named, "Stage 5A: source review", NOTE)
    for x in texts.values():
        base = folder / "full_text" / x.source_id / _name(x.relative_path)
        base.parent.mkdir(parents=True, exist_ok=True)
        base.with_name(base.name + ".extracted.json").write_text(json.dumps(dict(source_id=x.source_id, relative_path=x.relative_path, unit_kind=x.unit_kind, units=[dict(label=a, text=t) for a, t in zip(x.labels, x.raw)]), ensure_ascii=False, indent=1), encoding="utf-8")
        base.with_name(base.name + ".normalised.txt").write_text(x.normal.text, encoding="utf-8")
        write_report(base.with_name(base.name + ".positions.csv"), [dict(normalised_start=i, unit=x.labels[u], raw_start=r, length=n) for i, u, r, n in x.normal.runs()])
    after = sources.verify_originals(project)
    _stop_if_changed(after, "Original files after the run")
    checks = {"integrity_originals": [b | dict(sha256_after_run=a["current_sha256"], result_after_run=a["result"]) for b, a in zip(before, after)], "integrity_track_a": sources.verify_track_a(project), "integrity_history": sources.verify_history(project)}
    report.tables(folder, checks)
    meta = dict(run_id=run_id, stage="5A", date=date, programme_version=__version__, python_version=platform.python_version(), packages={p: version(p) for p in PACKAGES}, approved_stages=project.settings["stages"]["approved"],
                config_sha256={p.name: sources.fingerprint(p) for p in sorted(project.config.iterdir())}, decision_events_written=0, problems=problems)
    (folder / "run_metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    _report(folder / "run_report.md", meta, named, checks)
    if log:
        zh = pipes["zh"].describe()
        append(project.runs / "runs.csv", [dict(run_id=run_id, run_type="stage5a_source_preparation", date=date, programme_name="jinsuoji", programme_version=__version__, python_version=platform.python_version(), pdf_library="PyMuPDF " + version("PyMuPDF"),
               docx_library="python-docx " + version("python-docx"), segmenter="not_used", segmenter_mode="not_used", custom_dictionary="not_used", custom_dictionary_sha256="not_used", lexicon_version="not_used", parameters=f"see outputs/{run_id}/run_metadata.json", random_seed="not_used")])
    return folder, named, problems


def risks(totals, summary, warnings, jtable, chapters, pdf_text):
    """Open questions about the sources. Figures come from this run; the questions are for the author."""
    size = {t["source_id"]: t["size"] for t in totals}
    get = lambda c, m: next(s for s in summary if s["comparison"] == c and s["measure"] == m)
    doubts = lambda sid: sum(n for (rel, _), n in warnings.items() if ("文集" if sid == "JSJ-V2" else "怨女_") in rel)
    y = "YN-DOCX and YN-PDF"
    extra = sum(r["difference"] == "only_in_jsj_pdf" and r["text_jsj_pdf"] == "皮" for r in jtable)
    shifted = [c["chapter"] for c in chapters if c["chapter_number_printed_on_pdf_page"] not in ("not recognised", c["pdf_page_start"])]
    only = get(y, "Longer stretches only in YN-PDF")
    rows = [("JSJ-2005a", "The 2005 Harbin edition cited in the dissertation is not available", "Its wording and page numbers cannot be checked", "Can you find a copy, or should it stay unavailable?"),
            ("JSJ-PDF, JSJ-RTF", "Five suspected gaps, all in places where JSJ-V2 has text; edition unknown", f"{size['JSJ-V2'] - size['JSJ-PDF']} fewer Chinese characters than JSJ-V2 in total", "Do you know where this text came from?"),
            ("JSJ-PDF, JSJ-RTF", f"An extra 皮 after 包 at {extra} places, for example 黄包皮车 where JSJ-V2 has 黄包车", "Affects word segmentation there; left as it is", "May these places be marked as known damage?"),
            ("JSJ-V2", f"{doubts('JSJ-V2')} doubtful places; a re-typeset e-text whose file names the editors (金宏达, 于青) but no publisher", "Some words cannot be read or counted", "Is it acceptable as a second witness, with a warning?"),
            ("JSJ-V2", "Two speeches are unreadable (pages 208 and 236) while JSJ-PDF has readable text there", "The unreadable signs are counted as Chinese characters, so the size is slightly unreliable", "None"),
            ("YN-DOCX", f"{only['value']} longer stretches ({only['note'].split(' ')[0]} characters) are in YN-PDF but not here, and there are no quotation marks; edition unknown", "Frequencies for speech and gesture would be too low in this source", "Do you know the origin of these files, or why the phrases are missing?"),
            ("YN-PDF", f"{doubts('YN-PDF')} doubtful places, and {get(y, 'Places with different characters, same length')['value']} places where its characters differ from YN-DOCX", "Recognition errors can hide or create words", "Is it acceptable as a separate witness, with a warning?"),
            ("YN-PDF", f"The name 银娣 is read as 银梯 throughout: 银娣 {pdf_text.count('银娣')} times, 银梯 {pdf_text.count('银梯')} times", "A search for the name finds nothing in this source", "May a later search treat 银梯 as a listed reading variant, with the text left unchanged?"),
            ("YN-DOCX", f"Chapter divisions differ from the PDF for {', '.join(shifted)}", "Chapter and scene labels depend on the Word files", "Should the scene folders keep following the Word files?"),
            ("GC-PDF", "Edition unknown; the dissertation cites the 1971 translation", "Page numbers of the file are not those of the 1971 edition", "Do you know which edition this file follows?"),
            ("REF-HSIA", "Page images only, no text", "Cannot be searched; not needed for the corpus", "None")]
    return [dict(risk_id=f"SR-{n:02d}", source_id=a, risk=b, effect=c, question_for_author=d, status="open" if d != "None" else "noted") for n, (a, b, c, d) in enumerate(rows, 1)]


def _report(path, meta, named, checks):
    ok = lambda rows: f"{sum('unchanged' in r['result'] for r in rows)} of {len(rows)}"
    lines = [f"# Run report: {meta['run_id']} (Stage 5A)", "", NOTE, "", f"- Date: {meta['date']}", f"- Programme version: {meta['programme_version']}; Python {meta['python_version']}", f"- Problems found: {len(meta['problems'])}", *[f"  - {p}" for p in meta["problems"]],
             "", "## Integrity", "", f"- Original files unchanged: {ok(checks['integrity_originals'])}", f"- Track A tables unchanged: {ok(checks['integrity_track_a'])}", f"- History tables with earlier rows unchanged: {ok(checks['integrity_history'])}", "- Decision events written: 0",
             "", "## Size of each source", "", "| Source | Files | Size | Unit | Characters unaccounted for |", "| --- | --- | --- | --- | --- |", *[f"| {t['source_id']} | {t['files']} | {t['size']:,} | {t['unit']} | {t['unaccounted_characters']} |" for t in named["corpus_size"]],
             "", "## Comparison of copies", "", "| Copies | Measure | Value | Note |", "| --- | --- | --- | --- |", *[f"| {s['comparison']} | {s['measure']} | {s['value']} | {s['note']} |" for s in named["copy_comparison_summary"]],
             "", "## Limits", "", "- Differences between copies are described, not explained.", "- Sizes count Chinese characters without punctuation, or English words. They are not frequencies.", "- `full_text` holds the complete literary texts. Do not share that folder with the results.",
             "", "## Tables", "", "| Table | Rows |", "| --- | --- |", *[f"| {k} | {len(v)} |" for k, v in named.items()], ""]
    path.write_text("\n".join(lines), encoding="utf-8")
