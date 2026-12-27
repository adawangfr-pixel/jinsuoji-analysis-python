"""After Gate 4: the approved import into Track A, the register, the dictionary for the author's decision, the madness note and the approved name variants.
No term is searched and no term is activated."""
import hashlib
import re
from collections import Counter
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import PatternFill
from . import counts, fullcorpus, report, review_sheets, schema, sources, stage5g, tracka
from .dissertation import Dissertation
from .tables import read, check_schema

APPROVAL = dict(addition_id="TA-002", approved_by="Ada Wang", approved_on="2026-12-27")
SAME = ("quoted_zh", "quoted_en", "explicit_observation", "explicit_interpretation", "theoretical_framework", "dissertation_page", "reconstruction_status")
CLASSES = {"direct_lexical_evidence": ("The dissertation comments on the term or its idea, and the term itself stands in that comment", "FFFFFF"),
           "indirect_conceptual_evidence": ("The dissertation speaks about the idea in other words or in the other language. The term itself does not stand in the support", "CFE2F3"),
           "quoted_not_analysed": ("The term stands in a quotation. The dissertation does not comment on it. The quotation is not evidence of an analysis", "FCE0C2"),
           "new_computational_candidate": ("Added for the computational work. The dissertation gives no evidence for the term itself", "E3D5EE")}
LEVEL = {"direct_lexical_evidence": "expression", "indirect_conceptual_evidence": "passage", "quoted_not_analysed": "not analysed", "new_computational_candidate": "not analysed"}
MADNESS = ["Madness and the representation of female subjectivity", "This is a possible research theme. It is not a formally approved thirteenth semantic category. Nothing was added to the 12 categories or to the 166 entries."]


def records(project, old):
    """The proposed records with their wording unchanged. Only the evidence field gets more information, all of it marked as a note."""
    note = {int(r["example_number"]): r["note"] for r in read(project.root / "review" / "stage5G" / "record_notes.csv")}
    out = []
    for r in read(old / "example_records_proposed.csv"):
        n, more = int(r["example_number"]), [f"Evidence IDs refer to outputs/{old.name}/dissertation_evidence_register.csv."]
        if "2005a" in r["evidence_location"]:
            more.append("The 2005 edition (Harbin) is unavailable; the Chinese quotation is known only from the dissertation.")
        if n in note:
            more.append("Note of the reconstruction, not wording of the dissertation: " + note[n])
        out.append(r | dict(addition_id=APPROVAL["addition_id"], evidence_location=" ".join([r["evidence_location"] + "."] + more)))
    return out


def import_report(project, old):
    """Every Track A file before and after. The log must still begin with exactly its earlier bytes."""
    before = {r["file"]: r["current_sha256"] for r in read(old / "integrity_track_a.csv")}
    rows = []
    for name, sha in before.items():
        p = project.track_a / name
        body, now = p.read_bytes(), sources.fingerprint(p)
        result = "unchanged" if now == sha else "CHANGED"
        if name == "additions_log.csv" and now != sha:
            ends = [i + 1 for i, b in enumerate(body) if b == 10]
            result = "one row added; earlier rows byte for byte unchanged" if hashlib.sha256(body[:ends[-2]]).hexdigest() == sha else "CHANGED"
        rows.append(dict(file=name, rows_now=len(read(p)), sha256_before=sha, sha256_after=now, result=result))
    p = project.track_a / "example_records.csv"
    rows.append(dict(file=p.name, rows_now=len(read(p)), sha256_before="file did not exist", sha256_after=sources.fingerprint(p), result="new table"))
    proposed = {r["example_record_id"]: r for r in read(old / "example_records_proposed.csv")}
    new = []
    for r in read(p):
        differs = [k for k in SAME if r[k] != proposed[r["example_record_id"]][k]]
        new.append(dict(example_record_id=r["example_record_id"], example_number=r["example_number"], reconstruction_status=r["reconstruction_status"], dissertation_page=r["dissertation_page"], addition_id=r["addition_id"], same_as_approved_proposal="yes" if not differs else "NO: " + ", ".join(differs),
                        note_added="yes" if "Note of the reconstruction" in r["evidence_location"] else "no"))
    return rows, new


