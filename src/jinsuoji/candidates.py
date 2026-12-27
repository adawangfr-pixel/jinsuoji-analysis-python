"""Stage 5D, part 2. Finds the approved forms in the sentences of the Stage 5B run.
The search reads the text and writes lists. It never changes a text and never decides what a match means."""
import json
import re
import time
import datetime
from collections import Counter, defaultdict
from . import counts, dictionary_v1, dictionary_v11, dictionary_v12, fullcorpus, report, rundiff, sources
from .tables import check_schema, write_report

DICTIONARIES = {"1.0": (dictionary_v1, "dictionary_v1.json"), "1.1": (dictionary_v11, "dictionary_v1_1.json"), "1.2": (dictionary_v12, "dictionary_v1_2.json")}
GROUPS = ("dissertation_derived", "quoted_only", "legacy_keyword")
ROLES = {"approved_form": "independent_approved_forms", "approved_addition": "independent_additions", "separate_form": "independent_separate_forms"}
MEANING = "A match shows that a listed form stands at this place. It does not show metaphor, meaning, importance or a translation strategy."


class SearchError(RuntimeError):
    pass


def pattern(form, language, capitals=False):
    """Chinese: the exact string. English: whole words; a space or hyphen of the form may be a space, a hyphen or a line break."""
    if language == "zh":
        return re.compile(re.escape(form))
    parts = [re.escape(p).replace("'", "['’]") for p in re.split(r"[ -]", form)]
    return re.compile(r"(?<![A-Za-z])" + r"(?:-\s?|\s)".join(parts) + r"(?![A-Za-z])", 0 if capitals else re.I)


def find(entries, text, language, source_id, fold=lambda t: t):
    """All listed forms in one sentence. Forms on the same words become one match with several term IDs."""
    line, spans, compounds = fold(text), {}, defaultdict(list)
    for e in entries:
        if e["language"] != language:
            continue
        for f in e["search_forms"]:
            if f["only_in_sources"] and source_id not in f["only_in_sources"]:
                continue
            if f["needed_in_sentence"] and not pattern(f["needed_in_sentence"], language).search(line):
                continue
            for m in pattern(f["form"], language, f["respect_capitals"]).finditer(line):
                spans.setdefault(m.span(), {}).setdefault(e["term_id"], f)
        for c in e["compounds_not_counted"]:
            for m in pattern(c["compound"], language).finditer(line):
                compounds[e["term_id"]].append((*m.span(), c))
    return [dict(start=a, end=b, terms=t) for (a, b), t in sorted(spans.items())], compounds


def overlaps(found, compounds):
    """Longest form first. A shorter match inside a longer one stays in the list, marked as contained."""
    for m in found:
        a, b = m["start"], m["end"]
        around = [n for n in found if n is not m and n["start"] <= a and b <= n["end"]]
        inside = [c for t in m["terms"] for c in compounds.get(t, []) if c[0] <= a and b <= c[1]]
        beside = [n for n in found if n["start"] < a < n["end"] < b or a < n["start"] < b < n["end"]]
        m["container"] = min(around, key=lambda n: (-(n["end"] - n["start"]), n["start"])) if around else None
        m["compound"] = inside[0][2] if inside else None
        m["beside"] = beside
        m["same_entry"] = next((n for n in beside if n["start"] < a and set(n["terms"]) & set(m["terms"])), None)      # "first watch of the night": one expression, two forms
        m["status"] = "contained" if around or inside else "partial_overlap" if beside else "independent"
    return found


def counted(m):
    """Independent matches: not inside a longer form, and not a second form of one entry on the same words."""
    return m["overlap_status"] != "contained" and not m["contained_in"].startswith("same entry")


def segmentation(tokens, a, b):
    """Extra information only (R-01): how the word segmentation cuts the matched characters."""
    near = [t for t in tokens if t.start < b and t.end > a]
    words = " | ".join(t.text for t in near)
    if near and near[0].start == a and near[-1].end == b:
        return "same_word" if len(near) == 1 else "several_words", words
    return ("inside_longer_word" if len(near) == 1 else "crosses_word_boundary"), words


