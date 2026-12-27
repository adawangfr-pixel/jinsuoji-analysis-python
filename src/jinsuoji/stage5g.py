"""Stage 5G run: register of the 32 dissertation examples and a proposed search dictionary, both for review.
Track A stays closed: the example records are written as a proposal. No term is searched in the literary texts."""
import datetime
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from openpyxl import Workbook
from . import counts, fullcorpus, language, report, review_sheets, schema, sources
from .dissertation import Dissertation, evidence, FIRST_PAGE
from .tables import read, check_schema, NA

CHAPTER = {"3": "Chapter 3: Simon, metaphorical gender", "4": "Chapter 4: Flotow, translation practice", "5": "Chapter 5: Spivak, language in three tiers and the third-world translator"}
STATUSES = ("dissertation_explicit", "quoted_not_analysed", "reconstruction_candidate", "not_discussed", "unresolved")
CLASSES = {"explicitly_discussed": "Discussed in the dissertation", "quoted_not_analysed": "In a quotation, not analysed", "new_proposal": "New proposal"}
HARBIN = "The 2005 Harbin edition is not available. Chinese quotations marked 2005a are given as the dissertation prints them, without independent access to that edition."


def register(project, diss):
    """Quotations and statements as one list, each with its printed page and exact wording."""
    quotes, said = diss.quotations(), evidence(project, diss)
    rows = []
    for q in quotes:
        rows.append(dict(example_numbers=str(q["example_number"]), scope="this example", kind="quotation", part=q["part"], printed_pages=q["pages"], section=q["section"], wording=q["wording"], language=q["language"], literary_source=q["work"], cited_as=q["cited_as"], cited_edition=q["edition"], edition_status=q["edition_status"], framework="", note=""))
    for s in said:
        n = s["examples"].split(";")
        rows.append(dict(example_numbers="; ".join(n), scope="this example" if len(n) == 1 else "whole chapter" if len(n) > 8 else "group of examples", kind=s["kind"], part="", printed_pages=s["pages"], section=s["section"], wording=s["wording"], language="en", literary_source="", cited_as="", cited_edition="", edition_status="",
                         framework=s["note"] if s["kind"] == "framework" else "", note=s["note"] if s["kind"] != "framework" else ""))
    order = {"quotation": 0, "introduction": 1, "observation": 2, "interpretation": 3, "framework": 4}
    rows.sort(key=lambda r: (int(r["example_numbers"].split(";")[0]), len(r["example_numbers"]), order[r["kind"]], r["part"]))
    pdf = lambda p: "-".join(str(int(x) + FIRST_PAGE - 1) for x in p.split("-"))
    return quotes, [dict(evidence_id=f"DE-{n:03d}") | dict(list(r.items())[:4]) | dict(printed_pages=r["printed_pages"], pdf_pages=pdf(r["printed_pages"])) | dict(list(r.items())[5:]) for n, r in enumerate(rows, 1)]


