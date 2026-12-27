"""POST-RUN CALCULATION. Counts the stored matches of RUN-C006 to RUN-C008 per source record and per unique text.
Reads stored files only. It runs no search, imports nothing from the programme and writes only into its own folder.
Usage, from the project folder: python derived/unique_text_statistics_C006-C008/derive_unique_text_statistics.py [--project FOLDER] [--out FOLDER]"""
import argparse
import csv
import hashlib
import json
import platform
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

RUNS = ("RUN-C006", "RUN-C007", "RUN-C008")
SAME_TEXT = ("JSJ-PDF", "JSJ-RTF")                 # the only two records that share one text version
LANGUAGE = {"zh": "Chinese", "en": "English"}
LABEL = "post_run_calculation"
EXPECTED = {"RUN-C006": (1560, 1288, 1028, 260), "RUN-C007": (1531, 1264, 1005, 259), "RUN-C008": (1543, 1272, 1013, 259)}   # given by the author, compared only
AGREE = ("matched_form", "listed_form", "term_id", "shared_with_term_ids", "overlap_status", "counting_status", "contained_in_position")


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fingerprints(folder):
    return {p.relative_to(folder).as_posix(): sha(p) for p in sorted(folder.rglob("*")) if p.is_file()}


def version_id(m):
    """The registered text version, the second part of `source_version`."""
    found = re.fullmatch(r"[^;]+; (AT-[^;]+); edition: .+", m["source_version"])
    if not found:
        raise ValueError(f"{m['match_id']}: no registered text version in {m['source_version']!r}")
    return found.group(1)


def position(m):
    return f"{version_id(m)}:{m['start_offset']}-{m['end_offset']}"


def prepare(matches):
    """Stored rows plus position and counting status. Nothing is decided anew: both follow from stored fields."""
    by = {m["match_id"]: m for m in matches}
    rows = []
    for m in matches:
        inside = m["contained_in"]
        status = "contained" if m["overlap_status"] == "contained" else "second_form_of_same_entry" if inside.startswith("same entry: ") else "counted"
        target = inside.removeprefix("same entry: ")
        rows.append(dict(match_id=m["match_id"], source_id=m["source_id"], text_version_id=version_id(m), language=m["language"], start_offset=int(m["start_offset"]), end_offset=int(m["end_offset"]), text_position_id=position(m), matched_form=m["surface_form"], listed_form=m["listed_form"], term_id=m["term_id"], shared_with_term_ids=m["shared_with_term_ids"], overlap_status=m["overlap_status"], counting_status=status,
                         contained_in_position=position(by[target]) if target in by else target, entries=1 + (0 if m["shared_with_term_ids"] == "none" else len(m["shared_with_term_ids"].split("; ")))))
    return rows


def link(rows):
    """One row per textual position. A pair is linked only if every field in AGREE is the same in both records."""
    places, out = defaultdict(list), []
    for r in rows:
        places[r["text_position_id"]].append(r)
    for pid, rs in places.items():
        sources = [r["source_id"] for r in rs]
        differ = [k for k in AGREE if len({r[k] for r in rs}) > 1]
        shared = set(sources) <= set(SAME_TEXT)
        if len(sources) != len(set(sources)) or len(rs) > 2 or (len(rs) == 2 and not shared) or differ:
            status = "ambiguous"
        elif len(rs) == 2:
            status = "paired"
        else:
            status = "unmatched" if shared else "single_record_version"
        groups = [rs] if status != "ambiguous" else [[r] for r in rs]      # an ambiguous pair stays apart
        for g in groups:
            ids = {r["source_id"]: r["match_id"] for r in g}
            a = g[0]
            out.append({k: a[k] for k in ("text_position_id", "text_version_id", "language", "start_offset", "end_offset", "matched_form", "term_id", "shared_with_term_ids", "overlap_status", "counting_status", "contained_in_position", "entries")}
                       | dict(source_ids="; ".join(sorted(ids)), number_of_source_records=len(ids), link_status=status, differing_fields="; ".join(differ) or "none", jsj_pdf_match_id=ids.get("JSJ-PDF", "none"), jsj_rtf_match_id=ids.get("JSJ-RTF", "none"), other_match_id="; ".join(i for s, i in ids.items() if s not in SAME_TEXT) or "none"))
    return out


def tally(rows):
    """All counts for one set of rows. The rows are source records or textual positions, as the caller decides."""
    c, good = Counter(r["counting_status"] for r in rows), [r for r in rows if r["counting_status"] == "counted"]
    return len(rows), len(good), c["contained"], c["second_form_of_same_entry"], sum(r["entries"] for r in good)


