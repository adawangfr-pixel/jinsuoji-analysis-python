"""The sample pipeline: verify, extract, locate, count, compare, report, verify again."""
import datetime
import json
import platform
from importlib.metadata import version
from . import __version__, annotations, compare, extract, frequency, language, markings, passages, report, review_sheets, sources, spans, workbooks
from .tables import read, append, check_schema, write_report

PACKAGES = ("jieba", "matplotlib", "openpyxl", "PyMuPDF", "python-docx", "striprtf")


class IntegrityError(RuntimeError):
    pass


def _stop_if_changed(rows, what):
    bad = [r for r in rows if "unchanged" not in r["result"]]
    if bad:
        raise IntegrityError(f"{what}: " + "; ".join(f"{r.get('relative_path') or r.get('file')} {r['result']}" for r in bad))


def run(project, run_id, date=None, log=True):
    """Process the validation sample and write outputs/<run_id>. Decisions are read, never written."""
    scope = project.require_sample_scope()
    folder = project.root / "outputs" / run_id
    if folder.exists():
        raise FileExistsError(f"{run_id} already exists; choose a new run ID")
    date = date or datetime.date.today().isoformat()
    base, ratio = project.settings["frequency"]["rate_base"], project.settings["comparison"]["expansion_ratio"]

    before = sources.verify_originals(project)
    _stop_if_changed(before, "Original files")
    track_a = sources.verify_track_a(project)
    _stop_if_changed(track_a, "Track A")
    history_check = sources.verify_history(project)
    _stop_if_changed(history_check, "Decision history")

    registered = project.table("sources")
    rules = {r["source_id"]: r for r in project.table("extraction_rules")}
    texts = {s["relative_path"]: extract.extract(sources.path_of(project, s), s, rules[s["source_id"]]) for s in registered if s["use_in_stage4"] == "text"}
    paths = {rel: project.originals / rel for rel in texts}
    issues = [i for rel, x in texts.items() for i in extract.known_issues(x, project.table("known_issues"))]
    prints = compare.analytical_fingerprints(texts)

    windows = read(project.track_b / "passages.csv")
    pas = passages.build(windows, texts, registered, issues)
    seg = passages.segments(pas)
    marks = markings.validate(read(project.track_a / "original_markings_register.csv"), texts, paths)

    pipes = language.pipelines(project)
    lexicon = project.table("lexicon")
    hits = frequency.keyword_matches(pas, lexicon, pipes)
    source_key, scene_key = (lambda r: (r["source_id"],)), (lambda r: (r["source_id"], r["chapter"], r["scene"]))
    rate = lambda lang, key, names, **k: frequency.rate_table(hits, pas, lexicon, pipes, key, names, base, lang, **k)
    by_source = {lang: rate(lang, source_key, ("source_id",)) for lang in ("zh", "en")}
    mark_links = markings.link(marks, pas, "passage_id")
    marks = markings.sample_position(marks, mark_links)

    versions = {}
    for p in pas:
        versions.setdefault(p["passage_id"].rsplit("-", 1)[-1], {})[p["source_id"]] = p
    diffs, pairs = [], []
    for k in sorted(versions):
        if {"JSJ-PDF", "JSJ-V2"} <= set(versions[k]):
            a, b = versions[k]["JSJ-PDF"], versions[k]["JSJ-V2"]
            d = compare.characters(a, b, pipes["zh"].fold, ratio)
            diffs += d
            pairs.append(compare.pair_summary(a, b, d))
    aligned = compare.alignment_report([a for a in read(project.track_b / "alignments.csv")], pas)

    history = annotations.History(project)
    status = history.metaphor_status()
    span_rows = spans.report(history, status)
    first = {p["passage_id"]: p["char_start"] for p in pas}
    for r in span_rows:                   # the span table counts Word chapters by paragraph; report positions in the whole file
        s = history.spans[r["span_id"]]
        r |= dict(char_start=first[r["passage_id"]] + int(s["start_in_passage"]), char_end=first[r["passage_id"]] + int(s["end_in_passage"]))
    links, notes = read(project.track_b / "evidence_links.csv"), read(project.track_b / "evidence_notes.csv")
    waiting = []
    for w in sorted((project.root / "review" / "pending").glob("*.xlsx")):
        waiting.append(f"{w.name}: {workbooks.Import(project, w).run(dry_run=True).status}")

    named = {
        "source_inventory": sources.source_inventory(project, prints),
        "integrity_originals": [b | dict(sha256_after_run=a["current_sha256"], result_after_run=a["result"]) for b, a in zip(before, sources.verify_originals(project))],
        "extraction_report": [dict(source_id=x.source_id, relative_path=rel, units=len(x.raw), unit_kind=x.unit_kind, raw_characters=sum(map(len, x.raw)), normalised_characters=len(x.normal.text),
                                   literary_text_start=x.bounds[0], literary_text_end=x.bounds[1], outside_literary_text=len(x.normal.text) - (x.bounds[1] - x.bounds[0]), page_furniture_lines=len(x.normal.excluded),
                                   page_notes_kept_apart=len(x.notes), paragraphs_detected=len(x.paragraph_starts), unusual_characters=len(extract.unusual_characters(x)),
                                   known_issues=sum(i["source_id"] == x.source_id for i in issues), errors="; ".join(x.errors) or "none") for rel, x in texts.items()],
        "extraction_uncertainties": [dict(kind="known: " + i["kind"], source_id=i["source_id"], relative_path=next(r for r, x in texts.items() if x.source_id == i["source_id"]), unit=i["unit"], char_position=i["char_position"], character="", context=i["context"], note=i["note"]) for i in issues]
                                    + [dict(kind="unusual character", source_id=x.source_id, relative_path=rel, unit=u, char_position=i, character=c if c.isprintable() else f"U+{ord(c):04X}", context="".join(k if k.isprintable() else "□" for k in t), note="Reported, not corrected") for rel, x in texts.items() for i, u, c, t in extract.unusual_characters(x)],
        "excluded_page_furniture": [dict(relative_path=rel, unit=x.labels[u], raw_start=a, raw_end=b, kind=k, text=t) for rel, x in texts.items() for u, a, b, k, t in x.normal.excluded],
        "passage_inventory": pas,
        "segment_inventory": seg,
        "marking_validation": marks,
        "marking_validation_summary": markings.summary(marks),
        "marking_passage_links": mark_links,
        "marking_segment_links": markings.link(marks, seg, "segment_id"),
        "keyword_matches": hits,
        "sample_keywords_zh": by_source["zh"],
        "sample_keywords_en": by_source["en"],
        "sample_keyword_forms_zh": rate("zh", source_key, ("source_id",), by_form=True),
        "sample_keyword_forms_en": rate("en", source_key, ("source_id",), by_form=True),
        "sample_keywords_by_scene_zh": rate("zh", scene_key, ("source_id", "chapter", "scene")),
        "sample_keywords_by_scene_en": rate("en", scene_key, ("source_id", "chapter", "scene")),
        "sample_words_zh": frequency.word_frequency(pas, pipes, "zh"),
        "sample_words_en": frequency.word_frequency(pas, pipes, "en"),
        "concordance": frequency.concordance(hits, pas, project.settings["frequency"]),
        "copy_comparison": pairs,
        "copy_differences": diffs,
        "version_alignment": aligned,
        "annotation_status": status,
        "verified_metaphor_counts": history.verified_counts(),
        "category_status": [t | dict(evidence_levels="; ".join(sorted({n["level"] for l in links for n in notes if l["evidence_id"] == n["evidence_id"] and (l["target_id"], l["dimension"], l["value"]) == (t["target_id"], "category", t["category_code"])})) or "none recorded",
                                     result="provisional") for t in history.current("category")],
        "figurative_spans": span_rows,
        "decision_events": history.events(),
        "unresolved_cases": report.unresolved(status, history.current("category"), span_rows, aligned, read(project.track_b / "claim_tests.csv"), read(project.track_b / "consistency_flags.csv"), links, notes),
    }
    problems = [f"{p['passage_id']}: stored and extracted text differ" for p in pas if p["extraction_status"] == "TEXT_DIFFERS"]
    problems += spans.validate(history.spans.values(), pas, history.expressions.values())
    problems += [f"{m['marking_id']}: register_match {m['register_match']} ({m['register_fields_different']}), text_match {m['text_match']}" for m in marks if m["register_match"] == "no" or m["text_match"] == "mismatch"]
    schema = project.table("schemas")
    for name, rows in named.items():
        problems += check_schema(rows, schema, f"outputs/{name}")
    for part, where in (("config", project.config), ("data/track_a", project.track_a), ("data/track_b", project.track_b), ("data/runs", project.runs)):
        for p in sorted(where.glob("*.csv")):
            if not p.name.startswith("schemas"):              # the tables of the research phase are described in schemas_v1.csv
                problems += check_schema(read(p), schema if any(x["table"] == f"{part}/{p.stem}" for x in schema) else project.table("schemas_v1"), f"{part}/{p.stem}")

    meta = dict(run_id=run_id, date=date, scope=scope, programme_version=__version__, python_version=platform.python_version(), packages={p: version(p) for p in PACKAGES},
                tokenisers=[p.describe() for p in pipes.values()], settings=project.settings, config_sha256={p.name: sources.fingerprint(p) for p in sorted(project.config.iterdir())},
                pending_workbooks=waiting, decision_events_written=0)
    (folder / "review").mkdir(parents=True)
    report.tables(folder, named)
    report.workbook(folder / "sample_outputs.xlsx", {k: v for k, v in named.items() if k not in ("keyword_matches", "excluded_page_furniture")})
    report.charts(folder, by_source, status)
    report.marking_workbook(folder / "marking_validation_report.xlsx", named)
    review_sheets.spans(folder / "review" / "figurative_span_review_workbook.xlsx", span_rows, history.spans.values(), pas, texts)
    review_sheets.alignments(folder / "review" / "alignment_review_workbook.xlsx", aligned, pas)
    for rel, x in texts.items():
        if any(w["file_name"] == rel.rsplit("/", 1)[-1] for w in windows) or x.source_id == "JSJ-RTF":
            write_report(folder / "position_maps" / f"{x.source_id}_{rel.rsplit('/', 1)[-1]}.csv", [dict(normalised_start=i, unit=x.labels[u], raw_start=r, length=n) for i, u, r, n in x.normal.runs()])
    after = sources.verify_originals(project)
    _stop_if_changed(after, "Original files after the run")
    integrity = dict(before=before, after=after, track_a=sources.verify_track_a(project), history=sources.verify_history(project))
    write_report(folder / "integrity_track_a.csv", integrity["track_a"])
    write_report(folder / "integrity_history.csv", integrity["history"])
    (folder / "run_metadata.json").write_text(json.dumps(meta | dict(problems=problems), ensure_ascii=False, indent=2), encoding="utf-8")
    report.run_report(folder / "run_report.md", meta, named, integrity, problems)
    if log:
        zh = pipes["zh"].describe()
        append(project.runs / "runs.csv", [dict(run_id=run_id, run_type="stage4_1_sample", date=date, programme_name="jinsuoji", programme_version=__version__, python_version=platform.python_version(),
               pdf_library="PyMuPDF " + version("PyMuPDF"), docx_library="python-docx " + version("python-docx"), segmenter=f"jieba {zh['tokeniser_version']}", segmenter_mode=zh["mode"], custom_dictionary=zh["dictionary"],
               custom_dictionary_sha256=zh["dictionary_sha256"], lexicon_version=sources.fingerprint(project.config / "lexicon.csv")[:12], parameters=f"see outputs/{run_id}/run_metadata.json", random_seed="not_used")])
    return folder, named, problems