def evidence_class(t):
    if t["evidence_class"] == "explicitly_discussed":
        return "direct_lexical_evidence" if t["term_stands_in_support"] == "yes" else "indirect_conceptual_evidence"
    return {"quoted_not_analysed": "quoted_not_analysed", "new_proposal": "new_computational_candidate"}[t["evidence_class"]]


def dictionary(project, old):
    """The same 166 entries and IDs, with four evidence classes and a caution where the evidence is weaker than its class suggests."""
    caution = {(r["term"], r["language"], r["category_code"]): r["caution"] for r in read(project.root / "review" / "stage5G" / "evidence_cautions.csv")}
    out = []
    for t in read(old / "proposed_search_terms.csv"):
        c = caution.pop((t["term"], t["language"], t["category_code"]), "none")
        out.append({k: t[k] for k in ("term_id", "term", "language", "category_code", "category")} | dict(evidence_class=evidence_class(t), evidence_caution=c, keyword_status=t["keyword_status"], lexicon_id=t["lexicon_id"], dissertation_page=t["dissertation_page"], supporting_quotation=t["supporting_quotation"], term_in_dissertation=t["term_in_dissertation"], source_version=t["source_version"],
                                                                                              examples=t["examples"], reason=t["reason"], proposed_variants=t["proposed_variants"].replace("14 further forms under review", "14 further forms (SV-03 to SV-07, approved for search)"), unresolved_issues=t["unresolved_issues"], active_in_search="no"))
    if caution:
        raise ValueError(f"Cautions without a term: {list(caution)}")
    return out


def elements(project, diss, terms, records_):
    """Evidence for single words and images, kept apart from the status of the whole example."""
    rows = []
    for r in read(project.root / "review" / "stage5G" / "element_evidence.csv"):
        a, b = diss.cut(r["begins"], r["ends"], int(r["page"]))
        rows.append(dict(example_number=int(r["example_number"]), element=r["element"], language=r["language"], analysis_level=r["analysis_level"], evidence_level=r["evidence_level"].replace(" ", "_"), scope=r["scope"], printed_page=diss.span(a, b), wording=diss.text[a:b], note=r["note"], basis="read one by one"))
    for t in terms:
        for n in t["examples"].split("; "):
            if n != "none":
                both = t["examples"] if "; " in t["examples"] else ""
                rows.append(dict(example_number=int(n), element=t["term"], language=t["language"], analysis_level=LEVEL[t["evidence_class"]] if not (both and t["evidence_class"] == "direct_lexical_evidence") and t["evidence_caution"] == "none" else "passage" if t["evidence_class"] != "quoted_not_analysed" else "not analysed", evidence_level=t["evidence_class"], scope=f"examples {both}" if both else "this example", printed_page=t["dissertation_page"], wording=t["supporting_quotation"], note=t["evidence_caution"], basis=f"dictionary entry {t['term_id']}, {t['category_code']}"))
    got = {r["example_number"] for r in rows}
    rows += [dict(example_number=int(r["example_number"]), element="none listed", language="none", analysis_level="passage", evidence_level="passage_level_only", scope="this example", printed_page=r["dissertation_page"], wording="see the record", note="No single word or image of this example is listed. The comment is about the passage or a group of examples", basis="no dictionary entry") for r in records_ if int(r["example_number"]) not in got]
    return sorted(rows, key=lambda r: (r["example_number"], r["basis"] != "read one by one"))


