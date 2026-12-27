"""Module 10. Sample outputs: CSV tables, one Excel file, three charts and a run report. Descriptive only."""
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from .tables import write_report

NOTE = "Sample passages only. Descriptive. Provisional annotations are not findings."


def tables(folder, named):
    for name, rows in named.items():
        write_report(folder / f"{name}.csv", rows)


def workbook(path, named, title="Jinsuo Ji sample outputs", note=NOTE):
    wb = Workbook()
    s = wb.active
    s.title = "Read me"
    s["A1"] = title
    s["A1"].font = Font(name="Arial", size=14, bold=True)
    s["A2"] = note
    s["A4"], s["B4"] = "Sheet", "Rows"
    for n, (name, rows) in enumerate(named.items(), 5):
        s.cell(n, 1, name)
        s.cell(n, 2, len(rows))
    s.column_dimensions["A"].width = 34
    for name, rows in named.items():
        s = wb.create_sheet(name[:31])
        cols = list(rows[0]) if rows else ["note"]
        s.append(cols)
        for r in rows:
            s.append([_cell(r[c]) for c in cols])
        for i, c in enumerate(cols, 1):
            longest = max([len(c)] + [sum(2 if ord(k) > 0x2e80 else 1 for k in str(r[c]).split("\n")[0]) for r in rows[:200]])
            s.column_dimensions[get_column_letter(i)].width = min(48, max(10, longest + 2))
            s.cell(1, i).fill = PatternFill("solid", fgColor="1F3A4D")
        s.freeze_panes = "B2"
        s.auto_filter.ref = s.dimensions
    for s in wb.worksheets:
        for row in s.iter_rows():
            for c in row:
                head = c.row == 1 and s.title != "Read me"
                if c.coordinate != "A1" or head:
                    c.font = Font(name="Arial", size=10, bold=head or (s.title == "Read me" and c.row == 4), color="FFFFFF" if head else "000000")
                c.alignment = Alignment(vertical="top", wrap_text=s.title != "Read me")
    wb.save(path)


def marking_workbook(path, named):
    """Marking validation: the summary first, then one sheet for each group the author asked to see."""
    m = named["marking_validation"]
    pick = lambda k, v: [r for r in m if r[k] == v]
    workbook(path, {"summary": named["marking_validation_summary"], "text exact": pick("text_match", "exact_match"), "text partial": pick("text_match", "partial_match"),
                    "text mismatch": pick("text_match", "mismatch"), "no comparable text": pick("text_match", "no_comparable_text"),
                    "unique in document": pick("location_status", "unique_document_location"), "unique on page": pick("location_status", "unique_page_location"),
                    "ambiguous on page": pick("location_status", "ambiguous_on_page"), "unlocated": pick("location_status", "unlocated"),
                    "outside sample": pick("validation_sample", "outside the sample"), "sample position unknown": pick("validation_sample", "position unknown")},
             "Original markings: validation report",
             "Three separate questions: same record as the register, same text as the register, known place in the document. The register was itself extracted from these files, so agreement shows that the result can be repeated, not that it was checked independently.")


def _cell(v):
    v = v if isinstance(v, (int, float)) else str(v)
    if isinstance(v, str):
        v = "".join(c for c in v if c == "\n" or c >= " ")
        return "'" + v if v[:1] == "=" else v
    return v


