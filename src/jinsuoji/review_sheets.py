"""Review workbooks for figurative spans and cross-version alignments.
They show the evidence and leave every answer blank. Building one records nothing; importing one needs separate approval."""
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as col
from openpyxl.worksheet.datavalidation import DataValidation

DECISIONS = ("confirm", "revise", "reject", "undecided")
RESULTS = ("confirmed_match", "partial_match", "no_match", "undecided")
CONDITIONS = ("normal", "source_gap", "source_garbling", "other_issue", "unknown")
HEAD, FILL_IN, GROUP = PatternFill("solid", fgColor="1F3A4D"), PatternFill("solid", fgColor="FFF6CC"), PatternFill("solid", fgColor="D9E4EA")
LINE = Border(*[Side(style="thin", color="C9C9C9")] * 4)
WRAP = Alignment(vertical="top", wrap_text=True)
FIRST = 4                                      # first data row


def _font(**k): return Font(name="Arial", size=k.pop("size", 10), **k)


def _start(wb, title, lines, values, example):
    s = wb.active
    s.title = "Start here"
    s.page_setup.orientation, s.page_setup.fitToWidth, s.page_setup.fitToHeight = "landscape", 1, 0
    s.sheet_properties.pageSetUpPr.fitToPage = True
    s.column_dimensions["A"].width, s.column_dimensions["B"].width = 30, 100
    s["A1"] = title
    s["A1"].font = _font(size=14, bold=True)
    r = 3
    for a, b in [("Status of this workbook", "For review. Nothing in it has been decided or imported."), *lines]:
        s.cell(r, 1, a).font, s.cell(r, 2, b).font = _font(bold=True), _font()
        r += 1
    r += 1
    s.cell(r, 1, "To complete when you return it").font = _font(bold=True, size=11)
    for name in ("Reviewer", "Review date (YYYY-MM-DD)", "Approve import (yes or no)"):
        r += 1
        s.cell(r, 1, name).font, s.cell(r, 2).fill, s.cell(r, 2).border = _font(), FILL_IN, LINE
    v = DataValidation(type="list", formula1='"yes,no"', allow_blank=True)
    s.add_data_validation(v)
    v.add(s.cell(r, 2))
    for heading, rows in (("Allowed values", values), ("Example of a completed row (invented, not from the texts)", example)):
        r += 2
        s.cell(r, 1, heading).font = _font(bold=True, size=11)
        for a, b in rows:
            r += 1
            s.cell(r, 1, a).font, s.cell(r, 2, b).font = _font(), _font()
    for row in s.iter_rows(min_row=3):
        for c in row:
            c.alignment = WRAP
    return s


def _sheet(wb, name, shown, answers, rows, widths, choices, check):
    """One row per case. Blue heading: evidence, locked by convention. Yellow: the reviewer's answers."""
    s = wb.create_sheet(name)
    heads = shown + answers + ["check"]
    for i, h in enumerate(heads, 1):
        s.cell(2, i, "For reading" if i == 1 else "Your answers" if i == len(shown) + 1 else "Automatic" if i == len(heads) else None)
        s.cell(3, i, h)
        for r in (2, 3):
            c = s.cell(r, i)
            c.font, c.fill, c.alignment, c.border = _font(bold=True, color="FFFFFF" if r == 3 else "000000"), HEAD if r == 3 else GROUP, WRAP, LINE
        s.column_dimensions[col(i)].width = widths.get(h, 16)
    s.row_dimensions[3].height = 42
    s["A1"] = "Yellow cells are for your answers. All other cells are evidence and should stay as they are."
    s["A1"].font = _font(italic=True)
    for n, row in enumerate(rows, FIRST):
        for i, h in enumerate(heads, 1):
            c = s.cell(n, i, row.get(h))
            c.font, c.alignment, c.border = _font(), WRAP, LINE
            if h in answers:
                c.fill = FILL_IN
        at = {h: f"{col(i)}{n}" for i, h in enumerate(heads, 1)}
        s.cell(n, len(heads), check(at))
        longest = max(sum(2 if ord(k) > 0x2e80 else 1 for k in str(row.get(h) or "")) / widths.get(h, 16) for h in heads)
        s.row_dimensions[n].height = min(400, max(60, 14 * (longest + 1.5)))
    last = FIRST + len(rows) - 1
    for h, allowed in choices.items():
        v = DataValidation(type="list", formula1='"' + ",".join(allowed) + '"', allow_blank=True, showErrorMessage=True, errorTitle="Value not in the list", error="Choose a value from the list.")
        s.add_data_validation(v)
        k = col(heads.index(h) + 1)
        v.add(f"{k}{FIRST}:{k}{last}")
    k = col(len(heads))
    s.conditional_formatting.add(f"{k}{FIRST}:{k}{last}", FormulaRule(formula=[f'{k}{FIRST}="complete"'], fill=PatternFill("solid", bgColor="D5F0DC")))
    s.freeze_panes = s.cell(FIRST, 2)
    s.page_setup.orientation, s.page_setup.fitToWidth, s.page_setup.fitToHeight = "landscape", 1, 0
    s.sheet_properties.pageSetUpPr.fitToPage = True
    return s