def examples(project, quotes, reg):
    """One row per example. The status follows from the evidence; only listed exceptions are set by hand, with a reason."""
    special = {int(r["example_number"]): r for r in read(project.root / "review" / "stage5G" / "example_overrides.csv")}
    issues = defaultdict(list)
    for r in read(project.root / "review" / "stage5G" / "example_issues.csv"):
        issues[int(r["example_number"])].append(r["issue"])
    out = []
    for n in range(1, 33):
        mine = [r for r in reg if str(n) in r["example_numbers"].split("; ")]
        q = [x for x in quotes if x["example_number"] == n]
        part = lambda lang: "\n\n".join((f"{x['part']}. " if len(q) > 1 else "") + x["wording"] for x in q if x["language"] == lang)
        def said(kind):
            rows = sorted((r for r in mine if r["kind"] == kind), key=lambda r: (r["scope"] != "this example", int(r["printed_pages"].split("-")[0]), r["evidence_id"]))
            text = "\n\n".join(f"[p. {r['printed_pages']}{'' if r['scope'] == 'this example' else '; said of examples ' + r['example_numbers'].replace('; ', ', ')}] {r['wording']}" for r in rows)
            how = "explicit" if any(r["scope"] == "this example" for r in rows) else "explicit for a group of examples" if rows else "not_discussed"
            return text or "not_discussed", how
        (obs, obs_how), (inter, inter_how) = said("observation"), said("interpretation")
        named = [r for r in mine if r["kind"] == "framework" and r["scope"] != "whole chapter"]
        frame = "; ".join(f"{r['framework']} (p. {r['printed_pages']})" for r in named) or "none named with this example"
        status = "dissertation_explicit" if "explicit" in (obs_how, inter_how) or "explicit for" in obs_how + inter_how else "quoted_not_analysed"
        reason = "The dissertation comments on it in its own words"
        if n in special:
            status, reason = special[n]["reconstruction_status"], special[n]["reason"]
        out.append(dict(example_id=f"EX-{n:02d}", example_number=n, section=q[0]["section"], dissertation_pages=", ".join(sorted({r["printed_pages"] for r in mine if r["scope"] != "whole chapter"}, key=lambda p: [int(x) for x in p.split("-")])), quotation_pages=", ".join(dict.fromkeys(x["pages"] for x in q)),
                        quoted_zh=part("zh"), quoted_en=part("en"), literary_source="; ".join(dict.fromkeys(x["work"] for x in q)), cited_as="; ".join(f"{x['part']}. {x['cited_as']}" for x in q), cited_edition="; ".join(dict.fromkeys(f"{x['edition']} [{x['edition_status']}]" for x in q)),
                        explicit_observation=obs, observation_about="wording of the translation" if n <= 23 else "added plot or text", observation_status=obs_how, explicit_interpretation=inter, interpretation_status=inter_how, framework_named_here=frame, chapter_framework=CHAPTER[q[0]["section"][0]],
                        evidence_location="; ".join(r["evidence_id"] for r in mine), reconstruction_status=status, status_reason=reason, open_points=" | ".join(issues[n]) or "none"))
    return out


def proposed_records(rows):
    """The same content in the approved form of example_records. Not written to Track A before the author agrees."""
    return [dict(example_record_id=r["example_id"], example_number=r["example_number"], sequence=1, dissertation_page=r["dissertation_pages"], quoted_zh=r["quoted_zh"], quoted_en=r["quoted_en"], explicit_observation=r["explicit_observation"], explicit_interpretation=r["explicit_interpretation"],
                 theoretical_framework=f"{r['framework_named_here']}. {r['chapter_framework']}", evidence_location=f"Quotations: {r['cited_as']}. Evidence: {r['evidence_location']}", reconstruction_status=r["reconstruction_status"], addition_id="not_assigned", supersedes="") for r in rows]