def madness(project, diss):
    out = []
    for n, r in enumerate(read(project.root / "review" / "stage5G" / "madness_evidence.csv"), 1):
        a, b = diss.cut(r["begins"], r["ends"], int(r["page"]))
        out.append(dict(note_id=f"MN-{n:02d}", printed_page=diss.span(a, b), kind=r["kind"], evidence_group="main evidence" if r["page"] in ("31", "36") else "other mention", wording=diss.text[a:b], note=r["note"]))
    return out


def variants(project, old, texts, base):
    """Every place with its original form, and what the approved rules change in the counts."""
    _, places, effect = counts.variant_tables(project, texts, base)
    seen = {(r["original_form"], int(r["character_offset"])): r for r in read(old / "name_variant_review.csv")}
    rule = {v["variant_id"]: v for v in project.settings["search_variants"]}
    relation = {r["position"]: r["relation_to_word_text"] for r in read(project.root / "outputs" / "RUN-C002" / "name_variant_places.csv")}
    image = {r["position"] for r in read(project.root / "review" / "stage5G" / "sv01_page_reading.csv") if r["page_image_shows"] == "银娣"}
    rows = []
    for p in places:
        if p["rule_id"] not in rule or p["rule_id"] == "SV-02":
            continue
        at, gc = int(p["position"]), p["source_id"] == "GC-PDF"
        s = seen.get((p["raw_form"], at))
        if s:
            basis, word = "Page image read by the assistant", "yes: 银娣" if s["word_text_has_yindi"] == "yes" else "no corresponding text in the Word files"
        elif gc:
            basis, word = "Form and context. The file has no page image to check", "not applicable"
        else:
            how = relation[p["position"]]
            if p["position"] in image:
                basis, word = "Page image read by the assistant", "娣 in a shorter version of the passage" if "shorter version" in how else "no corresponding text in the Word files"
            elif how.startswith("paired"):
                basis, word = "Comparison with the Word text", "yes: 娣"
            else:
                raise ValueError(f"No evidence for 银梯 at {p['position']}")
        rows.append(dict(rule_id=p["rule_id"], source_id=p["source_id"], original_form=p["raw_form"], search_form=p["normalised_form"], page_reference=p["page_reference"], character_position=at, passage_id=p["passage_id"], context=p["context"], status="approved_search_variant" if gc else "confirmed_search_variant", evidence_basis=basis, word_text=word,
                         review_id=s["review_id"] if s else "none", change_to_the_text="none"))
    missing = set(seen) - {(r["original_form"], r["character_position"]) for r in rows}
    if missing:
        raise ValueError(f"Approved places not found: {missing}")
    earlier = {(r["source_id"], r["unit"], r["form"]): r for r in read(project.root / "outputs" / "RUN-C003" / "variant_effects.csv")}
    now = {(r["source_id"], r["unit"], r["form"]): r for r in effect}
    change = []
    for k in sorted(set(now) | set(earlier)):
        n, e = now.get(k), earlier.get(k)
        raw = int((n or e)["raw_count"])
        was = int(e["normalised_count"]) if e else raw
        new = int(n["normalised_count"]) if n else raw
        if was != new:
            change.append(dict(source_id=k[0], unit=k[1], form=k[2], raw_count=raw, normalised_in_RUN_C003=was, normalised_now=new, normalised_denominator_now=int(n["normalised_denominator"]) if n else "same as raw"))
    return rows, change


def _tables(wb, data, wide):
    for name, rows in data.items():
        s = wb.create_sheet(name)
        s.append(list(rows[0]))
        for r in rows:
            s.append(list(r.values()))
        for i, c in enumerate(s[1], 1):
            s.column_dimensions[review_sheets.col(i)].width = wide.get(c.value, 18)
        for row in s.iter_rows():
            for c in row:
                c.alignment, c.font = review_sheets.WRAP, review_sheets._font(bold=c.row == 1, color="FFFFFF" if c.row == 1 else "000000")
                if c.row == 1:
                    c.fill = review_sheets.HEAD
        s.freeze_panes = "A2"