def search(entries, texts, fingerprints, run_id, settings, excluded=None, known=None):
    """One row per match, for every source on its own. `excluded` holds places the author's rules take out; `known` keeps the match IDs of an earlier run."""
    by, matches, over, norm, full = {e["term_id"]: e for e in entries}, [], [], [], []
    for sid, t in texts.items():
        lang, n = "en" if sid.startswith("GC") else "zh", max([int(i.rsplit("-", 1)[1]) for k, i in (known or {}).items() if k[0] == sid], default=0)
        fold = t.pipe.fold if lang == "zh" else (lambda x: x)
        wide = settings[f"context_{lang}"]
        for k, (r, tokens) in enumerate(zip(t.rows, t.raw_tokens)):
            text = r["normalised_text"]
            found, compounds = find(entries, text, lang, sid, fold)
            for m in list(found):
                at = (sid, r["passage_id"], int(r["start_offset"]) + m["start"], int(r["start_offset"]) + m["end"])
                if excluded and at in excluded:
                    excluded[at]["found"] = dict(context_before=text[max(0, m["start"] - wide):m["start"]], context_after=text[m["end"]:m["end"] + wide])
                    found.remove(m)
                    continue
                m["id"] = (known or {}).get(at)
                if not m["id"]:
                    n += 1
                    m["id"] = f"RM-{sid}-{n:05d}"
            found = overlaps(found, compounds)
            for m in found:
                a, b, ids = m["start"], m["end"], list(m["terms"])
                es, form = [by[i] for i in ids], m["terms"][ids[0]]
                surface, offset = text[a:b], int(r["start_offset"])
                searched = fold(surface).replace("’", "'")
                cut, words = segmentation(tokens, a, b) if lang == "zh" else ("not_applicable", "not_applicable")
                rules = list(dict.fromkeys(x for e in es for x in e["matching_rules"])) + (["R-06"] if m["compound"] else []) + (["R-09"] if len(ids) > 1 else [])
                changed = searched != surface
                if changed:
                    rules.append("R-12")
                    norm.append(dict(match_id=m["id"], source_id=sid, passage_id=r["passage_id"], position=t.place(r, a), original_form=surface, normalised_form=searched, rule="character variant (variants_zh.csv)" if lang == "zh" else "apostrophe", change_to_the_text="none"))
                one = lambda key: "; ".join(dict.fromkeys(e[key] for e in es))
                matches.append(dict(match_id=m["id"], run_id=run_id, match_status="raw_match", source_id=sid, source_version=r["text_version"], source_fingerprint=fingerprints[sid, r["provenance"][-13:-1]], term_id=ids[0], shared_with_term_ids="; ".join(ids[1:]) or "none", term=es[0]["term"], language=lang, listed_form=form["form"], form_role=form["role"], surface_form=surface, normalised_form=searched if changed else "same", possible_category=one("category_code"), category_level=one("category_level"),
                                    evidence_class=one("search_form_evidence"), reporting_group=es[0]["reporting_group"], keyword_status=one("keyword_status"), paragraph_id=r["parent_passage_id"], sentence_id=r["passage_id"], start_offset=offset + a, end_offset=offset + b, position=t.place(r, a), raw_sentence_start=r["raw_start"], page_reference=r["page_reference"], chapter_reference=r["chapter_reference"], research_scene=r["research_scene"],
                                    context_before=text[max(0, a - wide):a], context_after=text[b:b + wide], matching_rules="; ".join(rules), overlap_status=m["status"], contained_in=m["container"]["id"] if m["container"] else f"compound: {m['compound']['compound']}" if m["compound"] else f"same entry: {m['same_entry']['id']}" if m["same_entry"] else "none", word_segmentation=cut, segmented_words=words, false_positive_risk=max((e["false_positive_risk"] for e in es), key=("low", "medium", "high").index)))
                near = lambda j: t.rows[j]["normalised_text"] if 0 <= j < len(t.rows) and t.rows[j]["chapter_reference"] == r["chapter_reference"] else ""
                full.append(dict(match_id=m["id"], source_id=sid, sentence_id=r["passage_id"], sentence_before=near(k - 1), sentence=text, sentence_after=near(k + 1)))
                if m["status"] != "independent":
                    big = m["container"]
                    over.append(dict(match_id=m["id"], source_id=sid, sentence_id=r["passage_id"], term_id=ids[0], surface_form=surface, overlap_status=m["status"], other_match_ids=big["id"] if big else "; ".join(x["id"] for x in m["beside"]) or "none", other_term_ids="; ".join(big["terms"]) if big else "; ".join(i for x in m["beside"] for i in x["terms"]) or "none",
                                     other_form=text[big["start"]:big["end"]] if big else m["compound"]["compound"] if m["compound"] else "; ".join(text[x["start"]:x["end"]] for x in m["beside"]), reason="longer listed form" if big else m["compound"]["reason"] if m["compound"] else "two forms of one entry share words; counted once" if m["same_entry"] or any(set(x["terms"]) == set(m["terms"]) for x in m["beside"]) else "the two forms share characters; both are counted", counted="no" if m["status"] == "contained" or m["same_entry"] else "yes"))
    return matches, over, norm, full


