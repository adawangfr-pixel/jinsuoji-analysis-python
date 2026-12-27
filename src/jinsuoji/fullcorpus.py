"""Stage 5B run: writes passages, links, mapping, coverage and checks for the complete texts. No frequency and no interpretation."""
import datetime
import json
import platform
from collections import Counter, defaultdict
from importlib.metadata import version
from . import __version__, corpus, language, report, schema, segment, sources
from .pipeline import PACKAGES, _stop_if_changed
from .tables import read, append, check_schema, write_report, NA

COLUMNS = ["passage_id", "level", "parent_passage_id", "source_id", "text_version", "original_text", "normalised_text", "start_offset", "end_offset", "raw_start", "raw_end", "page_reference", "printed_page",
           "chapter_reference", "research_scene", "scene_basis", "paragraph_number", "sentence_number", "segmentation_method", "extraction_warning", "provenance"]
LIMITS = ("Paragraphs in PDF files are detected from the layout and differ between editions; compare sentences, not paragraphs. Sentences end at final punctuation; a colon does not end one. "
          "Quotation marks in YN-PDF and JSJ-V2 are unreliable, so a mark can stand with the neighbouring sentence.")


def start(project, run_id, stage, date):
    """Checks shared by the Stage 5 runs. Stops before anything is written."""
    project.require_stage(stage)
    folder = project.root / "outputs" / run_id
    if folder.exists():
        raise FileExistsError(f"{run_id} already exists; choose a new run ID")
    before = sources.verify_originals(project)
    _stop_if_changed(before, "Original files")
    _stop_if_changed(sources.verify_track_a(project), "Track A")
    _stop_if_changed(sources.verify_history(project), "Decision history")
    return folder, date or datetime.date.today().isoformat(), before


