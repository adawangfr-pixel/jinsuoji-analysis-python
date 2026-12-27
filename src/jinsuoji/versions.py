"""Cross-version comparison of the registered texts, based on the accepted matches of RUN-C008. It runs no search.

Chinese and Chinese: places are compared through shared wording. The result says what stands at the place.
Chinese and English: sentences are proposed as corresponding. A proposal is graded by its evidence and is never a decision.
A missing form is a fact about two files. It does not show an omission, an addition or a translation strategy."""
from collections import Counter, defaultdict
from . import localtext, textalign, workrun
from .language import pipelines
from .tables import read

SOURCE_RUN = "RUN-C008"
LINKAGE = "derived/unique_text_statistics_C006-C008/position_linkage.csv"
ZH_PAIRS = (("JSJ", "JSJ-PDF", "JSJ-V2"), ("YN", "YN-DOCX", "YN-PDF"))
REACH = 600                           # how far to look for secure shared text around a place
SHOW = 40                             # longest piece of text in a shareable table
GRADES = {"strong": "Both Chinese texts lead to the same English sentences, and a name stands on both sides",
          "medium": "Both Chinese texts lead to the same English sentences",
          "weak": "The two Chinese texts agree only in part, or only one of them has the sentence",
          "insufficient": "The two Chinese texts disagree, or no English sentence was found. No correspondence is claimed"}


def positions(project):
    """The textual positions of RUN-C008, from the accepted derived table."""
    return [r for r in read(project.root / LINKAGE) if r["run_id"] == SOURCE_RUN]


class Flat:
    """The Chinese characters of one source in a row, without punctuation, each with its place."""
    def __init__(self, corpus, source, fold, chapter=None):
        self.text, self.place = "", []
        for r in corpus.sentences[source]:
            if chapter and r["chapter_reference"] != chapter:
                continue
            t, a, v = fold(r["normalised_text"]), int(r["start_offset"]), corpus.version(r)
            for m in textalign.HAN.finditer(t):
                self.text += m.group()
                self.place.append((v, a + m.start(), r["passage_id"]))
        self.index = {(v, o): n for n, (v, o, _) in enumerate(self.place)}


def _short(t):
    return t if len(t) <= SHOW else f"{t[:SHOW // 2]}…{t[-SHOW // 2 + 1:]}"


def chinese_pair(corpus, positions_, work, sa, sb, fold):
    """Differences of two Chinese texts, and the fate of every match of one text in the other. Both directions."""
    chapters = sorted({r["chapter_reference"] for r in corpus.sentences[sa]} - {"not_available"}) or [None]
    in_b = {c: any(r["chapter_reference"] == c for r in corpus.sentences[sb]) for c in chapters}
    diffs, fate, shared, size = [], [], 0, [0, 0]
    by_place = {}
    for p in positions_:
        by_place[p["text_version_id"], int(p["start_offset"]), int(p["end_offset"])] = p
    mine = {s: [p for p in positions_ if s in p["source_ids"].split("; ")] for s in (sa, sb)}
    for c in chapters:
        if c and not in_b[c]:
            raise ValueError(f"{sb} has no chapter {c}")
        a, b = Flat(corpus, sa, fold, c), Flat(corpus, sb, fold, c)
        blocks = textalign.same_language(a.text, b.text)
        shared += sum(n for _, _, n in blocks)
        size[0] += len(a.text)
        size[1] += len(b.text)
        gaps = textalign.differences(a.text, b.text, blocks)
        for i, i2, j, j2 in gaps:
            x, y = a.text[i:i2], b.text[j:j2]
            diffs.append(dict(work=work, chapter=c or "not_available", source_a=sa, source_b=sb, difference="only_in_b" if not x else "only_in_a" if not y else "different_characters", characters_a=len(x), characters_b=len(y), text_a=_short(x), text_b=_short(y),
                              sentence_a=a.place[min(i, len(a.place) - 1)][2], sentence_b=b.place[min(j, len(b.place) - 1)][2], cause="not decided"))
        for one, two, s, t, bl in ((a, b, sa, sb, blocks), (b, a, sb, sa, [(y, x, n) for x, y, n in blocks])):
            to = {}
            for x, y, n in bl:
                for k in range(n):
                    to[x + k] = (y + k, n)
            for p in mine[s]:
                v, start, end = p["text_version_id"], int(p["start_offset"]), int(p["end_offset"])
                idx = [one.index[v, o] for o in range(start, end) if (v, o) in one.index]
                if not idx:
                    continue                       # another chapter
                fate.append(_fate(p, idx, one, two, to, s, t, work, by_place))
    summary = dict(work=work, source_a=sa, source_b=sb, characters_a=size[0], characters_b=size[1], shared_characters=shared, share_of_a=round(shared / size[0], 4), share_of_b=round(shared / size[1], 4), differences=len(diffs))
    return summary, diffs, fate