def dictionary_workbook(path, rows, summary, left_out, about):
    n = Counter(r["evidence_class"] for r in rows)
    weak = sum(r["evidence_caution"] != "none" for r in rows)
    wb = Workbook()
    review_sheets._start(wb, "Proposed search dictionary for your decision", [*about,
        ("What to do", "On the sheet Terms, choose approve, revise, reject or undecided for every entry. Then fill in the three yellow cells below."),
        ("What happens next", "Only approved and revised entries enter the active search dictionary. Rejected, undecided and empty entries stay outside."),
        *[(f"{k} ({n[k]})", v[0] + ".") for k, v in CLASSES.items()],
        ("Check first", f"{weak} entries counted as direct evidence are weaker than their class suggests: the comment only cites the word. They have a text in evidence_caution, in red."),
        ("Existing keywords", f"{sum(r['keyword_status'] == 'existing_keyword' for r in rows)} entries carry the 23 keywords already in use, because 街 and street stand under two categories. They are in bold and marked existing_keyword."),
        ("Categories", "The 12 categories are semantic and interpretive. They are not types of metaphor. Approval of a term does not make it a metaphor."),
        ("No counts", "No entry was searched in the literary texts. No frequency is known."), ("懒怠 / languid", "Not in this list, as you decided.")],
        [("author_decision", "approve, revise, reject, undecided"), ("author_revision", "Needed only for revise: your wording, category or variants")],
        [("term", "lamp"), ("author_decision", "revise"), ("author_revision", "Only in the form oil lamp"), ("author_note", "lamp alone is too common")])
    wb.active.column_dimensions["A"].width = 38
    shown = ["term_id", "term", "language", "category_code", "category", "evidence_class", "evidence_caution", "keyword_status", "dissertation_page", "supporting_quotation", "source_version", "examples", "reason", "proposed_variants", "unresolved_issues"]
    answers = ["author_decision", "author_revision", "author_note"]
    check = lambda c: f'=IF({c["author_decision"]}="","waiting for your decision",IF(AND({c["author_decision"]}="revise",{c["author_revision"]}=""),"please add your revision","complete"))'
    s = review_sheets._sheet(wb, "Terms", shown, answers, [{k: r[k] for k in shown} for r in rows], dict(term_id=9, term=18, language=9, category_code=14, category=20, evidence_class=30, evidence_caution=30, keyword_status=16, dissertation_page=11, supporting_quotation=50, source_version=28, examples=10, reason=30, proposed_variants=24, unresolved_issues=38, author_decision=14, author_revision=28, author_note=28, check=22),
                             {"author_decision": ("approve", "revise", "reject", "undecided")}, check)
    for i, r in enumerate(rows, review_sheets.FIRST):
        fill = CLASSES[r["evidence_class"]][1]
        if fill != "FFFFFF":
            for c in range(1, 7):
                s.cell(i, c).fill = PatternFill("solid", fgColor=fill)
        if r["keyword_status"] == "existing_keyword":
            s.cell(i, 2).font = s.cell(i, 8).font = review_sheets._font(bold=True)
        if r["evidence_caution"] != "none":
            s.cell(i, 7).font = review_sheets._font(bold=True, color="B42318")
    s.freeze_panes = "C4"
    last, d, k = len(rows) + 3, review_sheets.col(shown.index("evidence_class") + 1), review_sheets.col(len(shown) + 1)
    s.auto_filter.ref = f"A3:{review_sheets.col(len(shown) + 4)}{last}"
    p = wb.create_sheet("Progress", 2)
    p.append(["evidence_class", "entries", "approve", "revise", "reject", "undecided", "no answer yet"])
    for c in CLASSES:
        r = p.max_row + 1
        p.append([c, f'=COUNTIF(Terms!${d}$4:${d}${last},$A{r})'] + [f'=COUNTIFS(Terms!${d}$4:${d}${last},$A{r},Terms!${k}$4:${k}${last},{x}$1)' for x in "CDEF"] + [f"=B{r}-SUM(C{r}:F{r})"])
    p.append(["total"] + [f"=SUM({x}2:{x}5)" for x in "BCDEFG"])
    for row in p.iter_rows():
        for c in row:
            c.font = review_sheets._font(bold=c.row in (1, 6), color="FFFFFF" if c.row == 1 else "000000")
            if c.row == 1:
                c.fill = review_sheets.HEAD
            elif c.column == 1 and c.row < 6 and CLASSES[c.value][1] != "FFFFFF":
                c.fill = PatternFill("solid", fgColor=CLASSES[c.value][1])
    for i, w in enumerate((32, 11, 11, 11, 11, 12, 15), 1):
        p.column_dimensions[review_sheets.col(i)].width = w
    _tables(wb, {"By category": summary, "Not proposed": left_out}, dict(category=32, reason_not_proposed=60, place_in_dissertation=50, form=20))
    wb.save(path)