def doubtful(matches):
    """Matches a person should look at first (R-11). Nothing is removed. The codes state a formal reason and no judgement."""
    out = []
    for m in matches:
        why = []
        if m["contained_in"].startswith("compound"):
            why.append("listed_compound")
        if m["word_segmentation"] in ("inside_longer_word", "crosses_word_boundary") and m["overlap_status"] != "contained":
            why.append(m["word_segmentation"])
        if m["overlap_status"] == "partial_overlap":
            why.append("partial_overlap")
        if m["form_role"] == "separate_form":
            why.append("separate_form")
        if m["false_positive_risk"] in ("medium", "high"):
            why.append(f"{m['false_positive_risk']}_risk_term")
        if m["shared_with_term_ids"] != "none" and ";" in m["possible_category"]:
            why.append("two_possible_categories")
        if why:
            out.append({k: m[k] for k in ("match_id", "source_id", "term_id", "term", "surface_form", "sentence_id", "context_before", "context_after", "overlap_status", "word_segmentation")} | dict(reason_codes="; ".join(why), look="later" if why == ["medium_risk_term"] else "first", reviewer_decision="", reviewer_note=""))
    return sorted(out, key=lambda r: r["look"])


def frequencies(entries, matches, sizes):
    """Counts per entry. Entries that share the same words show the same matches; column shared says so."""
    base, rows = 10000, []
    for sid, size in sizes.items():
        lang = "en" if sid.startswith("GC") else "zh"
        mine = defaultdict(list)
        for m in matches:
            if m["source_id"] == sid:
                for i in [m["term_id"]] + ([] if m["shared_with_term_ids"] == "none" else m["shared_with_term_ids"].split("; ")):
                    mine[i].append(m)
        for e in entries:
            if e["language"] != lang:
                continue
            own, limit = mine[e["term_id"]], {s for f in e["search_forms"] for s in f["only_in_sources"]}
            ind = [m for m in own if counted(m)]
            roles = Counter(role(e, m) for m in ind)
            rows.append(dict(source_id=sid, term_id=e["term_id"], term=e["term"], language=lang, possible_category=e["category_code"], reporting_group=e["reporting_group"], searched="no: limited to other sources" if limit and sid not in limit else "yes", raw_matches=len(own), independent_matches=len(ind), contained_matches=len(own) - len(ind),
                             **{c: roles[r] for r, c in ROLES.items()}, shared_with="; ".join(sorted({x for m in own for x in [m["term_id"], *m["shared_with_term_ids"].split("; ")]} - {e["term_id"], "none"})) or "none", denominator=size, denominator_unit="Chinese characters" if lang == "zh" else "English words", independent_per_10000=round(len(ind) * base / size, 2)))
    return rows


def role(entry, match):
    text = re.sub(r"[-\s]+", " ", (match["surface_form"] if match["normalised_form"] == "same" else match["normalised_form"]).replace("’", "'"))
    return next(f["role"] for f in entry["search_forms"] if re.sub("-", " ", f["form"]).lower() == text.lower())


def summary(matches, key):
    """Each match once, whatever the number of its term IDs."""
    out = []
    for k in dict.fromkeys(m[key] for m in matches):
        for sid in dict.fromkeys(m["source_id"] for m in matches):
            own = [m for m in matches if m[key] == k and m["source_id"] == sid]
            if own:
                c = sum(not counted(m) for m in own)
                out.append({key: k, "source_id": sid, "raw_matches": len(own), "independent_matches": len(own) - c, "contained_matches": c})
    return out


def source_status(project, texts, matches):
    """The six registered sources, the text group and what happened to each."""
    group = defaultdict(list)
    for r in project.table("corpus_sources"):
        if r["source_id"] in counts_ids(project):
            group[r["source_id"]].append(r)
    out = []
    for sid, rs in group.items():
        own = [m for m in matches if m["source_id"] == sid]
        c = sum(not counted(m) for m in own)
        out.append(dict(source_id=sid, files=len(rs), text_group=text_group(sid), counted_in_unique_texts="yes" if rs[0]["count_in_totals"] == "yes" else "no: same text as JSJ-PDF", status="processed" if sid in texts else "SKIPPED", sentences=len(texts[sid].rows) if sid in texts else 0, raw_matches=len(own), independent_matches=len(own) - c, contained_matches=c, source_warning=rs[0]["reason"] if rs[0]["eligibility"] == "eligible_with_warning" else "none"))
    return out


