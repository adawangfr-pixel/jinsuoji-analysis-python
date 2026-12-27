"""Command line: the one entry point of the project. `python run.py` and `python -m jinsuoji` are the same."""
import argparse
import shutil
import sys
from pathlib import Path
from openpyxl import load_workbook
from .config import Project, ScopeError
from . import annotate, annotation_books, imp002, localtext, protection, research_report, review_imports, validate, versions
from . import candidates, corpus, counts, fullcorpus, gate4, pipeline, schema, sources, stage5g, workbooks


def main(argv=None):
    p = argparse.ArgumentParser(prog="jinsuoji", description="Jinsuo Ji research project. Usual order: setup, all, annotate-export, import, all")
    p.add_argument("--project", default=".", help="project folder")
    c = p.add_subparsers(dest="command", required=True)
    a = c.add_parser("setup", help="FIRST: add your original files and rebuild the texts on this computer")
    a.add_argument("archive")
    a.add_argument("--dissertation")
    c.add_parser("status", help="what is installed, reviewed and still open")
    c.add_parser("all", help="compare versions, write the research report, run all checks")
    c.add_parser("prepare-text", help="rebuild the complete texts in the local folder")
    a = c.add_parser("show", help="show a place: a passage ID (FC-...) or a position (AT-JSJ-1:7767-7769)")
    a.add_argument("place")
    a = c.add_parser("annotate-export", help="write an annotation workbook with places to review")
    a.add_argument("workbook", type=Path, help="new .xlsx file, for example local/workbooks/part1.xlsx")
    a.add_argument("--text", nargs="+", default=[], help="text versions or sources, for example AT-JSJ-1 GC-PDF")
    a.add_argument("--term", nargs="+", default=[], help="dictionary entries, for example ST-090")
    a.add_argument("--status", nargs="+", default=["not_reviewed"], choices=["not_reviewed", "unresolved", "provisional", "verified", "rejected_candidate", "all"])
    a.add_argument("--limit", type=int, default=200, help="number of places; 0 means all")
    a.add_argument("--contained", action="store_true", help="also places inside a longer form")
    a = c.add_parser("import", help="check and import a returned workbook of any kind (annotation, IMP-002, spans, alignments)")
    a.add_argument("workbook", type=Path)
    a.add_argument("--dry-run", action="store_true", help="check only; write nothing")
    a = c.add_parser("imp002-export", help="write a copy of the waiting IMP-002 workbook to fill in")
    a.add_argument("workbook", type=Path)
    a = c.add_parser("imp002-check", help="field mapping and conflict report for IMP-002; imports nothing")
    a.add_argument("workbook", type=Path, nargs="?")
    a = c.add_parser("compare-versions", help="compare the registered texts (RUN-V...)")
    a.add_argument("run_id", nargs="?")
    a = c.add_parser("report", help="statistics, open cases, source quality, provenance (RUN-R...)")
    a.add_argument("run_id", nargs="?")
    c.add_parser("validate", help="run all automatic checks")
    a = c.add_parser("add-originals", help="copy your files into data/originals and check their fingerprints")
    a.add_argument("archive")
    a.add_argument("--dissertation")
    c.add_parser("verify", help="check originals, Track A and the decision history")
    a = c.add_parser("run", help="process the validation sample")
    a.add_argument("run_id")
    a = c.add_parser("prepare-sources", help="Stage 5A: extract and compare the complete sources")
    a.add_argument("run_id")
    a = c.add_parser("segment", help="Stage 5B: passages of the complete texts")
    a.add_argument("run_id")
    a = c.add_parser("count", help="Stage 5C: frequencies in the complete texts")
    a.add_argument("run_id")
    a.add_argument("--based-on", default="RUN-C002", help="the Stage 5B run to count")
    a = c.add_parser("dissertation", help="Stage 5G: the 32 examples and the proposed search dictionary")
    a.add_argument("run_id")
    a = c.add_parser("gate4", help="after Gate 4: approved Track A import, register, dictionary workbook, name variants")
    a.add_argument("run_id")
    a = c.add_parser("dictionary", help="Stage 5D: check the author's decisions and write the dictionary file")
    a.add_argument("--version", choices=list(candidates.DICTIONARIES), default="1.0", dest="book")
    a = c.add_parser("candidates", help="Stage 5D: find the approved forms in the complete texts")
    a.add_argument("run_id")
    a.add_argument("--based-on", default="RUN-C002", help="the Stage 5B run to search")
    a.add_argument("--dictionary", choices=list(candidates.DICTIONARIES), default="1.0", dest="book")
    a.add_argument("--compare", help="an earlier Stage 5D run; keeps its match IDs and writes the difference report")
    c.add_parser("migrate", help="create the approved new tables that do not exist yet, empty")
    c.add_parser("check-schema", help="check keys, references and allowed values of the new tables")
    a = c.add_parser("import-workbook", help="import a completed review workbook")
    a.add_argument("workbook")
    a.add_argument("--dry-run", action="store_true")
    o = p.parse_args(argv)
    project = Project.load(o.project)
    try:
        done = workflow(project, o)
        if done is not None:
            return done
        if o.command == "add-originals":
            print(f"{len(sources.import_archive(project, o.archive, o.dissertation))} files added")
        elif o.command == "verify":
            bad = 0
            for name, rows in (("Original files", sources.verify_originals(project)), ("Track A", sources.verify_track_a(project)), ("Decision history", sources.verify_history(project))):
                good = sum("unchanged" in r["result"] for r in rows)
                bad += len(rows) - good
                print(f"{name}: {good} of {len(rows)} unchanged")
            return int(bad > 0)
        elif o.command == "migrate":
            print("Created: " + (", ".join(schema.apply(project)) or "nothing, all tables exist"))
        elif o.command == "dictionary":
            book, name = candidates.DICTIONARIES[o.book]
            d = book.build(project)
            bad = book.problems(project, d)
            print("\n".join(bad or [f"{a}: {n}" for a, n, _ in book.counts(d)]))
            if bad:
                return 1
            (project.config / name).write_text(book.dump(d), encoding="utf-8")
        elif o.command == "check-schema":
            bad = schema.check(project)
            print("\n".join(bad) or "No violations")
            return int(bool(bad))
        elif o.command in ("run", "prepare-sources", "segment", "count", "dissertation", "gate4", "candidates"):
            if o.command == "count":
                folder, named, problems = counts.run(project, o.run_id, o.based_on)
            elif o.command == "candidates":
                folder, named, problems = candidates.run(project, o.run_id, o.based_on, version=o.book, previous=o.compare)
            else:
                folder, named, problems = {"run": pipeline, "prepare-sources": corpus, "segment": fullcorpus, "dissertation": stage5g, "gate4": gate4}[o.command].run(project, o.run_id)
            print(f"Finished: {folder}\nTables: {len(named)}. Problems: {len(problems)}")
            print("\n".join(problems))
            return int(bool(problems))
        else:
            return import_any(project, Path(o.workbook), o.dry_run)
    except (ScopeError, candidates.SearchError, pipeline.IntegrityError, FileExistsError, FileNotFoundError, annotate.AnnotationError, localtext.LocalTextError, protection.ProtectionError, ValueError) as e:
        print(f"Stopped: {e}", file=sys.stderr)
        return 2
    return 0