def dictionary(project, diss, quotes):
    """Proposed terms with exact support. Whether the term itself stands in that support is worked out, not claimed."""
    lexicon = {l["lexicon_id"]: l for l in project.table("lexicon")}
    label = {c["category_code"]: c["label"] for c in project.table("categories")}
    body = diss.text.lower()
    inside = [(q["start"], q["start"] + len(q["wording"]), q) for q in quotes]
    rows, code = [], list(label)
    for r in sorted(read(project.root / "review" / "stage5G" / "term_selection.csv"), key=lambda r: code.index(r["category_code"])):
        a, b = diss.cut(r["begins"], r["ends"], int(r["page"]))
        t, wording = r["term"].lower(), diss.text[a:b]
        if r["lexicon_id"] and lexicon[r["lexicon_id"]]["form"] != r["term"]:
            raise ValueError(f"{r['term']} is not {r['lexicon_id']}")
        at = next((q for i, j, q in inside if i <= a and b <= j), None)
        if r["evidence_class"] == "quoted_not_analysed" and not (at and t in wording.lower()):
            raise ValueError(f"{r['term']}: the support is not a quotation with this term")
        found = [m.start() for m in re.finditer(re.escape(t), body)]
        where = [q for i, j, q in inside for m in found if i <= m < j]
        outside = [m for m in found if not any(i <= m < j for i, j, _ in inside)]
        source = "; ".join(dict.fromkeys(f"{q['work']} ({q['cited_as']})" for q in where)) or "not in a quotation"
        rows.append(dict(term_id=f"ST-{len(rows) + 1:03d}", term=r["term"], language=r["language"], category_code=r["category_code"], category=label[r["category_code"]], evidence_class=r["evidence_class"], keyword_status="existing_keyword" if r["lexicon_id"] else "new_candidate", lexicon_id=r["lexicon_id"] or "none",
                         dissertation_page=diss.span(a, b), supporting_quotation=wording, term_stands_in_support="yes" if t in wording.lower() else "no: the support names the idea in other words or in the other language", term_in_dissertation="in the text of the dissertation" + (" and in quotations" if where else "") if outside else "in quotations only" if where else "not in the dissertation",
                         source_version=source, examples=r["examples"].replace(";", "; ") or "none", reason=r["reason"], proposed_variants=r["proposed_variants"] or "none", unresolved_issues=r["unresolved_issues"] or "none", approval="proposed"))
    keys = Counter((r["term"], r["language"], r["category_code"]) for r in rows)
    if max(keys.values()) > 1:
        raise ValueError(f"Repeated: {[k for k, n in keys.items() if n > 1]}")
    return rows


def dictionary_summary(rows, categories):
    out = []
    for c in categories:
        for lang in ("zh", "en"):
            m = [r for r in rows if r["category_code"] == c["category_code"] and r["language"] == lang]
            out.append(dict(category_code=c["category_code"], category=c["label"], language=lang, terms=len(m)) | {k: sum(r["evidence_class"] == k for r in m) for k in CLASSES} | dict(existing_keywords=sum(r["keyword_status"] == "existing_keyword" for r in m), new_candidates=sum(r["keyword_status"] == "new_candidate" for r in m)))
    return out


def example_summary(rows):
    out = [dict(question="Reconstruction status", answer=s, examples=sum(r["reconstruction_status"] == s for r in rows), numbers=", ".join(str(r["example_number"]) for r in rows if r["reconstruction_status"] == s) or "none") for s in STATUSES]
    for k, name in (("observation_status", "Observation"), ("interpretation_status", "Interpretation")):
        for v in ("explicit", "explicit for a group of examples", "not_discussed"):
            m = [str(r["example_number"]) for r in rows if r[k] == v]
            out.append(dict(question=f"{name} by the dissertation", answer=v, examples=len(m), numbers=", ".join(m) or "none"))
    return out