def _fate(p, idx, one, two, to, s, t, work, by_place):
    """What stands in the other text at the place of one match."""
    i, last = idx[0], idx[-1]
    here = [to.get(k) for k in idx]
    row = dict(work=work, text_position_id=p["text_position_id"], source_id=s, other_source_id=t, matched_form=p["matched_form"], term_id=p["term_id"], counting_status=p["counting_status"], sentence_id=one.place[i][2])
    whole = all(here) and [h[0] for h in here] == list(range(here[0][0], here[0][0] + len(here)))
    if whole:
        a, z = two.place[here[0][0]], two.place[here[-1][0]]
        q = by_place.get((a[0], a[1], z[1] + 1))
        secure = here[0][1] >= textalign.SECURE
        result = "same_form" if q else "same_characters_without_match"
        if q and q["term_id"] != p["term_id"]:
            result = "same_form_other_entry"
        return row | dict(result=result if secure else "not_securely_aligned", other_position_id=q["text_position_id"] if q else f"{a[0]}:{a[1]}-{z[1] + 1}", other_sentence_id=a[2], text_in_other_version=p["matched_form"], evidence=f"shared run of {here[0][1]} characters")
    # not the same characters: is the place itself secure, that is, shared text close on both sides?
    before = next((k for k in range(i - 1, max(-1, i - REACH), -1) if k in to and to[k][1] >= textalign.SECURE), None)
    after = next((k for k in range(last + 1, min(len(one.text), last + REACH)) if k in to and to[k][1] >= textalign.SECURE), None)
    none = dict(other_position_id="none", other_sentence_id="none", text_in_other_version="none")
    if before is None or after is None or to[after][0] <= to[before][0]:
        return row | dict(result="not_securely_aligned", **none, evidence="no secure shared text on both sides")
    stretch, between = after - before - 1, two.text[to[before][0] + 1:to[after][0]]
    at = two.place[min(to[before][0] + 1, len(two.place) - 1)][2]
    evidence = f"shared text on both sides; {stretch} characters stand here and {len(between)} there"
    if len(between) <= stretch / 4 and not any(here):
        return row | dict(result="missing", other_position_id="none", other_sentence_id=at, text_in_other_version=_short(between) or "none", evidence=evidence)
    if stretch <= 60 and len(between) <= 120:
        return row | dict(result="modified", other_position_id="none", other_sentence_id=at, text_in_other_version=_short(between), evidence=evidence)
    return row | dict(result="not_securely_aligned", **none, evidence=evidence)


def english_proposals(project, corpus, fold):
    """Sentence proposals between the English text and each Chinese copy of the story, graded by agreement."""
    names = [(r["name_zh"], r["name_en"]) for r in read(project.config / "alignment_names_v1.csv")]
    repair = [(v["raw"], v["normalised"]) for v in project.settings["search_variants"] if "GC-PDF" in v["sources"]]      # approved for search only; the text is not changed

    def readable(t):
        for a, b in repair:
            t = t.replace(a, b)
        return t
    en = corpus.sentences["GC-PDF"]
    english = [readable(r["normalised_text"]) for r in en]
    found = {}
    for s in ("JSJ-PDF", "JSJ-V2"):
        zh = corpus.sentences[s]
        found[s] = {}
        for a, b, _, both, _ in textalign.bilingual([r["normalised_text"] for r in zh], english, names):
            for i in a:
                found[s][i] = (b, a, [names[k][1] for k in both])
    # which sentences of the two Chinese copies share wording?
    flat = {s: Flat(corpus, s, fold) for s in found}
    number = {s: {r["passage_id"]: n for n, r in enumerate(corpus.sentences[s])} for s in found}
    twin = {s: defaultdict(Counter) for s in found}
    for x, y, n in textalign.same_language(flat["JSJ-PDF"].text, flat["JSJ-V2"].text):
        for k in range(n):
            i, j = number["JSJ-PDF"][flat["JSJ-PDF"].place[x + k][2]], number["JSJ-V2"][flat["JSJ-V2"].place[y + k][2]]
            twin["JSJ-PDF"][i][j] += 1
            twin["JSJ-V2"][j][i] += 1
    rows = []
    for s, o in (("JSJ-PDF", "JSJ-V2"), ("JSJ-V2", "JSJ-PDF")):
        for i, r in enumerate(corpus.sentences[s]):
            target, group, shared = found[s][i]
            others = twin[s].get(i)
            seen = set().union(*[found[o][k][0] for k in others]) if others else None
            grade = "insufficient" if not target or (seen is not None and not seen & set(target)) else "weak" if seen is None or seen != set(target) else "strong" if shared else "medium"
            rows.append(dict(source_id=s, sentence_id=r["passage_id"], sentences_in_group=len(group), english_sentence_ids="; ".join(en[k]["passage_id"] for k in target) or "none", evidence_grade=grade, shared_names="; ".join(shared) or "none", other_chinese_copy="; ".join(corpus.sentences[o][k]["passage_id"] for k in sorted(others)) if others else "no shared text",
                             status="programme proposal, not reviewed"))
    return rows