def finished(result):
    folder, named, problems = result
    print(f"Finished: {folder}\nTables: {len(named)}. Problems: {len(problems)}", *problems, sep="\n")
    return int(bool(problems))


def checks(project):
    rows = validate.run(project)
    for r in rows:
        print(f"{r['result']:8} {r['area']}: {r['check']} ({r['cases']})" + ("" if r["detail"] == "none" else f"\n         {r['detail']}"))
    failed = sum(r["result"] == "FAILED" for r in rows)
    print(f"{len(rows)} checks, {failed} failed, {sum(r['result'] == 'not run' for r in rows)} not run")
    return int(bool(failed))


def import_any(project, path, dry_run):
    """Recognise the workbook by its sheets and send it to the right importer. An approved import keeps a copy of the file."""
    protection.stop_if_changed(project)
    book = load_workbook(path, read_only=False)
    if annotation_books.is_annotation(book):
        r = annotation_books.import_book(project, path, dry_run)
        new = {"decisions": len(r.changes), "new places": len(r.new_units), "unchanged": r.unchanged}
    elif review_imports.layout(book):
        r = review_imports.import_book(project, path, dry_run)
        new = {"decisions": len(r.changes)}
    elif imp002.is_revision(book):
        r = imp002.import_returned(project, path, dry_run)
        new = {k: len(v) for k, v in r.new.items()}
    elif "Metaphor Review" in book.sheetnames:
        r = workbooks.Import(project, path).run(dry_run)
        new = {k: len(v) for k, v in r.new.items()}
    else:
        print("Stopped: this workbook was not made by the programme", file=sys.stderr)
        return 2
    print(r.status)
    print(new)
    for q in r.problems:
        print(f"{q['sheet']}, row {q['row']}, {q['target_id']}: {q['problem']}")
    if r.status.startswith("imported as"):
        keep = localtext.folder(project) / "submissions" / f"{r.status.split()[-1]}_{path.name}"
        keep.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, keep)
        print(f"Copy kept: {keep}")
    return int(r.status.startswith("refused"))