def in_the_files(quotes, texts, fold):
    """Track B: do the supplied files hold the quoted words? Letters only. Says nothing about the cited edition."""
    letters = {"zh": lambda s: [(c, i) for i, c in enumerate(fold(s)) if language.HAN.match(c)], "en": lambda s: [(c.lower(), i) for i, c in enumerate(s) if c.isalpha()]}
    whole = {}
    for sid, t in texts.items():
        lang = "en" if sid == "GC-PDF" else "zh"
        chars, owner = [], []
        for r in t.rows:
            for c, i in letters[lang](r["normalised_text"]):
                chars.append(c)
                owner.append(r["passage_id"])
        whole[sid] = ("".join(chars), owner)
    out = []
    for q in quotes:
        year = q["cited_as"].split(",")[-1].split(":")[0].strip()
        for sid in {"2005a": ("JSJ-PDF", "JSJ-V2"), "1971": ("GC-PDF",), "1997a": ("YN-DOCX", "YN-PDF")}.get(year, ()):
            text, owner = whole[sid]
            clean = re.sub(r"（(?:说|木匠)）|\((?:七巧|Chapter \d+)\)", "", q["wording"])
            parts = [p for p in ("".join(c for c, _ in letters[q["language"]](s)) for s in re.split(r"…+|\.{3}", clean)) if len(p) > 1]
            ids, bad = [], []
            for p in parts:
                i = text.find(p)
                if i >= 0:
                    ids += list(dict.fromkeys(owner[i:i + len(p)]))
                    continue
                k = 8 if q["language"] == "zh" else 16
                hit = next((text.find(p[j:j + k]) - j for j in range(0, max(1, len(p) - k)) if p[j:j + k] in text), None)
                if hit is None:
                    bad.append(f"not found: {p[:30]}")
                else:
                    w = text[max(0, hit):max(0, hit) + len(p) + 12]
                    ops = [(p[a:b], w[c:d]) for o, a, b, c, d in SequenceMatcher(None, p, w, autojunk=False).get_opcodes() if o != "equal" and b < len(p)]
                    bad.append("; ".join(f"{a or 'nothing'} / {b[:40] or 'nothing'}" for a, b in ops[:8]))
                    ids += list(dict.fromkeys(owner[max(0, hit):max(0, hit) + len(p)]))
            out.append(dict(track="B", example_number=q["example_number"], part=q["part"], source_id=sid, pieces=len(parts), pieces_found_letter_for_letter=len(parts) - len(bad), result="same letters" if not bad else "differs", differences=" | ".join(bad) or "none", sentence_ids="; ".join(dict.fromkeys(ids)) or "none", note="quotation / file; punctuation ignored; the cited edition itself was not compared"))
    return out


def name_variants(project):
    """The 14 further forms after 银 in YN-PDF, each on its own. Nothing is normalised."""
    base = project.root / "outputs" / "RUN-C002"
    seen = {r["position"]: r for r in read(project.root / "review" / "stage5G" / "name_variant_reading.csv")}
    rows = []
    for n, r in enumerate(read(base / "other_name_forms.csv"), 1):
        s = seen[r["position"]]
        word = r["word_text_here"] == "银娣"
        rows.append(dict(review_id=f"NV-{n:02d}", original_form=r["form"], pdf_page=r["pdf_page"], printed_page=r["printed_page"], character_offset=r["position"], context=r["context"], word_text_at_this_place="银娣" if word else "none: the Word files lack this stretch", word_text_has_yindi="yes" if word else "no paired text",
                         page_image_shows=s["page_image_shows"], proposed_interpretation=f"The printed page has {s['page_image_shows']}; the text layer reads {r['form']}", evidence_status="candidate_ocr_variant", evidence_basis=("Word text and page image" if word else "Page image") + f", read by the assistant on {s['read_on']}", effect_on_text="none: the text is unchanged"))
    return rows


def english_variants(texts):
    """Two misread forms of Ch'i-ch'iao in GC-PDF: every place, and the counts with and without them."""
    t, rows, n = texts["GC-PDF"], [], Counter()
    for r, ks in zip(t.rows, t.raw_tokens):
        for k in ks:
            n[k.text] += 1
            if k.text in ("Ch'i-chlao", "Chl-ch'iao"):
                line = r["normalised_text"]
                rows.append(dict(review_id=f"GV-{len(rows) + 1:02d}", original_form=k.text, candidate_form="Ch'i-ch'iao", page_reference=r["page_reference"], character_offset=int(r["start_offset"]) + k.start, passage_id=r["passage_id"], context=line[max(0, k.start - 45):k.end + 45], evidence_status="candidate_ocr_variant", evidence_basis="Form and context; the file has no page image to check", effect_on_text="none: the text is unchanged"))
    raw = n["Ch'i-ch'iao"]
    table = [dict(form="Ch'i-ch'iao", raw_count=raw, count_if_candidates_were_accepted=raw + len(rows), status="raw count unchanged; second figure is only a preview"),
             *[dict(form=f, raw_count=n[f], count_if_candidates_were_accepted=0, status="candidate, not applied") for f in ("Ch'i-chlao", "Chl-ch'iao")]]
    return rows, table