def example_check(project, proposals):
    """Test against the dissertation: do the proposals lead from the Chinese to the English half of an example? The examples were not used to align."""
    q = read(project.root / "outputs" / "RUN-C004" / "quotations_in_files.csv")
    english = {r["example_number"]: set(r["sentence_ids"].split("; ")) for r in q if r["source_id"] == "GC-PDF"}
    by = {r["sentence_id"]: r for r in proposals}
    out = []
    for r in q:
        if r["source_id"] in ("JSJ-PDF", "JSJ-V2") and r["example_number"] in english:
            for s in r["sentence_ids"].split("; "):
                p = by[s]
                hit = bool(set(p["english_sentence_ids"].split("; ")) & english[r["example_number"]])
                out.append(dict(example_number=r["example_number"], source_id=r["source_id"], sentence_id=s, evidence_grade=p["evidence_grade"], proposed_english_sentences=p["english_sentence_ids"], result="inside the English quotation" if hit else "outside the English quotation"))
    return out


def expressions(positions_, corpus, proposals):
    """For every Chinese match of the story: which listed English forms stand in the proposed English sentences?"""
    where = defaultdict(list)
    for p in positions_:
        if p["source_ids"] == "GC-PDF" and p["counting_status"] == "counted":
            where[corpus.at(p["text_version_id"], int(p["start_offset"]), int(p["end_offset"]), "GC-PDF")["passage_id"]].append(p)
    by, out = {r["sentence_id"]: r for r in proposals}, []
    for p in positions_:
        s = p["source_ids"].split("; ")[0]
        if s not in ("JSJ-PDF", "JSJ-V2") or p["counting_status"] != "counted":
            continue
        z = corpus.at(p["text_version_id"], int(p["start_offset"]), int(p["end_offset"]), s)
        a = by[z["passage_id"]]
        found = [q for i in a["english_sentence_ids"].split("; ") for q in where.get(i, [])]
        out.append(dict(text_position_id=p["text_position_id"], source_id=s, matched_form=p["matched_form"], term_id=p["term_id"], sentence_id=z["passage_id"], evidence_grade=a["evidence_grade"], proposed_english_sentences=a["english_sentence_ids"], listed_english_forms_there="; ".join(f"{q['matched_form']} ({q['term_id']})" for q in found) or "none",
                        result="alignment_insufficient" if a["evidence_grade"] == "insufficient" else "listed_english_forms_present" if found else "no_listed_english_form", status="programme proposal, not reviewed"))
    return out


def references(project):
    """Alignment references that already exist in the project. Their recorded status is repeated, not changed."""
    rows = [dict(reference_id=a["alignment_event_id"], origin="validation sample", side_a=a["passage_a"], side_b=a["passage_b"], recorded_result=a["alignment_result"], source_condition=a["source_condition"], status="confirmed" if a["action"] == "confirm" else "proposal, not confirmed") for a in read(project.track_b / "alignments.csv")]
    q = read(project.root / "outputs" / "RUN-C004" / "quotations_in_files.csv")
    for r in q:
        if r["source_id"] in ("JSJ-PDF", "JSJ-V2"):
            for e in q:
                if e["source_id"] == "GC-PDF" and e["example_number"] == r["example_number"]:
                    rows.append(dict(reference_id=f"EX-{int(r['example_number']):02d}/{r['source_id']}", origin="dissertation example (Track A); places found in Stage 5G", side_a=r["sentence_ids"], side_b=e["sentence_ids"], recorded_result="quoted together in the dissertation", source_condition=r["result"], status="documented in the dissertation"))
    return rows