SPAN_ANSWERS = ["reviewer_decision", "revised_span_text", "revised_start", "revised_end", "figurative_target", "source_image", "figurative_relation",
                "lexical_items_that_remain_literal", "evidence", "reviewer_reason", "reviewer", "review_date"]


def spans(path, span_rows, table, passages, texts, sample=80):
    """span_rows: current status; table: figurative_spans.csv; texts: extractions by path. Existing spans only, all still open."""
    text = {p["passage_id"]: p for p in passages}
    raw = {t["span_id"]: t for t in table}
    rows = []
    for s in span_rows:
        t, p = raw[s["span_id"]], text[s["passage_id"]]
        whole, w = texts[p["relative_path"]].normal.text, sample if p["language"] == "zh" else 2 * sample
        a, b = p["char_start"] + int(t["start_in_passage"]), p["char_start"] + int(t["end_in_passage"])   # the span table counts Word chapters by paragraph
        origin = {"quoted_not_analysed": "Computational candidate. The dissertation quotes this sentence (Example 3) but does not analyse the image"}.get(t["scope"], "Computational candidate based on wording")
        rows.append(dict(span_id=s["span_id"], source_id=s["source_id"], passage_id=s["passage_id"], span_text=s["span_text"], start_in_passage=int(t["start_in_passage"]), end_in_passage=int(t["end_in_passage"]),
                         start_in_source=a, end_in_source=b, related_expression_ids=s["related_expression_ids"], words_inside_and_their_own_status=s["words_inside"].replace("; ", "\n"),
                         proposed_figure_type=f"{s['figure_type']} (proposed)", figure_marker=s["figure_marker"], origin_of_candidate=origin, annotation_status=s["annotation_status"], verification_status=s["verification"],
                         passage_text=p["normalised_text"], context_in_source=whole[max(0, a - w):a] + "【" + whole[a:b] + "】" + whole[b:b + w]))
    shown = list(rows[0])
    wb = Workbook()
    _start(wb, "Figurative span review", [
        ("What to decide", "Whether the whole span works as one figurative image. The status of the single words does not change."),
        ("A word inside a span", "It can stay literal. 下弦月, 月亮 and 满月 can name the real moon while the comparison around them is a simile. In Yuannü, glass and the glass window are not metaphors only because the face is seen as a moon."),
        ("The three Example 3 spans", "FS-008 to FS-010 are computational candidates. The dissertation quotes the sentence but does not analyse this image."),
        ("Proposed figure type", "It rests on the wording only and is not a decision."),
        ("Positions", "Counted from 0; the end is the position after the last character. They refer to passage_text. If you revise the text, you can leave both positions blank when the new text occurs only once in the passage."),
        ("Undecided", "A valid answer. Please give a short reason.")],
        [("reviewer_decision", "confirm, revise, reject or undecided. Revise needs revised_span_text."), ("figurative_target", "What is described"), ("source_image", "What it is compared with or seen as"),
         ("figurative_relation", "For example simile, metaphor or other, in your own words"), ("lexical_items_that_remain_literal", "Words inside the span that keep their ordinary meaning")],
        [("passage_text", "The road was a grey ribbon that evening."), ("reviewer_decision", "revise"), ("revised_span_text", "The road was a grey ribbon"), ("revised_start / revised_end", "0 / 26"),
         ("figurative_target", "the road"), ("source_image", "a grey ribbon"), ("figurative_relation", "metaphor"), ("lexical_items_that_remain_literal", "road"), ("evidence", "Wording of the sentence"), ("reviewer_reason", "The time expression is not part of the image")])

    def check(c):
        d, t = c["reviewer_decision"], c["revised_span_text"]
        here = f'IF({c["revised_start"]}="",(LEN({c["passage_text"]})-LEN(SUBSTITUTE({c["passage_text"]},{t},"")))/LEN({t})=1,EXACT(MID({c["passage_text"]},{c["revised_start"]}+1,{c["revised_end"]}-{c["revised_start"]}),{t}))'
        return (f'=IF({d}="","waiting for your decision",IF({c["reviewer_reason"]}="","please add a reason",IF({d}<>"revise","complete",'
                f'IF({t}="","please add the revised text",IF(IFERROR({here},FALSE),"complete","revised text and position do not match the passage")))))')
    wide = dict(span_text=34, passage_text=48, context_in_source=48, words_inside_and_their_own_status=30, origin_of_candidate=30, revised_span_text=30, evidence=30, reviewer_reason=36, lexical_items_that_remain_literal=24,
                figurative_target=20, source_image=20, figurative_relation=20, span_id=10, start_in_passage=10, end_in_passage=10, start_in_source=10, end_in_source=10, revised_start=10, revised_end=10, check=24, passage_id=18)
    _sheet(wb, "Spans", shown, SPAN_ANSWERS, rows, wide, {"reviewer_decision": DECISIONS}, check)
    wb.save(path)
    return rows