def pictures(project, rows, folder):
    """Small cut-outs of the printed page at the 14 places."""
    import pymupdf
    path = next(sources.path_of(project, s) for s in project.table("sources") if s["source_id"] == "YN-PDF")
    folder.mkdir(parents=True)
    out, used = {}, Counter()
    with pymupdf.open(path) as d:
        for r in sorted(rows, key=lambda r: int(r["character_offset"])):
            page, f = d[int(r["pdf_page"]) - 1], r["original_form"]
            chars = [(c["c"], c["bbox"]) for b in page.get_text("rawdict")["blocks"] for l in b.get("lines", []) for s in l["spans"] for c in s["chars"] if not c["c"].isspace()]
            hits = [i for i in range(len(chars) - 1) if chars[i][0] + chars[i + 1][0] == f]
            i = hits[used[(r["pdf_page"], f)]]
            used[(r["pdf_page"], f)] += 1
            a, b = chars[i][1], chars[i + 1][1]
            if abs(a[1] - b[1]) < 6:
                box = pymupdf.Rect(a[0] - 60, a[1] - 5, b[2] + 60, b[3] + 5)
            else:                              # the name runs over two lines
                box = pymupdf.Rect(page.rect.x0 + 20, a[1] - 5, page.rect.x1 - 20, b[3] + 5)
            out[r["review_id"]] = folder / f"{r['review_id']}.png"
            page.get_pixmap(clip=box & page.rect, dpi=200).save(out[r["review_id"]])
    return out


def dictionary_workbook(path, rows, summary, left_out, categories, about):
    wb = Workbook()
    review_sheets._start(wb, "Proposed search dictionary", [
        *about, ("What to decide", "For each term: approve, revise, reject or undecided. Stage 5D searches only approved terms."),
        ("Evidence class", "explicitly_discussed: the dissertation speaks about the term or its idea. quoted_not_analysed: the term stands in a quotation without comment. new_proposal: added for the computational work."),
        ("Categories", "The 12 categories are semantic and interpretive. They are not types of metaphor. A term is placed under a possible category only."),
        ("No counts", "The proposed terms were not searched in the literary texts. No frequency is known or implied."),
        ("懒怠 / languid", "Not in this list, as you decided.")],
        [("author_decision", "approve, revise, reject, undecided"), ("author_revision", "Your wording, category or variants, when you choose revise")],
        [("term", "lamp"), ("author_decision", "revise"), ("author_revision", "Only in the form oil lamp"), ("author_note", "lamp alone is too common")])
    shown = ["term_id", "term", "language", "category_code", "evidence_class", "keyword_status", "dissertation_page", "supporting_quotation", "term_stands_in_support", "term_in_dissertation", "source_version", "examples", "reason", "proposed_variants", "unresolved_issues"]
    answers = ["author_decision", "author_revision", "author_note", "decided_on"]
    check = lambda c: f'=IF({c["author_decision"]}="","waiting for your decision",IF(AND({c["author_decision"]}="revise",{c["author_revision"]}=""),"please add your revision","complete"))'
    review_sheets._sheet(wb, "Terms", shown, answers, [{k: r[k] for k in shown} for r in rows],
                         dict(term_id=9, term=18, language=9, category_code=14, evidence_class=20, keyword_status=16, dissertation_page=11, supporting_quotation=52, term_stands_in_support=24, term_in_dissertation=22, source_version=30, examples=10, reason=32, proposed_variants=26, unresolved_issues=40, author_decision=14, author_revision=28, author_note=28, decided_on=12, check=22),
                         {"author_decision": ("approve", "revise", "reject", "undecided")}, check)
    wb["Terms"].auto_filter.ref = f"A3:T{len(rows) + 3}"
    for name, data in (("By category", summary), ("Not proposed", left_out)):
        s = wb.create_sheet(name)
        s.append(list(data[0]))
        for r in data:
            s.append(list(r.values()))
        for i, c in enumerate(s[1], 1):
            c.font, c.fill = review_sheets._font(bold=True, color="FFFFFF"), review_sheets.HEAD
            s.column_dimensions[review_sheets.col(i)].width = 46 if name == "Not proposed" else 18 if i != 2 else 32
        for row in s.iter_rows(min_row=1):
            for c in row:
                c.alignment = review_sheets.WRAP
                if c.row > 1:
                    c.font = review_sheets._font()
        s.freeze_panes = "A2"
    wb.save(path)