def overview(project):
    """Every possible comparison of registered texts and what can be done with it."""
    en = sorted({s["analytical_text_id"] for s in project.table("sources") if s["language"] == "en" and s["use_in_stage4"] == "text"})
    return [dict(comparison="Jinsuo ji: AT-JSJ-1 and AT-JSJ-2", kind="Chinese, two versions of one work", state="compared", reason="Shared wording"),
            dict(comparison="Yuannü: Word chapters and 1997 PDF", kind="Chinese, two versions of one work", state="compared", reason="Shared wording, chapter by chapter"),
            dict(comparison="Jinsuo ji and The Golden Cangue", kind="Chinese and English", state="proposals only", reason="Order of the text, names and length; every pair needs your review"),
            dict(comparison="English versions", kind="English, two versions of one work", state="not possible" if len(en) < 2 else "possible", reason=f"Registered English texts: {', '.join(en)}. At least two are needed"),
            dict(comparison="Jinsuo ji and Yuannü", kind="Chinese, two works", state="not aligned", reason="Yuannü is a rewriting. Shared wording alone is not enough evidence for a correspondence"),
            dict(comparison="Yuannü and an English version", kind="Chinese and English", state="not possible", reason="No English version of Yuannü is registered")]


def run(project, run_id=None, date=None):
    """Writes outputs/RUN-V…; reads stored records and the local texts only."""
    w = workrun.start(project, "V", "5F", run_id, date)
    corpus, places = localtext.load(project), positions(project)
    fold = pipelines(project)["zh"].fold
    summaries, diffs, fate = [], [], []
    for work, a, b in ZH_PAIRS:
        s, d, f = chinese_pair(corpus, places, work, a, b, fold)
        summaries.append(s)
        diffs += [dict(difference_id=f"VD-{work}-{n:04d}") | x for n, x in enumerate(d, 1)]
        fate += f
    proposals = english_proposals(project, corpus, fold)
    tests, pairs = example_check(project, proposals), expressions(places, corpus, proposals)
    count = Counter((r["source_id"], r["evidence_grade"]) for r in proposals)
    hits = Counter((r["evidence_grade"], r["result"].startswith("inside")) for r in tests)
    grades = [dict(evidence_grade=g, meaning=t, sentences_jsj_pdf=count["JSJ-PDF", g], sentences_jsj_v2=count["JSJ-V2", g], example_sentences_tested=hits[g, True] + hits[g, False], inside_the_english_quotation=hits[g, True]) for g, t in GRADES.items()]
    fates = Counter((r["work"], r["source_id"], r["other_source_id"], r["result"]) for r in fate if r["counting_status"] == "counted")
    fsum = [dict(work=k[0], source_id=k[1], other_source_id=k[2], result=k[3], positions=n, counting_unit="unique textual positions of RUN-C008, counted matches only") for k, n in sorted(fates.items())]
    esum = [dict(source_id=k[0], evidence_grade=k[1], result=k[2], positions=n, counting_unit="unique textual positions of RUN-C008, counted matches only") for k, n in sorted(Counter((r["source_id"], r["evidence_grade"], r["result"]) for r in pairs).items())]
    named = {"version_overview": overview(project), "chinese_text_summary": summaries, "chinese_text_differences": diffs, "chinese_position_comparison": fate, "chinese_position_summary": fsum,
             "english_sentence_proposals": proposals, "english_proposal_grades": grades, "english_proposal_example_check": tests, "expression_comparison_zh_en": pairs, "expression_comparison_summary": esum, "alignment_references": references(project)}
    ok = sum(r["result"].startswith("inside") for r in tests)
    text = ["# Cross-version comparison", "", "Based on the accepted matches of RUN-C008. No search was run. A difference between two files does not show an omission, an addition or a translation strategy.", "",
            "## What was compared", "", workrun.markdown(named["version_overview"]), "", "## Chinese texts", "", workrun.markdown(summaries), "", "What stands in the other text at the place of a counted match:", "", workrun.markdown(fsum), "",
            "- `same_form`: the same match stands there.", "- `same_characters_without_match`: the characters are the same, but RUN-C008 has no match at exactly this place, for example because a longer form counts there.", "- `modified`: other characters stand between shared text on both sides.", "- `missing`: shared text stands on both sides, and the stretch around the form is absent or almost absent. `evidence` gives its length. A long absent stretch is usually a gap in the file; see `source_quality.csv` in the research report.", "- `not_securely_aligned`: too little shared text nearby. Nothing is claimed.", "- Read `missing` and `modified` in both directions: a form that is missing in one text is an additional form in the other.", "",
            "## Chinese and English", "", f"The proposals use the order of the text, names and sentence length. No translation model is used. As a test, the sentences of the dissertation examples were followed into the English text, once from each Chinese copy ({len(tests)} in all): {ok} led into the English passage quoted there. The examples were not used to make the proposals.", "", workrun.markdown(grades), "", workrun.markdown(esum), "",
            "- `no_listed_english_form` means only that no form of Dictionary V1.2 stands in the proposed sentences. The expression can be translated by any other word.", "- Every proposal waits for your review in the annotation workbook, sheet Cross-version.", ""]
    return w.finish(named, "version_comparison_report.md", text)