def finish(project, folder, before, meta):
    """Verify again and write the integrity tables and the metadata."""
    after = sources.verify_originals(project)
    _stop_if_changed(after, "Original files after the run")
    report.tables(folder, {"integrity_originals": [b | dict(sha256_after_run=a["current_sha256"], result_after_run=a["result"]) for b, a in zip(before, after)], "integrity_track_a": sources.verify_track_a(project), "integrity_history": sources.verify_history(project)})
    (folder / "run_metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def log(project, run_id, kind, date, pipes=None):
    zh = pipes["zh"].describe() if pipes else None
    append(project.runs / "runs.csv", [dict(run_id=run_id, run_type=kind, date=date, programme_name="jinsuoji", programme_version=__version__, python_version=platform.python_version(), pdf_library="PyMuPDF " + version("PyMuPDF"), docx_library="python-docx " + version("python-docx"),
           segmenter=f"jieba {zh['tokeniser_version']}" if zh else "not_used", segmenter_mode=zh["mode"] if zh else "not_used", custom_dictionary=zh["dictionary"] if zh else "not_used", custom_dictionary_sha256=zh["dictionary_sha256"] if zh else "not_used",
           lexicon_version=sources.fingerprint(project.config / "lexicon.csv")[:12] if zh else "not_used", parameters=f"see outputs/{run_id}/run_metadata.json", random_seed="not_used")])


def metadata(project, run_id, stage, date, problems, **more):
    return dict(run_id=run_id, stage=stage, date=date, programme_version=__version__, python_version=platform.python_version(), packages={p: version(p) for p in PACKAGES}, approved_stages=project.settings["stages"]["approved"], settings=project.settings,
                config_sha256={p.name: sources.fingerprint(p) for p in sorted(project.config.iterdir())}, decision_events_written=0, problems=problems) | more


def versions(project):
    """One line per source with its edition, for the first sheet of every report."""
    rows = {}
    for s in project.table("sources"):
        rows.setdefault(s["source_id"], s)
    return "; ".join(f"{i} ({'edition unknown' if rows[i]['edition'] == NA else rows[i]['edition']})" for i in project.settings["segmentation"]["paragraphs"])


def source_warnings(project):
    """The quality warning of every source that has one. Shown on the first sheet of every report on the complete texts."""
    rows = {}
    for r in project.table("corpus_sources"):
        if r["eligibility"] == "eligible_with_warning":
            rows.setdefault(r["source_id"], r["reason"])
    return "; ".join(f"{i}: {t}" for i, t in rows.items())


def statistics(loaded, rows, doubt, coverage, en):
    """Coverage of each source, on characters without blanks. Included, unresolved and excluded text add up to the whole file."""
    out = []
    by = defaultdict(list)
    for s, x in loaded:
        by[s["source_id"]].append((s, x))
    for sid, files in by.items():
        c = Counter()
        for s, x in files:
            size, _ = coverage[s["file_id"]]
            c["all"] += size["all_characters"]
            c["out"] += size["excluded_characters"]
            t = x.normal.text
            c["bad"] += sum(not t[i].isspace() for i in doubt[s["file_id"]])
            c["words"] += en.count(t[slice(*x.bounds)]) if x.language == "en" else 0
        mine = [r for r in rows if r["source_id"] == sid]
        par, sen = [r for r in mine if r["level"] == "paragraph"], [r for r in mine if r["level"] == "sentence"]
        full = lambda rs: sum(len("".join(r["normalised_text"].split())) for r in rs)
        han = sum(len(corpus.HAN.findall(r["normalised_text"])) for r in sen)
        out.append(dict(source_id=sid, text_version=mine[0]["text_version"].split("; edition")[0] if sid != "YN-DOCX" else "YN; 15 chapter files", files=len(files), chapters=len({r["chapter_reference"] for r in mine} - {NA}) or NA, research_scenes=len({r["research_scene"] for r in mine} - {NA}) or NA, paragraphs=len(par), sentences=len(sen),
                        all_characters=c["all"], excluded_characters=c["out"], included_characters=full(sen) - c["bad"], unresolved_characters=c["bad"], unaccounted_characters=c["all"] - c["out"] - full(sen), characters_in_paragraphs=full(par), characters_in_sentences=full(sen),
                        size=c["words"] or han, unit="English words" if c["words"] else "Chinese characters", longest_paragraph=max(len(r["normalised_text"]) for r in par), longest_sentence=max(len(r["normalised_text"]) for r in sen),
                        sentences_with_warning=sum(r["extraction_warning"] != "none" for r in sen), counted_in_unique_text="no: same text as JSJ-PDF" if sid == "JSJ-RTF" else "yes"))
    return out


def checks(project, loaded, rows, sample_links, stats, excluded, refused):
    """The automatic checks of the segmentation, each with the number of cases looked at."""
    texts, out = {s["file_id"]: x for s, x in loaded}, []
    def add(name, bad, n, note=""): out.append(dict(check=name, cases=n, failures=bad, result="passed" if not bad else "FAILED", note=note))
    known = {s["file_id"] for s in project.table("sources")}
    add("Every passage points to a registered file", sum(r["file_id"] not in known for r in rows), len(rows))
    add("Every offset reproduces the normalised text", sum(texts[r["file_id"]].normal.text[r["start_offset"]:r["end_offset"]] != r["normalised_text"] for r in rows), len(rows))
    spots = {f: sum(c != " " and x.raw[u][i] != c for c, (u, i) in zip(x.normal.text, x.normal.positions)) for f, x in texts.items()}
    add("Every character stands at its recorded place in the raw text", sum(spots.values()), sum(len(x.normal.text) for x in texts.values()))
    def ends(r):
        x, (u, i), (v, j) = texts[r["file_id"]], *[[int(n) for n in r[k].split(":")] for k in ("raw_start", "raw_end")]
        return x.raw[x.labels.index(u)][i] == r["normalised_text"][0] and x.raw[x.labels.index(v)][j - 1] == r["normalised_text"][-1]
    add("Raw positions point to the first and last character of the passage", sum(not ends(r) for r in rows), len(rows))
    add("Original and normalised text differ in blanks only", sum("".join(r["original_text"].replace("\ufeff", "").split()) != "".join(r["normalised_text"].split()) for r in rows), len(rows))
    add("Passage IDs are unique", len(rows) - len({r["passage_id"] for r in rows}), len(rows))
    seen = defaultdict(list)
    for r in rows:
        seen[(r["file_id"], r["level"])].append(r)
    add("Passages follow the order of the source, without overlap inside one level", sum(a["end_offset"] > b["start_offset"] for v in seen.values() for a, b in zip(v, v[1:])), len(rows), "A sentence lies inside its paragraph by design")
    lost = 0
    for (f, _), v in seen.items():
        x = texts[f]
        t, at = x.normal.text, x.bounds[0]
        for r in v + [dict(start_offset=x.bounds[1], end_offset=0)]:
            lost += len("".join(t[at:r["start_offset"]].split()))
            at = r["end_offset"]
    add("No character of a literary text lies outside the passages", lost, sum(s["characters_in_sentences"] for s in stats) * 2, "Checked for paragraphs and for sentences")
    parent = {r["passage_id"]: r for r in rows if r["level"] == "paragraph"}
    add("Every sentence lies inside its paragraph", sum(not (parent[r["parent_passage_id"]]["start_offset"] <= r["start_offset"] and r["end_offset"] <= parent[r["parent_passage_id"]]["end_offset"]) for r in rows if r["level"] == "sentence"), sum(r["level"] == "sentence" for r in rows))
    add("Included, unresolved and excluded text add up to each source", sum(s["unaccounted_characters"] != 0 for s in stats), len(stats))
    add("Every exclusion has a reason", sum(not e["reason"] for e in excluded), len(excluded))
    add("Sample passages have their full-corpus counterpart by position", 23 - len({l["from_id"] for l in sample_links if l["from_type"] == "passage"}), 23)
    add("Expressions of the sample are inside one sentence", 35 - len({l["from_id"] for l in sample_links if l["from_type"] == "expression" and l["relation"] in ("inside", "same_text")}), 35)
    add("Figurative spans of the sample are linked", 10 - len({l["from_id"] for l in sample_links if l["from_type"] == "span"}), 10)
    out.append(dict(check="Layout breaks not accepted as paragraphs", cases=len(refused), failures=0, result="listed for review", note="They fall inside a sentence, mostly at page breaks"))
    return out


def run(project, run_id, date=None, record=True):
    folder, date, before = start(project, run_id, "5B", date)
    loaded = segment.load(project)
    printed, begin, ya, yb, yrows, ytable = segment.chapters(project, loaded)
    missing = [(r["file_word"], r["position_word"], r["characters_pdf"] - r["characters_word"]) for r in ytable if r["characters_pdf"] - r["characters_word"] >= 6]
    rows, refused, doubt = segment.inventory(project, loaded, printed, begin, missing)
    en = language.pipelines(project)["en"]
    excluded, coverage = [], {}
    for s, x in loaded:
        coverage[s["file_id"]] = corpus.coverage(project, s, x, en)
        excluded += coverage[s["file_id"]][1]
    new_ids = segment.assign_ids(rows, read(project.track_b / "corpus_ids.csv"), run_id, date)
    sample, all_links, new_links = segment.links(project, rows, loaded, run_id, date)
    stats = statistics(loaded, rows, doubt, coverage, en)
    checked = checks(project, loaded, rows, all_links, stats, excluded, refused)
    scenes, word, pdf_chapters, moved = segment.mapping(project, loaded, printed, begin)
    name, places, other, speeches = segment.clarifications(project, loaded, ya, yb, yrows)

    level = {r["passage_id"]: r for r in rows}
    linked = defaultdict(list)
    for l in all_links:
        linked[(l["from_type"], l["from_id"])].append(l)
    ids = lambda k, i, lv: "; ".join(l["to_id"] for l in linked[(k, i)] if level[l["to_id"]]["level"] == lv)
    sample_rows = []
    for p in sample:
        ls = [l for l in linked[("passage", p["passage_id"])] if level[l["to_id"]]["level"] == "sentence"]
        whole = all(l["relation"] in ("contains", "same_text") for l in ls)
        sample_rows.append(dict(sample_passage_id=p["passage_id"], source_id=p["source_id"], relative_path=p["relative_path"], start_offset=p["char_start"], end_offset=p["char_end"], paragraph_ids=ids("passage", p["passage_id"], "paragraph"), sentence_ids="; ".join(l["to_id"] for l in ls), sentences=len(ls),
                                correspondence="complete sentences" if whole else "begins or ends inside a sentence", reason="The sample passage keeps its own ID and limits" if whole else "The sample extract was cut at the wording quoted or marked, not at sentence limits", basis="same file and position"))
    first = {p["passage_id"]: p for p in sample}
    small = []
    for table, kind, key, text in (("expressions", "expression", "expression_id", "surface_form"), ("figurative_spans", "span", "span_id", "span_text")):
        for e in read(project.track_b / f"{table}.csv"):
            p = first[e["passage_id"]]
            small.append(dict(record_type=kind, record_id=e[key], sample_passage_id=e["passage_id"], source_id=p["source_id"], text=e[text], start_offset=p["char_start"] + int(e["start_in_passage"]), end_offset=p["char_start"] + int(e["end_in_passage"]), sentence_ids=ids(kind, e[key], "sentence")))
    marks = [dict(marking_id=m["marking_id"], source_file=m["source_file"], location=m["location"], sentence_ids=ids("marking", m["marking_id"], "sentence") or "none", reason="linked by position" if ids("marking", m["marking_id"], "sentence") else "no known place in the text (see marking_validation in RUN-S006)") for m in read(project.track_a / "original_markings_register.csv")]
    listed = [dict(source_id=x.source_id, relative_path=rel, unit=x.labels[x.normal.positions[i][0]], position=i, sign=x.normal.text[i] if x.normal.text[i].isprintable() else f"U+{ord(x.normal.text[i]):04X}", kind=k) for (s, x) in loaded for rel in [s["relative_path"]] for i, k in sorted(doubt[s["file_id"]].items()) if not k.startswith("unreadable")]
    warned = [dict(passage_id=r["passage_id"], source_id=r["source_id"], page_reference=r["page_reference"], chapter_reference=r["chapter_reference"], extraction_warning=r["extraction_warning"]) for r in rows if r["level"] == "sentence" and r["extraction_warning"] != "none"]
    files = [dict(file_id=s["file_id"], source_id=s["source_id"], relative_path=s["relative_path"], sha256=s["sha256"], extraction_rule=project.settings["segmentation"]["paragraphs"][s["source_id"]].replace("_", " "), first_passage_id=next(r["passage_id"] for r in rows if r["file_id"] == s["file_id"]), paragraphs=sum(r["file_id"] == s["file_id"] and r["level"] == "paragraph" for r in rows), sentences=sum(r["file_id"] == s["file_id"] and r["level"] == "sentence" for r in rows)) for s, _ in loaded]

    named = {"source_segmentation_statistics": stats, "segmentation_checks": checked, "refused_paragraph_breaks": refused, "scene_mapping": scenes, "word_chapter_mapping": word, "pdf_chapter_mapping": pdf_chapters, "chapter_differences": moved,
             "sample_passage_links": sample_rows, "expression_and_span_links": small, "marking_links": marks, "name_variant_groups": name, "name_variant_places": places, "other_name_forms": other, "source_exclusions": excluded}
    problems = [f"{c['check']}: {c['failures']}" for c in checked if c["result"] == "FAILED"]
    dictionary = project.table("schemas")
    for k, v in named.items():
        problems += check_schema(v, dictionary, f"outputs/{k}")

    folder.mkdir(parents=True)
    report.tables(folder, named)
    inventory = [{c: r[c] for c in COLUMNS} for r in rows]
    write_report(folder / "full_text" / "passages.csv", inventory)
    about = lambda unit, denominator, limits=LIMITS: [("Run", run_id), ("Processing date", date), ("Source scope", "Complete literary text of the six sources approved on 2026-12-26"), ("Source versions", versions(project)), ("Source warnings", source_warnings(project)), ("Denominator", denominator), ("Statistical unit", unit),
        ("Tokenisation", "Not used in Stage 5B"), ("Normalisation", "Chinese: blanks removed. English: blanks reduced to one. No character is changed. original_text keeps the text of the file"), ("Exclusions", "Everything outside the literary text, listed in source_exclusions.csv; the same list as in RUN-C001"),
        ("Known limitations", limits), ("Verification status", "Automatic checks only. Not checked by a person; it does not establish anything about meaning")]
    pick = lambda lv: [r for r in inventory if r["level"] == lv]
    report.research_workbook(folder / "full_text" / "full_corpus_passage_inventory.xlsx", "Full-corpus passage inventory", about("Paragraph and sentence", "Not applicable") + [("Use", "This file holds the complete literary texts. It is for your own research and should not be passed on with the results.")], {"paragraphs": pick("paragraph"), "sentences": pick("sentence")})
    report.research_workbook(folder / "yuannu_chapter_scene_mapping.xlsx", "Yuannü: chapters and research scenes", about("Chapter and scene", "Chinese characters without punctuation", "Chapter limits of the Word files are found in the PDF by comparing the two texts. Five chapter numbers were read from the page images by eye, because the recognised text lacks them."),
                             {"scenes": scenes, "word chapters": word, "pdf chapters": pdf_chapters, "differences": moved})
    report.research_workbook(folder / "passage_provenance_report.xlsx", "Passage provenance", about("Passage", "Not applicable"), {"files": files, "sample passages": sample_rows, "expressions and spans": small, "original markings": marks, "name variant summary": name, "name variant places": places, "other name forms": other, "unreadable speeches": speeches})
    report.research_workbook(folder / "segmentation_validation_report.xlsx", "Segmentation validation", about("Character without blanks", "All characters extracted from each file"), {"checks": checked, "coverage by source": stats, "unresolved signs": listed, "passages with warnings": warned, "breaks not accepted": refused, "exclusions": excluded})
    if record:
        log(project, run_id, "stage5b_segmentation", date)
        append(project.track_b / "corpus_ids.csv", new_ids)
        append(project.track_b / "corpus_links.csv", new_links)
    problems += schema.check(project)
    finish(project, folder, before, metadata(project, run_id, "5B", date, problems, passages=len(rows), new_ids=len(new_ids), new_links=len(new_links), passages_sha256=sources.fingerprint(folder / "full_text" / "passages.csv")))
    lines = [f"# Run report: {run_id} (Stage 5B)", "", "Segmentation and provenance of the complete texts. No frequency, no interpretation.", "", *[f"- {k}: {v}" for k, v in about("Paragraph and sentence", "Not applicable")[:5]], f"- Records: {len(rows)}, made of {len(pick('paragraph'))} paragraphs and {len(pick('sentence'))} sentences inside them; new permanent IDs: {len(new_ids)}; new links: {len(new_links)}", f"- Problems found: {len(problems)}", *[f"  - {p}" for p in problems],
             "", "| Source | Chapters | Scenes | Paragraphs | Sentences | Included | Unresolved | Excluded | Unaccounted for |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
             *[f"| {s['source_id']} | {s['chapters']} | {s['research_scenes']} | {s['paragraphs']} | {s['sentences']} | {s['included_characters']} | {s['unresolved_characters']} | {s['excluded_characters']} | {s['unaccounted_characters']} |" for s in stats],
             "", "Characters are counted without blanks and include punctuation.", "", "## Checks", "", "| Check | Cases | Failures | Result |", "| --- | --- | --- | --- |", *[f"| {c['check']} | {c['cases']} | {c['failures']} | {c['result']} |" for c in checked], "", "## Limits", "", LIMITS, ""]
    (folder / "run_report.md").write_text("\n".join(lines), encoding="utf-8")
    return folder, named, problems