def variant_workbook(path, names, english, table, images, about):
    from openpyxl.drawing.image import Image
    wb = Workbook()
    review_sheets._start(wb, "Name variants for review", [*about, ("What to decide", "Each place on its own. No variant on these sheets is applied to a count."), ("Already approved", "银梯 to 银娣 (SV-01, 107 places). It is not on this list.")],
        [("author_status", "confirmed_search_variant, candidate_ocr_variant, possible_other_character_or_name, unresolved")], [("original_form", "Smlth"), ("author_status", "confirmed_search_variant"), ("author_note", "The page shows Smith")])
    status = ("confirmed_search_variant", "candidate_ocr_variant", "possible_other_character_or_name", "unresolved")
    check = lambda c: f'=IF({c["author_status"]}="","waiting for your decision","complete")'
    wide = dict(context=40, page_image=36, proposed_interpretation=34, evidence_basis=30, word_text_at_this_place=22, evidence_status=22, author_status=26, author_note=30, check=22, original_form=13, effect_on_text=20, passage_id=22)
    s = review_sheets._sheet(wb, "YN-PDF 14 forms", ["review_id", "original_form", "page_image"] + [k for k in names[0] if k not in ("review_id", "original_form")], ["author_status", "author_note"], [r | dict(page_image="") for r in names], wide, {"author_status": status}, check)
    for n, r in enumerate(names, review_sheets.FIRST):
        im = Image(str(images[r["review_id"]]))
        k = 240 / im.width
        im.width, im.height = 240, int(im.height * k)
        s.add_image(im, f"C{n}")
    review_sheets._sheet(wb, "GC-PDF 10 places", list(english[0]), ["author_status", "author_note"], english, wide, {"author_status": status}, check)
    s = wb.create_sheet("GC-PDF counts")
    s.append(list(table[0]))
    for r in table:
        s.append(list(r.values()))
    for row in s.iter_rows():
        for c in row:
            c.font, c.alignment = review_sheets._font(bold=c.row == 1), review_sheets.WRAP
    for i, w in enumerate((18, 12, 34, 52), 1):
        s.column_dimensions[review_sheets.col(i)].width = w
    wb.save(path)