def by_category(rows, categories):
    out = []
    for c in categories:
        m = [r for r in rows if r["category_code"] == c["category_code"]]
        out.append(dict(category_code=c["category_code"], category=c["label"], entries=len(m), zh=sum(r["language"] == "zh" for r in m), en=sum(r["language"] == "en" for r in m)) | {k: sum(r["evidence_class"] == k for r in m) for k in CLASSES})
    return out


def madness_note(rows, date):
    L = [f"# Research theme: {MADNESS[0]}", "", f"- Date: {date}", "- Status: note of evidence for a possible research theme", f"- {MADNESS[1]}", "- Page numbers are the printed pages of the 2022 dissertation. The wording is cut from the submitted PDF and not corrected.", ""]
    for g, title in (("main evidence", "Evidence on pages 31 and 36"), ("other mention", "Other mentions in the dissertation")):
        L += [f"## {title}", ""]
        for r in rows:
            if r["evidence_group"] == g:
                L += [f"### Page {r['printed_page']}: {r['kind']}", "", "> " + r["wording"], "", r["note"] + ".", ""]
    return "\n".join(L + ["## What the evidence supports", "", "- Page 36 speaks about the theme directly. It connects the madwoman in literature with \"the raising of female subjectivity\".", "- Page 31 puts a quotation with the word *insane* at the head of Chapter 4. The comment after it speaks of a \"dialectic subjectivity\" and does not use the words *mad* or *insane*.",
                          "- The dissertation's own heading for this part is \"Morbid Subjectivity\" (section 4.1, p. 32). Whether morbidity and madness are one theme is for the author to decide.", "", "## What it does not show", "", "- The paragraph on page 36 is about the madwoman in literature and gives British and American examples. It does not name Ch'i-ch'iao.", "- No list of words for madness exists, and none was searched or counted.", ""])


def import_note(files, new, date):
    s = Counter(r["reconstruction_status"] for r in new)
    return "\n".join(["# Track A import report", "", f"- Addition: {APPROVAL['addition_id']}, approved by {APPROVAL['approved_by']} on {APPROVAL['approved_on']}", f"- Report date: {date}", f"- Result: {len(new)} records added in a new table, `data/track_a/example_records.csv`", f"- Status: {s['dissertation_explicit']} `dissertation_explicit`, {s['unresolved']} `unresolved` (Example 27)", "",
        "## Earlier records", "", "| File | Rows now | Result | SHA-256 before | SHA-256 after |", "| --- | --- | --- | --- | --- |", *[f"| `{r['file']}` | {r['rows_now']} | {r['result']} | {'none' if r['sha256_before'].startswith('file') else '`' + r['sha256_before'][:16] + '`'} | `{r['sha256_after'][:16]}` |" for r in files], "", "The table shows the first 16 characters of each fingerprint. `track_a_import_report.csv` has them in full. The manifest `data/integrity/track_a_manifest.csv` was updated for the log and the new table only.", "",
        "The nine quotations already in `examples.csv` stay where they are, under their own IDs.", "", "## New records", "", "| Record ID | Example | Status | Pages in the dissertation | Same as the approved proposal | Note added |", "| --- | --- | --- | --- | --- | --- |", *[f"| {r['example_record_id']} | {r['example_number']} | {r['reconstruction_status']} | {r['dissertation_page']} | {r['same_as_approved_proposal']} | {r['note_added']} |" for r in new], "",
        "## What to know about the records", "", "- **Wording:** quotations, observations and interpretations are the exact wording of the dissertation. Page numbers in square brackets were added.", "- **Framework:** short labels that name the theory. They are not wording of the dissertation.", "- **Status:** it applies to the example as a whole. It does not say that every word or image in the example was analysed. The evidence for single words is in the sheet `single words and images` of the register.",
        "- **Example 3:** a note separates the discussion of window and \"through\", the interpretation of glass for Examples 3 to 6, and the lithograph simile, which is only quoted.", "- **Example 27:** the comment and the quotation are both kept as printed. A note describes the discrepancy. No other passage is suggested.", "- **2005 edition:** " + stage5g.HARBIN, "- **Notes** stand only in `evidence_location` and are marked as notes.", ""])