ALIGN_ANSWERS = ["reviewer_decision", "revised_alignment_result", "revised_source_condition", "evidence", "reviewer_notes", "reviewer", "review_date"]


def alignments(path, aligned, passages):
    text = {p["passage_id"]: p for p in passages}
    rows = []
    for a in aligned:
        pa, pb = text[a["passage_a"]], text[a["passage_b"]]
        rows.append(dict(alignment_event_id=a["alignment_event_id"], source_a=a["source_a"], passage_a=a["passage_a"], text_a=pa["normalised_text"], source_b=a["source_b"], passage_b=a["passage_b"], text_b=pb["normalised_text"],
                         recorded_proposal=a["alignment_result"], recorded_source_condition=a["source_condition"], extraction_status_a=pa["extraction_status"], extraction_status_b=pb["extraction_status"],
                         unresolved="yes: proposal, not confirmed" if a["unresolved"] == "yes" else "no", note=a["note"]))
    wb = Workbook()
    _start(wb, "Cross-version alignment review", [
        ("What to decide", "Whether the two passages correspond, and separately whether one of the sources has a problem at this place."),
        ("Two separate answers", "A passage can be a partial match and garbled at the same time."),
        ("Passage limits", "The passages are extracts chosen for the validation sample. A partial match can come from where an extract begins or ends."),
        ("What not to conclude", "An alignment does not show an addition, an omission, a translation strategy or the translator's intention."),
        ("Recorded proposals", "They keep their original wording from the sample stage. All 12 are still unconfirmed.")],
        [("reviewer_decision", "confirm (the recorded proposal is right), revise, reject or undecided"), ("revised_alignment_result", ", ".join(RESULTS)), ("revised_source_condition", ", ".join(CONDITIONS))],
        [("reviewer_decision", "revise"), ("revised_alignment_result", "partial_match"), ("revised_source_condition", "source_garbling"), ("evidence", "The second sentence of text B is unreadable"), ("reviewer_notes", "First sentence corresponds; second cannot be judged")])
    check = lambda c: (f'=IF({c["reviewer_decision"]}="","waiting for your decision",IF(AND({c["reviewer_decision"]}="revise",{c["revised_alignment_result"]}=""),"please choose a result",'
                       f'IF({c["revised_source_condition"]}="","please choose a source condition",IF({c["evidence"]}&{c["reviewer_notes"]}="","please add evidence or a note","complete"))))')
    wide = dict(text_a=50, text_b=60, note=30, evidence=34, reviewer_notes=36, revised_alignment_result=20, revised_source_condition=20, recorded_proposal=22, recorded_source_condition=22, extraction_status_a=20, extraction_status_b=20, check=26, passage_a=18, passage_b=18)
    _sheet(wb, "Alignments", list(rows[0]), ALIGN_ANSWERS, rows, wide,
           {"reviewer_decision": DECISIONS, "revised_alignment_result": RESULTS, "revised_source_condition": CONDITIONS}, check)
    wb.save(path)
    return rows