def counts_ids(project):
    return list(dict.fromkeys(r["source_id"] for r in project.table("corpus_sources") if r["eligibility"].startswith("eligible")))


def text_group(sid):
    return {"JSJ-PDF": "JSJ text 1", "JSJ-RTF": "JSJ text 1", "JSJ-V2": "JSJ text 2 (Wenji vol. 2)", "GC-PDF": "GC text", "YN-DOCX": "YN text 1 (Word)", "YN-PDF": "YN text 2 (PDF)"}[sid]


def same_text(texts, a="JSJ-PDF", b="JSJ-RTF"):
    join = lambda s: "".join(r["normalised_text"] for r in texts[s].rows)
    return join(a) == join(b)


def by_version(freq, matches, texts):
    """JSJ-PDF and JSJ-RTF hold one text. It is counted once, after a check that both give the same matches."""
    seen = lambda s: [(m["term_id"], m["surface_form"], m["start_offset"], m["overlap_status"]) for m in matches if m["source_id"] == s]
    if not same_text(texts) or seen("JSJ-PDF") != seen("JSJ-RTF"):
        raise SearchError("JSJ-PDF and JSJ-RTF do not give the same matches")
    keep = ("term_id", "term", "language", "possible_category", "reporting_group", "searched", "raw_matches", "independent_matches", "contained_matches", "shared_with", "denominator", "denominator_unit", "independent_per_10000")
    return [dict(text_group=text_group(r["source_id"]), source_ids="JSJ-PDF; JSJ-RTF" if r["source_id"] == "JSJ-PDF" else r["source_id"]) | {k: r[k] for k in keep} for r in freq if r["source_id"] != "JSJ-RTF"]


def split_words(entries, t):
    """English words that the printed line break has cut (trou- ble). They are not joined; possible losses are only counted."""
    forms = {f["form"].lower() for e in entries if e["language"] == "en" for f in e["search_forms"]}
    out = []
    for r in t.rows:
        for m in re.finditer(r"([A-Za-z]+)-\s+([A-Za-z]+)", r["normalised_text"]):
            if (m.group(1) + m.group(2)).lower() in forms:
                out.append(f"{m.group(0)} ({r['passage_id']})")
    return out