def variant_note(rows, change, warnings, date):
    c = Counter((r["rule_id"], r["source_id"], r["original_form"], r["search_form"], r["status"]) for r in rows)
    further = [r for r in rows if r["review_id"] != "none"]
    word = sum(r["word_text"].startswith("yes") for r in further)
    return "\n".join(["# Name variants: normalisation for search", "", f"- Date: {date}", "- Approved by the author on 2026-12-27, for search only", "- No literary text was changed. Each original form and its position are kept in `name_variant_normalisation.csv`", "",
        "## Source warnings", "", *["- " + w.replace(": ", ": ", 1) for w in re.split(r"; (?=[A-Z0-9]+-[A-Z0-9]+: )", warnings)], "", "## Approved forms", "", "| Rule | File | Original form | Searched as | Places | Status |", "| --- | --- | --- | --- | --- | --- |", *[f"| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {n} | `{k[4]}` |" for k, n in sorted(c.items())], "",
        "## Evidence and limits", "", f"- **The {len(further)} further places in YN-PDF:** the printed page shows 银娣 at each one, as read by the assistant from the page image. In the Word files, {word} also have 银娣. The other {len(further) - word} have no corresponding text there, so the page image is the only evidence.", "- **GC-PDF:** the ten places rest on form and context. This file has no page image, so the status is `approved_search_variant` and not `confirmed_search_variant`.", f"- **SV-01 (银梯, 107 places):** approved earlier. {sum(r['evidence_basis'].startswith('Comparison') for r in rows)} places have 娣 at the paired place in the Word text. For the other {sum(r['rule_id'] == 'SV-01' and r['evidence_basis'].startswith('Page') for r in rows)}, the assistant read the page image now, and each one shows 银娣.", "- **SV-02** (包皮) is not a name and is not part of this report.", "",
        "## Effect on normalised counts", "", "The raw counts stay as they are in RUN-C003. The normalised counts of RUN-C003 were made before this approval and are kept. These forms have a new normalised count:", "", "| File | Unit | Form | Raw count | Normalised in RUN-C003 | Normalised now |", "| --- | --- | --- | --- | --- | --- |", *[f"| {r['source_id']} | {r['unit']} | {r['form']} | {r['raw_count']} | {r['normalised_in_RUN_C003']} | {r['normalised_now']} |" for r in change], "",
        "RUN-C003 had no normalised count for English. The value in that column is therefore the raw count. English forms are shown in lower case, as in the English word table.", ""])