def status(project):
    store = annotate.Store(project)
    have = localtext.passages_path(project)
    print(f"Originals:      {sum(r['result'] == 'unchanged' for r in sources.verify_originals(project))} of 23 installed and unchanged")
    print(f"Local texts:    {'ready' if have else 'missing; run setup'}")
    print(f"Protected data: {sum(r['result'] != 'unchanged' for r in protection.check(project))} changes")
    count = {}
    for u in store.units.values():
        if u["counting_status"] in ("counted", "added_by_hand"):
            count[store.status(u["unit_id"])] = count.get(store.status(u["unit_id"]), 0) + 1
    print("Places:         " + ", ".join(f"{k} {n}" for k, n in count.items()))
    done = {i["import_id"] for i in workbooks.read(project.runs / "imports.csv")}
    print(f"IMP-002:        {'imported' if 'IMP-002' in done else 'waiting for your answers'}")
    for letter, name in (("V", "Versions:"), ("R", "Report:")):
        f = research_report.latest_run(project, letter)
        print(f"{name:15} {f.name if f else 'no run yet'}")
    return 0


def workflow(project, o):
    """The commands of the research phase. Returns None for the older stage commands."""
    if o.command in ("setup", "prepare-text"):
        if o.command == "setup":
            print(f"{len(sources.import_archive(project, o.archive, o.dissertation))} files added")
        path, how = localtext.prepare(project)
        print(f"Texts: {how}\n{path}")
        return 0
    if o.command == "status":
        return status(project)
    if o.command == "show":
        print("\n".join(localtext.look_up(project, o.place)))
        return 0
    if o.command == "annotate-export":
        n, m = annotation_books.export(project, o.workbook, texts=o.text, terms=o.term, status=o.status, limit=o.limit, contained=o.contained)
        print(f"Written: {o.workbook}\n{n} places, {m} comparisons with other versions. Nothing was recorded")
        return 0
    if o.command == "import":
        return import_any(project, o.workbook, o.dry_run)
    if o.command == "imp002-export":
        print(f"Written: {imp002.export(project, o.workbook)}")
        return 0
    if o.command == "imp002-check":
        return finished(imp002.run(project, o.workbook))
    if o.command == "compare-versions":
        return finished(versions.run(project, o.run_id))
    if o.command == "report":
        return finished(research_report.run(project, o.run_id))
    if o.command == "validate":
        return checks(project)
    if o.command == "all":
        localtext.prepare(project)
        return finished(versions.run(project)) or finished(research_report.run(project)) or checks(project)
    return None


if __name__ == "__main__":
    sys.exit(main())