def write(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    here = Path(__file__).resolve().parent
    a = argparse.ArgumentParser()
    a.add_argument("--project", type=Path, default=here.parents[1])
    a.add_argument("--out", type=Path, default=here)
    o = a.parse_args(argv)
    outputs, out = o.project / "outputs", o.out.resolve()
    if outputs.resolve() == out or outputs.resolve() in out.parents:
        sys.exit("Stopped: the derived tables may not be written into a run folder")
    before = {r: fingerprints(outputs / r) for r in RUNS}
    checks, cross, by_source, by_version, by_id, by_language, linkage, known = [], [], [], [], [], [], [], {}

    def check(run, what, found, wanted, basis):
        checks.append(dict(record_type=LABEL, run_id=run, check=what, calculated=found, compared_with=wanted, basis=basis, result="agrees" if str(found) == str(wanted) else "DIFFERS"))

    twin = {r["measure"]: r for r in read(outputs / "RUN-C001" / "duplicate_text_report.csv")}["Fingerprint of the literary text"]
    check("RUN-C001", "JSJ-PDF and JSJ-RTF hold the same literary text", twin["jsj_pdf"], twin["jsj_rtf"], "duplicate_text_report.csv")
    last = None
    for run in RUNS:
        folder = outputs / run
        meta = json.loads((folder / "run_metadata.json").read_text(encoding="utf-8"))
        stored, status = read(folder / "raw_matches.csv"), read(folder / "source_processing_status.csv")
        check(run, "raw_matches.csv has its original fingerprint", sha(folder / "raw_matches.csv"), meta["result_sha256"]["raw_matches.csv"], "run_metadata.json")
        check(run, "Every record is a raw_match", "; ".join(sorted({m["match_status"] for m in stored})), "raw_match", "raw_matches.csv")
        rows = prepare(stored)
        pos = link(rows)
        group = {r["source_id"]: r["text_group"] for r in status}
        n, total, inside, second, entries = tally(rows)
        un, unique, uin, usec, uent = tally(pos)
        lang = {k: tally([p for p in pos if p["language"] == k]) for k in LANGUAGE}
        links = Counter(p["link_status"] for p in pos)
        # tables
        cross.append(dict(record_type=LABEL, run_id=run, dictionary_version=meta["dictionary"]["version"], source_record_matches=total, unique_text_matches=unique, unique_text_matches_chinese=lang["zh"][1], unique_text_matches_english=lang["en"][1], difference_from_shared_text=total - unique, change_in_source_record_matches="first run" if last is None else total - last[0], change_in_unique_text_matches="first run" if last is None else unique - last[1],
                          all_source_records=n, all_textual_positions=un, contained_source_records=inside, contained_textual_positions=uin, second_form_source_records=second, second_form_textual_positions=usec, entry_level_matches_source_records=entries, entry_level_matches_unique_text=uent, paired_positions=links["paired"], unmatched_positions=links["unmatched"], ambiguous_positions=links["ambiguous"]))
        last = (total, unique)
        for s in status:
            k, own = s["source_id"], [r for r in rows if r["source_id"] == s["source_id"]]
            t = tally(own)
            by_source.append(dict(record_type=LABEL, run_id=run, source_id=k, text_version=group[k], text_version_ids=len({r["text_version_id"] for r in own}), language=LANGUAGE[own[0]["language"]], source_record_matches=t[1], all_source_records=t[0], contained_source_records=t[2], second_form_source_records=t[3], entry_level_matches_source_records=t[4], shares_text_with=next((x for x in SAME_TEXT if k in SAME_TEXT and x != k), "none")))
            check(run, f"source_record_matches, {k}", t[1], s["independent_matches"], "source_processing_status.csv")
            check(run, f"all_source_records, {k}", t[0], s["raw_matches"], "source_processing_status.csv")
        freq = read(folder / "term_frequency_by_version.csv")
        for g in dict.fromkeys(group.values()):
            own = [p for p in pos if group[p["source_ids"].split("; ")[0]] == g]
            t = tally(own)
            by_version.append(dict(record_type=LABEL, run_id=run, text_version=g, text_version_ids="; ".join(sorted({p["text_version_id"] for p in own})), source_ids="; ".join(s for s in group if group[s] == g), language=LANGUAGE[own[0]["language"]], unique_text_matches=t[1], all_textual_positions=t[0], contained_textual_positions=t[2], second_form_textual_positions=t[3], entry_level_matches_unique_text=t[4]))
            check(run, f"entry_level_matches_unique_text, {g}", t[4], sum(int(r["independent_matches"]) for r in freq if r["text_group"] == g), "sum of term_frequency_by_version.csv")
        for v in dict.fromkeys(p["text_version_id"] for p in pos):
            own = [p for p in pos if p["text_version_id"] == v]
            t = tally(own)
            by_id.append(dict(record_type=LABEL, run_id=run, text_version_id=v, source_ids="; ".join(sorted({s for p in own for s in p["source_ids"].split("; ")})), language=LANGUAGE[own[0]["language"]], unique_text_matches=t[1], all_textual_positions=t[0], contained_textual_positions=t[2], second_form_textual_positions=t[3]))
        for k, name in LANGUAGE.items():
            s = tally([r for r in rows if r["language"] == k])
            by_language.append(dict(record_type=LABEL, run_id=run, language=name, source_record_matches=s[1], unique_text_matches=lang[k][1], all_source_records=s[0], all_textual_positions=lang[k][0], entry_level_matches_source_records=s[4], entry_level_matches_unique_text=lang[k][4]))
        linkage += [dict(record_type=LABEL, run_id=run) | p for p in pos]
        # reconciliation
        text = (folder / "stage5D_run_report.md").read_text(encoding="utf-8")
        a1, a2, a3 = (int(x.replace(",", "")) for x in re.search(r"together have ([\d,]+) raw matches: ([\d,]+) independent and ([\d,]+) contained", text).groups())
        b1, b2 = (int(x.replace(",", "")) for x in re.search(r"Counted once, there are ([\d,]+) raw and ([\d,]+) independent", text).groups())
        for what, found, wanted in (("all_source_records", n, a1), ("source_record_matches", total, a2), ("contained_source_records + second_form_source_records", inside + second, a3), ("all_textual_positions", un, b1), ("unique_text_matches", unique, b2)):
            check(run, what, found, wanted, "stage5D_run_report.md")
        for what, found, wanted in zip(("source_record_matches", "unique_text_matches", "unique_text_matches_chinese", "unique_text_matches_english"), (total, unique, lang["zh"][1], lang["en"][1]), EXPECTED[run]):
            check(run, what, found, wanted, "figure expected by the author")
        # a second way to the same number, without the linkage: leave out JSJ-RTF
        check(run, "unique_text_matches, second method: leave out JSJ-RTF", unique, sum(r["counting_status"] == "counted" for r in rows if r["source_id"] != "JSJ-RTF"), "raw_matches.csv")
        check(run, "JSJ-PDF records in a pair", links["paired"], sum(r["source_id"] == "JSJ-PDF" for r in rows), "raw_matches.csv")
        check(run, "JSJ-RTF records in a pair", links["paired"], sum(r["source_id"] == "JSJ-RTF" for r in rows), "raw_matches.csv")
        check(run, "Unmatched positions", links["unmatched"], 0, "position linkage")
        check(run, "Ambiguous positions", links["ambiguous"], 0, "position linkage")
        check(run, "Every stored record stands in the linkage exactly once", "; ".join(sorted(i for p in pos for c in ("jsj_pdf_match_id", "jsj_rtf_match_id", "other_match_id") for i in p[c].split("; ") if i != "none")) == "; ".join(sorted(m["match_id"] for m in stored)), True, "raw_matches.csv")
        moved = [r["match_id"] for r in rows if known.setdefault(r["match_id"], r["text_position_id"]) != r["text_position_id"]]
        check(run, "Match IDs that point to another position than in an earlier run", len(moved), 0, "RUN-C006 to this run")
    check("all", "Run folders unchanged by this calculation", {r: fingerprints(outputs / r) for r in RUNS} == before, True, "SHA-256 before and after")
    check("RUN-C008", "Dictionary V1.2 is the version that was used", sha(o.project / "config" / "dictionary_v1_2.json"), json.loads((outputs / "RUN-C008" / "run_metadata.json").read_text(encoding="utf-8"))["dictionary"]["sha256"], "run_metadata.json")
    out.mkdir(parents=True, exist_ok=True)
    tables = {"cross_run_summary": cross, "by_source_record": by_source, "by_unique_text_version": by_version, "by_registered_text_version_id": by_id, "by_language": by_language, "position_linkage": linkage, "validation_results": checks}
    for k, v in tables.items():
        write(out / f"{k}.csv", v)
    used = [outputs / "RUN-C001" / "duplicate_text_report.csv", o.project / "config" / "dictionary_v1_2.json"] + [outputs / r / f for r in RUNS for f in ("raw_matches.csv", "run_metadata.json", "source_processing_status.csv", "term_frequency_by_version.csv", "stage5D_run_report.md")]
    bad = [c for c in checks if c["result"] != "agrees"]
    (out / "provenance.json").write_text(json.dumps(dict(record_type=LABEL, statement="Calculated after the runs from stored files. These are no original search outputs.", search_was_run=False, runs=list(RUNS), script=dict(name=Path(__file__).name, sha256=sha(__file__)), python_version=platform.python_version(), packages="Python standard library only",
                                                         inputs={p.relative_to(o.project).as_posix(): sha(p) for p in used}, run_folders={r: dict(files=len(b), sha256_of_all=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest()) for r, b in before.items()}, run_folders_note="Includes the local full_text folders where present, so this value differs in the shareable package", results={f"{k}.csv": sha(out / f"{k}.csv") for k in tables}, checks=len(checks), checks_that_differ=len(bad)), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Checks: {len(checks)}. Differences: {len(bad)}")
    for c in bad:
        print(c["run_id"], c["check"], c["calculated"], c["compared_with"])
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