def run(project, run_id, base_run="RUN-C002", old_run="RUN-C004", date=None, record=True):
    folder, date, before = fullcorpus.start(project, run_id, "5G", date)
    old, table = project.root / "outputs" / old_run, project.table("schemas")
    texts, _, _ = counts.load(project, base_run)
    diss = Dissertation(project)
    terms, rec = dictionary(project, old), records(project, old)
    categories = project.table("categories")
    el, mad = elements(project, diss, terms, rec), madness(project, diss)
    places, change = variants(project, old, texts, project.settings["frequency"]["rate_base"])
    added = tracka.add_examples(project, rec, APPROVAL)
    files, new = import_report(project, old)
    problems = [f"Track A: {r['file']}" for r in files if r["result"] == "CHANGED"] + [f"{r['example_record_id']}: {r['same_as_approved_proposal']}" for r in new if r["same_as_approved_proposal"] != "yes"]
    named = {"track_a_import_report": files, "track_a_new_records": new, "single_word_evidence": el, "search_dictionary_for_decision": terms, "dictionary_by_category": by_category(terms, categories), "madness_evidence": mad, "name_variant_normalisation": places, "name_variant_effect": change}
    for k, v in named.items():
        problems += check_schema(v, table, f"outputs/{k}")
    if read(project.config / "candidate_terms.csv"):
        problems.append("candidate_terms must stay empty before the author's decision")
    folder.mkdir(parents=True)
    report.tables(folder, named)
    warnings = " | ".join(str(w) for w in [fullcorpus.source_warnings(project)])
    about = [("Run", run_id), ("Processing date", date)]
    status = Counter(r["reconstruction_status"] for r in new)
    ex = read(old / "dissertation_examples.csv")
    report.research_workbook(folder / "final_32_example_register.xlsx", "The 32 examples of the dissertation: final register", about + [("Verification status", f"Reconstruction approved by the author on {APPROVAL['approved_on']} and added to Track A as {APPROVAL['addition_id']}"), ("Status of the examples", f"{status['dissertation_explicit']} dissertation_explicit, {status['unresolved']} unresolved (Example 27)"),
        ("What the status means", "dissertation_explicit applies to the example as a whole. It does not mean that every word or image in it was analysed. See the sheet single words and images."), ("Example 3", "Three things are kept apart: the window with the translation \"through\", the interpretation of glass for Examples 3 to 6, and the lithograph simile, which is quoted and not analysed."), ("Example 27", "Unresolved. The comment, the quotation and their discrepancy are preserved. No other passage is suggested."),
        ("Wording", "Cut from the submitted PDF. Line and paragraph breaks are joined; nothing else is changed."), ("2005 edition", stage5g.HARBIN), ("Historical scope", "2022 dissertation only. No result of the computational work is used here.")],
        {"Track A records": read(project.track_a / "example_records.csv"), "details": ex, "single words and images": el, "evidence": read(old / "dissertation_evidence_register.csv"), "open points": read(old / "unresolved_dissertation_examples.csv")})
    dictionary_workbook(folder / "search_dictionary_for_decision.xlsx", terms, named["dictionary_by_category"], read(old / "terms_not_proposed.csv"), about)
    report.research_workbook(folder / "name_variant_normalisation.xlsx", "Name variants: normalisation for search", about + [("Verification status", "Approved by the author for search only. No text was changed."), ("Source warnings", warnings), ("GC-PDF", "No page image exists. The ten places rest on form and context.")], {"places": places, "effect on counts": change, "rules": [v | dict(sources="; ".join(v["sources"])) for v in project.settings["search_variants"]]})
    for f, text in (("track_a_import_report.md", import_note(files, new, date)), ("madness_evidence_note.md", madness_note(mad, date)), ("name_variant_normalisation_report.md", variant_note(places, change, warnings, date))):
        (folder / f).write_text(text, encoding="utf-8")
    if record:
        fullcorpus.log(project, run_id, "gate4_records", date)
    problems += schema.check(project)
    fullcorpus.finish(project, folder, before, fullcorpus.metadata(project, run_id, "5G", date, problems, based_on=dict(run_id=base_run, stage5g=old_run), track_a=added, terms_searched=0, terms_activated=0))
    return folder, named, problems