def charts(folder, keyword, status):
    import matplotlib
    matplotlib.use("Agg")
    import logging
    import matplotlib.pyplot as plt
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    plt.rcParams.update({"font.family": ["Liberation Sans", "DejaVu Sans"], "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#c9c9c9", "text.color": "#191919", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#191919"})
    groups = ["MOON", "GLASS", "STREET", "SMILE"]
    for lang, unit in (("zh", "Chinese"), ("en", "English")):
        rows = keyword[lang]
        names = sorted({r["source_id"] for r in rows})
        fig, axes = plt.subplots(1, len(names), figsize=(3.4 * len(names) + 1.2, 3), sharey=True, layout="constrained", squeeze=False)
        for ax, s in zip(axes[0], names):
            n = {r["group"]: r["raw_matches"] for r in rows if r["source_id"] == s}
            size = next(r for r in rows if r["source_id"] == s)
            bars = ax.barh(groups[::-1], [n.get(g, 0) for g in groups[::-1]], color="#257de0", height=0.5)
            ax.bar_label(bars, padding=3, color="#191919")
            ax.set(xlim=(0, max(r["raw_matches"] for r in rows) + 1))
            ax.set_title(f"{s}\n{size['denominator']} {size['denominator_unit']}", fontsize=10)
            ax.set_xticks([])
            ax.spines["bottom"].set_visible(False)
            ax.tick_params(length=0)
        fig.suptitle(f"Raw matches, {unit} sample", x=0.01, ha="left", fontweight="bold")
        fig.supxlabel("Dictionary matches in selected\npassages. Not metaphors." if lang == "en" else "Dictionary matches in selected passages, not complete texts. Not metaphors.", x=0.01, ha="left", fontsize=9, color="#666666")
        fig.savefig(folder / f"chart_sample_raw_matches_{lang}.png", dpi=160, metadata={"Software": None})
        plt.close(fig)
    sources = sorted({r["source_id"] for r in status})
    order, colour = ["metaphorical", "literal", "false_match", "undecided"], ["#257de0", "#f47230", "#00b894", "#f2a600"]
    c = Counter((r["source_id"], r["status"]) for r in status)
    used = [(o, k) for o, k in zip(order, colour) if any(c[(s, o)] for s in sources)]
    fig, ax = plt.subplots(figsize=(8, 3), layout="constrained")
    left = dict.fromkeys(sources, 0)
    for o, k in used:
        v = [c[(s, o)] for s in sources]
        bars = ax.barh(sources, v, left=[left[s] for s in sources], color=k, height=0.5, label=o.replace("_", " "), edgecolor="white", linewidth=2)
        ax.bar_label(bars, labels=[n or "" for n in v], label_type="center", color="#191919")
        for s, n in zip(sources, v):
            left[s] += n
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(length=0)
    done = sum(r["result"] == "verified" for r in status)
    fig.suptitle("Metaphor status as currently coded: provisional", x=0.01, ha="left", fontweight="bold")
    fig.supxlabel(f"{done} of {len(status)} decisions are verified. Counts are occurrences, coded separately in each source.", x=0.01, ha="left", fontsize=9, color="#666666")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncols=len(used), frameon=False)
    fig.savefig(folder / "chart_metaphor_status_provisional.png", dpi=160, metadata={"Software": None})
    plt.close(fig)


def unresolved(status, tags, span_rows, alignments, claims, flags, links, evidence):
    """Every question that still needs a person. Built from the data, so it shrinks as decisions arrive."""
    note = {e["evidence_id"]: e for e in evidence}
    rows = []
    def add(kind, target, item, question, basis=""):
        rows.append(dict(case_id=f"UC-{len(rows) + 1:03d}", kind=kind, target_id=target, item=item, question=question, evidence=basis))
    reason = {}
    for f in flags:
        if f["dimension"] == "metaphor":
            reason.setdefault(f["expression_id"], []).append(f["detail"])
    for s in status:
        if s["result"] != "verified":
            add("metaphor status", s["expression_id"], f"{s['expression']} ({s['source_id']})", f"Now {s['status']}, {s['result']}. " + (" ".join(reason.get(s["expression_id"], [])) or "Needs your confirmation."))
    for t in tags:
        ev = [note[l["evidence_id"]] for l in links if (l["target_id"], l["dimension"], l["value"]) == (t["target_id"], "category", t["category_code"])]
        levels = {e["level"] for e in ev}
        against = (t["action"] == "confirm" and "expression" not in levels) or (t["action"] == "withdraw" and "expression" in levels) or t["action"] == "propose"
        if against and t["category_code"] != "GRIEVANCE":
            add("category", t["target_id"], t["category_code"], f"Now {t['action']}. Dissertation evidence is at {' and '.join(sorted(levels)) or 'no'} level.", "; ".join(f"p. {e['dissertation_page']} [{e['level']}]" for e in ev))
    for s in span_rows:
        if s["annotation_status"] == "undecided" or s["verification"] == "unverified":
            add("figurative span", s["span_id"], f"{s['span_text']} ({s['source_id']})", "Is the whole span figurative? This is separate from the status of its words.")
    for a in alignments:
        if a["unresolved"] == "yes":
            add("alignment", a["alignment_event_id"], f"{a['passage_a']} and {a['passage_b']}", f"{a['alignment_result']}, {a['source_condition']}: {a['status']}.")
    for c in claims:
        if c["status"] == "unresolved":
            add("source edition", c["test_id"], c["source_id"], f"{c['finding']}. Claim {c['claim_id']} stays as published.")
    return rows


def run_report(path, meta, named, integrity, problems):
    ok = lambda rows, word: f"{sum(word in r['result'] for r in rows)} of {len(rows)}"
    done = sum(r["result"] == "verified" for r in named["annotation_status"])
    lines = [f"# Run report: {meta['run_id']}", "", NOTE, "", f"- Date: {meta['date']}", f"- Programme version: {meta['programme_version']}", f"- Scope: {meta['scope']}",
             f"- Python {meta['python_version']}; " + ", ".join(f"{k} {v}" for k, v in meta["packages"].items()), "", "## Integrity", "",
             f"- Original files unchanged before the run: {ok(integrity['before'], 'unchanged')}", f"- Original files unchanged after the run: {ok(integrity['after'], 'unchanged')}",
             f"- Track A tables unchanged: {ok(integrity['track_a'], 'unchanged')}", f"- History tables with earlier rows unchanged: {ok(integrity['history'], 'unchanged')}",
             f"- Problems found: {len(problems)}", *[f"  - {p}" for p in problems], "", "## Language settings", ""]
    for t in meta["tokenisers"]:
        lines.append(f"- {t['language']}: {t['tokeniser']} {t['tokeniser_version']}, {t['mode']}, dictionary {t['dictionary']}, counted in {t['unit']}")
    lines += ["", "## Annotation status", "", f"- Verified metaphor decisions: {done} of {len(named['annotation_status'])}", f"- Unresolved cases: {len(named['unresolved_cases'])}",
              f"- Waiting workbooks: {'; '.join(meta['pending_workbooks']) or 'none'}", "", "## Markings", "", "| Question | Result | Markings |", "| --- | --- | --- |",
              *[f"| {r['question']} | {r['result']} | {r['all_markings']} |" for r in named["marking_validation_summary"]], "", "## Frequency", "",
              "- Every rate is a `sample_passage_rate`. Its denominator is the length of selected passages, not of a complete text.",
              "- Chinese and English are in separate tables, because a rate per character and a rate per word cannot be compared.", "", "## Outputs", "", "| Table | Rows |", "| --- | --- |", *[f"| {k} | {len(v)} |" for k, v in named.items()], ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def research_workbook(path, title, about, sheets):
    """One report: a first sheet with scope, units, rules and limits, then the tables. Long tables are written without cell-by-cell styling."""
    from openpyxl.cell import WriteOnlyCell
    wb = Workbook(write_only=True)
    s = wb.create_sheet("About this report")
    s.column_dimensions["A"].width, s.column_dimensions["B"].width = 30, 110
    def cell(sheet, v, bold=False, color="000000", size=10, fill=None):
        c = WriteOnlyCell(sheet, value=_cell(v))
        c.font, c.alignment = Font(name="Arial", size=size, bold=bold, color=color), Alignment(vertical="top", wrap_text=True)
        if fill:
            c.fill = fill
        return c
    s.append([cell(s, title, True, size=14)])
    s.append([])
    for k, v in about:
        s.append([cell(s, k, True), cell(s, v)])
    s.append([])
    s.append([cell(s, "Sheets", True), cell(s, "\n".join(f"{n}: {len(r)} rows" for n, r in sheets.items()))])
    dark = PatternFill("solid", fgColor="1F3A4D")
    for name, rows in sheets.items():
        s = wb.create_sheet(name[:31])
        cols = list(rows[0]) if rows else ["note"]
        for i, c in enumerate(cols, 1):
            longest = max([len(c)] + [sum(2 if ord(k) > 0x2e80 else 1 for k in str(r[c])[:60]) for r in rows[:150]])
            s.column_dimensions[get_column_letter(i)].width = min(48, max(10, longest + 2))
        s.freeze_panes = "B2"
        s.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(rows) + 1}"
        s.append([cell(s, c, True, "FFFFFF", fill=dark) for c in cols])
        for r in rows or [{"note": "No rows"}]:
            s.append([cell(s, r[c]) for c in cols])
    wb.save(path)