def run(project, run_id, base_run="RUN-C002", date=None, record=True, version="1.0", previous=None):
    began, clock = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), time.perf_counter()
    folder, date, before = fullcorpus.start(project, run_id, "5D", date)
    book, name = DICTIONARIES[version]
    d = book.build(project)
    stored = project.config / name
    if not stored.exists() or stored.read_text(encoding="utf-8") != book.dump(d):
        raise SearchError(f"config/{name} is missing or differs from the approved workbook. Run `dictionary` first")
    bad = book.problems(project, d)
    if bad:
        raise SearchError(f"Dictionary V{version} is not ready:\n" + "\n".join(bad))
    texts, pipes, base_meta = counts.load(project, base_run)
    missing = set(counts_ids(project)) - set(texts)
    if missing:
        raise SearchError(f"Sources without text: {sorted(missing)}")
    entries = [e for e in d["entries"] if e["status"] == "active"]
    prints = {(r["source_id"], r["sha256"][:12]): r["sha256"] for r in project.table("sources")}
    excluded = {(r["source_id"], r["sentence_id"], int(r["start_offset"]), int(r["start_offset"]) + len(r["surface_form"])): dict(r) for r in d.get("excluded_places", [])}
    old = rundiff.load(project, previous) if previous else None
    matches, over, norm, full = search(entries, texts, prints, run_id, project.settings["candidates"], excluded, rundiff.known_ids(old) if old else None)
    sizes = {s: sum(t.pipe.count(r["normalised_text"]) if not s.startswith("GC") else sum(k.kind == "word" for k in ks) for r, ks in zip(t.rows, t.raw_tokens)) for s, t in texts.items()}
    freq = frequencies(entries, matches, sizes)
    named = {"term_frequency_by_source": freq, "term_frequency_by_version": by_version(freq, matches, texts), "overlap_review": over, "normalisation_log": norm, "false_positive_review_candidates": doubtful(matches), "matches_by_group": summary(matches, "reporting_group"), "matches_by_category": summary(matches, "possible_category"), "source_processing_status": source_status(project, texts, matches)}
    sentences = {r["passage_id"]: r for t in texts.values() for r in t.rows}
    problems = [f"{m['match_id']}: the offset does not lead back to the text" for m in matches if not leads_back(m, sentences)]
    problems += [f"Excluded place not found: {k}" for k, r in excluded.items() if "found" not in r]
    if version != "1.0":
        named |= rundiff.details(project, matches, sentences, excluded)
    if hasattr(book, "extra"):
        more, wrong = book.extra(project, d, matches)
        named, problems = named | more, problems + wrong
    if old:
        named |= rundiff.compare(old, matches, d, excluded, rundiff.changes(project, book.CHANGES))
    table = project.table("schemas")
    for k, v in ({"raw_matches": matches} | named).items():
        problems += check_schema(v, table, f"outputs/{k}")
    folder.mkdir(parents=True)
    for k, v in ({"raw_matches": matches} | named).items():        # an empty table keeps its columns
        write_report(folder / f"{k}.csv", v, [c["column"] for c in table if c["table"] == f"outputs/{k}"])
    report.tables(folder / "full_text", {"raw_matches_with_sentences": full})
    (folder / "raw_matches.json").write_text(json.dumps(matches, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    (folder / name).write_text(book.dump(d), encoding="utf-8")
    (folder / "dictionary_validation_report.md").write_text(book.report(project, d, bad), encoding="utf-8")
    lost = split_words(entries, texts["GC-PDF"])
    (folder / "stage5D_run_report.md").write_text(run_report(project, run_id, base_run, date, d, entries, matches, named, sizes, lost), encoding="utf-8")
    if old:
        (folder / f"difference_report_{previous}_{run_id}.md").write_text(rundiff.report(old, matches, named, d, previous, run_id, date, getattr(book, "NO_EFFECT", rundiff.NO_EFFECT)), encoding="utf-8")
    if record:
        fullcorpus.log(project, run_id, "stage5d_candidates", date, pipes)
    made = {p.name: sources.fingerprint(p) for p in sorted(folder.glob("*")) if p.is_file()}
    fullcorpus.finish(project, folder, before, fullcorpus.metadata(project, run_id, "5D", date, problems, based_on=dict(run_id=base_run, passages_sha256=base_meta["passages_sha256"]), previous_run=previous or "none", dictionary=dict(version=d["version"], sha256=sources.fingerprint(stored), sources=d["sources"]), code_sha256={p.name: sources.fingerprint(p) for p in sorted((project.root / "src" / "jinsuoji").glob("*.py"))} or "installed package",
                                                                       started_utc=began, runtime_seconds=round(time.perf_counter() - clock, 1), source_fingerprints={r["relative_path"]: r["sha256"] for r in project.table("sources")}, source_status={r["source_id"]: r["status"] for r in named["source_processing_status"]}, result_sha256=made, metaphor_decisions_written=0))
    return folder, {"raw_matches": matches} | named, problems


def leads_back(m, sentences):
    """The stored offsets must give exactly the matched words in the unchanged text."""
    r = sentences[m["sentence_id"]]
    a = m["start_offset"] - int(r["start_offset"])
    return r["normalised_text"][a:a + len(m["surface_form"])] == m["surface_form"] and m["end_offset"] - m["start_offset"] == len(m["surface_form"])


def run_report(project, run_id, base_run, date, d, entries, matches, named, sizes, lost):
    ind = lambda rows: sum(map(counted, rows))
    st = named["source_processing_status"]
    unit = {s: "Chinese characters" if not s.startswith("GC") else "English words" for s in sizes}
    zero = lambda lang: [e for e in entries if e["language"] == lang and not any(r["raw_matches"] for r in named["term_frequency_by_source"] if r["term_id"] == e["term_id"])]
    show = lambda es: ", ".join(f"{e['term']} ({e['term_id']})" for e in es) or "none"
    segm = Counter(m["word_segmentation"] for m in matches if m["language"] == "zh")
    L = [f"# Stage 5D: run report ({run_id})", "", f"- Date: {date}", f"- Dictionary: V{d['version']}, {len(entries)} active entries", f"- Passages: sentences of {base_run}", "- Status of every match: `raw_match`", f"- {MEANING}", "", "## Sources", "", "| Source | Text | Status | Size | Raw matches | Independent | Contained |", "| --- | --- | --- | --- | --- | --- | --- |",
         *[f"| {r['source_id']} | {r['text_group']} | {r['status']} | {sizes.get(r['source_id'], 0):,} {unit.get(r['source_id'], '')} | {r['raw_matches']} | {r['independent_matches']} | {r['contained_matches']} |" for r in st], "", f"Skipped sources: {', '.join(r['source_id'] for r in st if r['status'] != 'processed') or 'none'}.", "",
         f"The six records together have {len(matches):,} raw matches: {ind(matches):,} independent and {len(matches) - ind(matches):,} contained. JSJ-PDF and JSJ-RTF hold the same text and give the same matches. Counted once, there are {sum(m['source_id'] != 'JSJ-RTF' for m in matches):,} raw and {ind([m for m in matches if m['source_id'] != 'JSJ-RTF']):,} independent matches. These totals describe the size of the table. They are no result about one work, because the other files are also copies or versions of each other.", "",
         "## By reporting group", "", "| Group | Source | Raw | Independent | Contained |", "| --- | --- | --- | --- | --- |", *[f"| {r['reporting_group']} | {r['source_id']} | {r['raw_matches']} | {r['independent_matches']} | {r['contained_matches']} |" for r in named["matches_by_group"]], "", "- `dissertation_derived`: the dissertation discusses the word or its idea.", "- `quoted_only`: the word stands only in a quotation of the dissertation.", "- `legacy_keyword`: old Track B keyword. Six have no analysis in the dissertation. 笑道, smiled and smiling are discussed there, but you placed them in the old group SMILE.", "",
         "## By possible category", "", "The category belongs to the dictionary entry. It says nothing about the single match. Two categories mean that the same words stand under two entries.", "", "| Possible category | Source | Raw | Independent | Contained |", "| --- | --- | --- | --- | --- |", *[f"| {r['possible_category']} | {r['source_id']} | {r['raw_matches']} | {r['independent_matches']} | {r['contained_matches']} |" for r in named["matches_by_category"]], "",
         "## How the search works", "", "1. Each source is searched on its own, sentence by sentence.", "2. Chinese forms are matched as exact strings. The word segmentation is only noted beside the match.", "3. English forms are matched as whole words from the closed list. There is no stemming and no automatic plural.", "4. A shorter form inside a longer listed form is kept and marked `contained`. The same holds for a listed compound such as 街灯. Neither is counted as independent.", "5. The same words under two entries are one match with two term IDs.", "6. `separate_form` marks forms that you wanted listed apart, for example moonlit and release alone. They are independent matches with a column of their own.", "",
         "## For your review", "", f"- `false_positive_review_candidates.csv`: {len(named['false_positive_review_candidates']):,} matches with a formal reason for a check. {sum(r['look'] == 'first' for r in named['false_positive_review_candidates']):,} are marked `first`; the others only belong to a word with medium risk. The decision columns are empty.", f"- `overlap_review.csv`: {len(named['overlap_review'])} contained or partly overlapping matches.", f"- `normalisation_log.csv`: {len(named['normalisation_log'])} matches where the searched form differs from the printed form. The name rules SV-01 and SV-03 to SV-09 changed nothing here, because names are not searched.", f"- Word segmentation of the Chinese matches: {', '.join(f'{k} {v:,}' for k, v in segm.most_common())}.", "",
         "## Entries without a match", "", f"- Chinese: {show(zero('zh'))}", f"- English: {show(zero('en'))}", "", "No match means only that the listed form was not found in these files.", "", "## Limits", "", f"- **GC-PDF** has reading errors in its text layer. Misread words are not found.{' Words cut at a line break may be lost: ' + '; '.join(lost) + '.' if lost else ' No listed single word was found cut at a line break.'}", "- **YN-PDF** was made by recognition software and has errors. **YN-DOCX** lacks phrases and all quotation marks. The two are not merged, and a difference between them can come from the files.", "- **Rates** use Chinese characters for Chinese and words for English. The two units must not be compared.", "- **Compounds:** only listed compounds are set apart. Others, for example 街 in a longer word, are marked in the review list.",
         "- The shareable tables hold a short context. Complete sentences are in the `full_text` folder, which is not part of the package.", f"- 懒怠{', languid and 寂寂 (pending)' if any(e['term_id'] == 'ST-090' and e['status'] == 'held_for_review' for e in d['entries']) else ' and languid'} were not searched.", ""]
    return "\n".join(L)