def run(project, run_id, base_run="RUN-C002", date=None, record=True):
    folder, date, before = fullcorpus.start(project, run_id, "5G", date)
    diss = Dissertation(project)
    texts, pipes, _ = counts.load(project, base_run)
    quotes, reg = register(project, diss)
    ex, terms = examples(project, quotes, reg), dictionary(project, diss, quotes)
    categories = project.table("categories")
    by_category, ex_sum = dictionary_summary(terms, categories), example_summary(ex)
    issues = [dict(issue_id=f"DX-{n:02d}", example_id=f"EX-{int(r['example_number']):02d}", level="example unresolved" if any(e["example_number"] == int(r["example_number"]) and e["reconstruction_status"] == "unresolved" for e in ex) else "single point open" if r["question_for_author"].split(":")[0] != "None" else "recorded only", printed_pages=r["page"], field=r["field"], issue=r["issue"], question_for_author=r["question_for_author"])
              for n, r in enumerate(read(project.root / "review" / "stage5G" / "example_issues.csv"), 1)]
    issues.append(dict(issue_id=f"DX-{len(issues) + 1:02d}", example_id="; ".join(e["example_id"] for e in ex if "2005a" in e["cited_as"]), level="source unavailable", printed_pages="20-51", field="Chinese quotation", issue=HARBIN, question_for_author="Can you find a copy of this edition?"))
    issues.append(dict(issue_id=f"DX-{len(issues) + 1:02d}", example_id="; ".join(f"EX-{n}" for n in range(24, 29)), level="claim preserved", printed_pages="45-47", field="Chinese quotation", issue="The dissertation states that there is no Chinese version in Jinsuo Ji. The statement is recorded as published and is not judged here.", question_for_author="None: the comparison of copies belongs to Track B"))
    files = in_the_files(quotes, texts, pipes["zh"].fold)
    names = name_variants(project)
    english, preview = english_variants(texts)
    left_out = read(project.root / "review" / "stage5G" / "terms_not_proposed.csv")
    ev_terms = [dict(term_id=t["term_id"], term=t["term"], language=t["language"], category_code=t["category_code"], evidence_class=t["evidence_class"], dissertation_page=t["dissertation_page"], pdf_page="-".join(str(int(p) + FIRST_PAGE - 1) for p in t["dissertation_page"].split("-")), supporting_quotation=t["supporting_quotation"], term_stands_in_support=t["term_stands_in_support"], examples=t["examples"], source_version=t["source_version"]) for t in terms]
    named = {"dissertation_evidence_register": reg, "dissertation_examples": ex, "example_records_proposed": proposed_records(ex), "example_summary": ex_sum, "unresolved_dissertation_examples": issues, "proposed_search_terms": terms, "search_dictionary_evidence": ev_terms, "dictionary_summary": by_category,
             "terms_not_proposed": left_out, "quotations_in_files": files, "name_variant_review": names, "english_variant_review": english, "english_variant_counts": preview}
    problems = [f"Example {n} has no evidence" for n in range(1, 33) if not any(str(n) in r["example_numbers"].split("; ") and r["kind"] != "quotation" for r in reg)]
    if {"懒怠", "languid"} & {t["term"].lower() for t in terms} or any("languid" in t["proposed_variants"] or "懒怠" in t["proposed_variants"] for t in terms):
        problems.append("懒怠 / languid must stay out of the dictionary")
    table = project.table("schemas")
    for k, v in named.items():
        problems += check_schema(v, table, f"outputs/{k}")

    folder.mkdir(parents=True)
    report.tables(folder, named)
    about = [("Run", run_id), ("Processing date", date), ("Verification status", "Prepared for author review. Not verified. Nothing was added to Track A or to the search dictionary.")]
    head = about + [("Source", f"Dissertation, opening pages and printed pages 1-{diss.pages[-1]}, read completely from the submitted PDF"), ("Wording", "Quotations and statements are cut out of the PDF. Line and paragraph breaks are joined; nothing else is changed. English quotations in the dissertation keep their own spelling."),
                    ("Reconstruction status", "dissertation_explicit: the dissertation comments on the example itself or on a named group with it. unresolved: the comment cannot be matched with the quotation."), ("2005 edition", HARBIN), ("Historical scope", "No result of the computational work is used here.")]
    report.research_workbook(folder / "dissertation_32_examples_reconstruction.xlsx", "The 32 examples of the dissertation", head, {"summary": ex_sum, "examples": ex, "evidence": reg, "open points": issues})
    dictionary_workbook(folder / "proposed_search_dictionary.xlsx", terms, by_category, left_out, categories, about)
    variant_workbook(folder / "name_variant_review.xlsx", names, english, preview, pictures(project, names, folder / "full_text" / "page_cuts"), about + [("Source warnings", fullcorpus.source_warnings(project))])
    (folder / "stage5G_methodological_notes.md").write_text(notes(run_id, date, ex, ex_sum, terms, by_category, files, names, english, diss), encoding="utf-8")
    if record:
        fullcorpus.log(project, run_id, "stage5g_dissertation", date)
    problems += schema.check(project)
    fullcorpus.finish(project, folder, before, fullcorpus.metadata(project, run_id, "5G", date, problems, based_on=dict(run_id=base_run), selection_sha256={p.name: sources.fingerprint(p) for p in sorted((project.root / "review" / "stage5G").glob("*.csv"))}))
    return folder, named, problems


def notes(run_id, date, ex, ex_sum, terms, by_category, files, names, english, diss):
    c = Counter(t["evidence_class"] for t in terms)
    same = Counter((f["source_id"], f["result"]) for f in files)
    return "\n".join([f"# Stage 5G: method ({run_id})", "", f"- Date: {date}", "- Status: prepared for author review; nothing is verified", "- Track A: unchanged. The 32 records wait as `example_records_proposed.csv`", "- Search dictionary: unchanged. `candidate_terms` is still empty", "",
        "## The 32 examples", "", f"The dissertation was read completely before any status was given: the opening pages, printed pages 1 to {diss.pages[-1]}, and the references.", "", "- **Quotations** are found by their number and cut out of the PDF up to the reference in brackets.", "- **Statements** are chosen by the assistant by their first and last words. The programme cuts the exact wording, so no statement is paraphrased.",
        "- **Observation** means what the dissertation says about the wording (Examples 1 to 23) or about an added plot or text (Examples 24 to 32). **Interpretation** means what it concludes from that.", "- A statement about several examples is marked with their numbers.", "- **Framework:** theory that the dissertation names with the example. The theory of the whole chapter is given separately.", "", "| Question | Answer | Examples | Numbers |", "| --- | --- | --- | --- |", *[f"| {r['question']} | {r['answer']} | {r['examples']} | {r['numbers']} |" for r in ex_sum], "",
        "No example is `reconstruction_candidate`: nothing had to be filled in. Single images inside a quotation can still be without comment, for example the lithograph simile in Example 3. The dictionary shows this as `quoted_not_analysed`.", "", HARBIN, "", "## The proposed dictionary", "", f"- {len(terms)} entries: {c['explicitly_discussed']} explicitly discussed, {c['quoted_not_analysed']} quoted but not analysed, {c['new_proposal']} new proposals.", "- An entry is one form in one language under one possible category. 街 and street stand under two categories, so an entry is not always a new word.",
        "- `term_stands_in_support` says whether the form itself is in the supporting wording. The dissertation is written in English, so a Chinese form is often supported by a comment on its English counterpart.", "- The categories were taken from the dissertation in Stage 2. The dissertation does not name these 12 labels itself.", "- No proposed term was searched or counted in the literary texts.", "- 懒怠 and languid are left out.", "",
        "| Category | Language | Terms | Discussed | Quoted | New |", "| --- | --- | --- | --- | --- | --- |", *[f"| {r['category_code']} | {r['language']} | {r['terms']} | {r['explicitly_discussed']} | {r['quoted_not_analysed']} | {r['new_proposal']} |" for r in by_category], "",
        "## Quotations and your files (Track B)", "", "The quoted words were compared with the supplied files, letters only. This is kept apart from the reconstruction. It does not check the cited editions.", "", "| File | Same letters | Differs |", "| --- | --- | --- |", *[f"| {s} | {same[(s, 'same letters')]} | {same[(s, 'differs')]} |" for s in dict.fromkeys(f["source_id"] for f in files)], "",
        "## Name variants", "", f"- **YN-PDF:** all {len(names)} further forms stay `candidate_ocr_variant`. The page image shows 银娣 at each place, as read by the assistant. Six also have 银娣 in the Word text.", f"- **GC-PDF:** {len(english)} places of Ch'i-chlao and Chl-ch'iao are candidates for Ch'i-ch'iao. The file has no page image to check.", "- No candidate is applied to a count, and no text is changed.", "", "## Paragraphs and sentences in RUN-C002", "", "The 14,581 records of Stage 5B are 2,506 paragraphs and 12,075 sentences. Every sentence lies inside a paragraph, so the records overlap by design and are not 14,581 separate passages.", ""])
