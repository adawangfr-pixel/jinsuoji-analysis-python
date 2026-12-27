"""All automatic checks of the project in one place. They show that records are consistent, not that a reading is right."""
import contextlib
import importlib.util
import io
import json
import tempfile
from collections import Counter
from pathlib import Path
from . import annotate, dictionary_v12, localtext, protection, schema, sources, versions
from .language import pipelines
from .tables import read

DERIVED = "derived/unique_text_statistics_C006-C008"


def _derived_again(project):
    """Calculate the accepted statistics once more in a temporary folder and compare the tables byte for byte."""
    folder = project.root / DERIVED
    spec = importlib.util.spec_from_file_location("derive", folder / "derive_unique_text_statistics.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory() as t, contextlib.redirect_stdout(io.StringIO()):
        module.main(["--project", str(project.root), "--out", t])
        return [f"{p.name} differs" for p in sorted(Path(t).glob("*.csv")) if p.read_bytes() != (folder / p.name).read_bytes()]


def run(project):
    """One row per check. `not run` means that the texts or originals are not on this computer."""
    out = []

    def add(area, what, cases, bad, ready=True, need=""):
        bad = list(bad)
        out.append(dict(area=area, check=what, cases=cases, problems=len(bad), result="not run" if not ready else "passed" if not bad else "FAILED", detail=need if not ready else "; ".join(map(str, bad[:3])) or "none"))
    originals = sources.verify_originals(project)
    there = [r for r in originals if r["result"] != "missing"]
    add("Source integrity", "Originals match their registered fingerprints", len(originals), [r["relative_path"] for r in originals if r["result"] != "unchanged"], len(there) == len(originals), "add your original files with `setup`")
    protected = protection.check(project)
    add("Source integrity", "Protected runs, dictionaries, reviews and derived tables are unchanged", len(protected), [f"{r['file']}: {r['result']}" for r in protected if r["result"] != "unchanged"])
    history = sources.verify_history(project)
    add("Source integrity", "Earlier decisions are unchanged", len(history), [r["file"] for r in history if r["result"] == "CHANGED"])
    try:
        corpus, texts = localtext.load(project), True
    except localtext.LocalTextError as e:
        corpus, texts, why = None, localtext.passages_path(project) is not None, str(e)
        if texts:
            add("Source integrity", "Local texts are the approved passages", 1, [why])
        texts = False
    need = "run `prepare-text` first"
    if texts:
        add("Source integrity", "Local texts are the approved passages", len(corpus.rows), [])
    store = annotate.Store(project)
    units, matches = read(store.folder / "units.csv"), read(project.root / "outputs" / versions.SOURCE_RUN / "raw_matches.csv")
    add("Stable IDs", "Units are the same when they are built again from RUN-C008", len(units), [u["unit_id"] for u, v in zip(units, annotate.build_units(project, corpus)) if u != v] if len(units) == len(versions.positions(project)) else ["number of units differs"])
    add("Stable IDs", "Passage IDs still name the same text", len(corpus.rows) if texts else 0, [r["passage_id"] for r in corpus.rows if ids.get(r["passage_id"]) != sources.text_fingerprint(r["normalised_text"])] if texts and (ids := {r["corpus_id"]: r["text_sha256"] for r in read(project.track_b / "corpus_ids.csv")}) else [], texts, need)
    linked = Counter(i for u in units for i in u["match_ids"].split("; "))
    add("Missing records", "Every match of RUN-C008 belongs to a unit", len(matches), [m["match_id"] for m in matches if m["match_id"] not in linked])
    add("Duplicate records", "No match belongs to two units", len(matches), [i for i, n in linked.items() if n > 1])
    add("Duplicate records", "Unit, passage, link and dictionary IDs occur once", 4, [n for n, xs in (("units", [u["unit_id"] for u in units + store.manual]), ("corpus_ids", [r["corpus_id"] for r in read(project.track_b / "corpus_ids.csv")]), ("corpus_links", [r["link_id"] for r in read(project.track_b / "corpus_links.csv")]),
                                                                                                   ("dictionary", [e["term_id"] for e in json.loads((project.config / "dictionary_v1_2.json").read_text(encoding="utf-8"))["entries"]])) if len(xs) != len(set(xs))])
    add("Duplicate records", "Only JSJ-PDF and JSJ-RTF hold the same text", 6, [g["source_ids"] for g in localtext.same_texts(project) if g["records"] > 1 and g["source_ids"] != "JSJ-PDF; JSJ-RTF"] if texts else [], texts, need)
    wrong = []
    if texts:
        fold = pipelines(project)["zh"].fold
        for u in store.units.values():
            p = corpus.by_id.get(u["sentence_id"])
            a = int(u["start_offset"]) - int(p["start_offset"]) if p else 0
            if not p or fold(p["normalised_text"][a:a + int(u["end_offset"]) - int(u["start_offset"])]) != fold(u["expression"]):
                wrong.append(u["unit_id"])
    add("Offsets", "The offsets of every unit lead to its words", len(store.units) if texts else 0, wrong, texts, need)
    d = dictionary_v12.build(project)
    used = json.loads((project.root / "outputs" / versions.SOURCE_RUN / "run_metadata.json").read_text(encoding="utf-8"))["dictionary"]["sha256"]
    add("Dictionary", "Dictionary V1.2 is valid and follows from the recorded decisions", len(d["entries"]), dictionary_v12.problems(project, d) + ([] if dictionary_v12.dump(d) == (project.config / "dictionary_v1_2.json").read_text(encoding="utf-8") else ["the stored file differs"]))
    add("Dictionary", "RUN-C008 used exactly this dictionary", 1, [] if used == sources.fingerprint(project.config / "dictionary_v1_2.json") else ["another file was used"])
    add("Annotation", "Decisions follow the rules, and the history is complete", len(store.events), store.audit())
    add("Annotation", "Keys, references and values of the project tables", len(schema.PLACE), schema.check(project))
    runs = sorted((project.root / "outputs").glob("RUN-V[0-9][0-9][0-9]"))
    if runs:
        f = runs[-1]
        known = {r["corpus_id"] for r in read(project.track_b / "corpus_ids.csv")}
        fate = read(f / "chinese_position_comparison.csv")
        there_ = {(r["text_position_id"], r["other_position_id"]) for r in fate if r["result"] == "same_form"}
        ids_ = [i for r in read(f / "english_sentence_proposals.csv") for i in [r["sentence_id"], *(x for x in r["english_sentence_ids"].split("; ") if x != "none")]]
        add("Cross-version links", f"{f.name}: every sentence ID is registered", len(ids_), {i for i in ids_ if i not in known})
        add("Cross-version links", f"{f.name}: a same form is found from both sides", len(there_), [a for a, b in there_ if (b, a) not in there_])
        meta = json.loads((f / "run_metadata.json").read_text(encoding="utf-8"))
        add("Cross-version links", f"{f.name}: result files are unchanged", len(meta["results_sha256"]), [n for n, h in meta["results_sha256"].items() if sources.fingerprint(f / n) != h])
    else:
        add("Cross-version links", "Links of the comparison run", 0, [], False, "run `compare-versions` first")
    add("Reproducible statistics", "The accepted derived tables come out the same again", 7, _derived_again(project))
    track_a = sources.verify_track_a(project)
    add("Track A and Track B", "Track A is unchanged", len(track_a), [r["file"] for r in track_a if r["result"] != "unchanged"])
    mixed = [f"{p.name}: {r['track']}" for p in sorted(project.track_a.glob("*.csv")) for r in read(p) if r.get("track", "A") != "A"] + [f"{p.name}: {r['track']}" for p in sorted(project.track_b.glob("*.csv")) for r in read(p) if r.get("track", "B") != "B"]
    add("Track A and Track B", "Every record stands in the folder of its track", len(list(project.track_a.glob("*.csv"))) + len(list(project.track_b.glob("*.csv"))), mixed)
    add("Track A and Track B", "No annotation refers to a Track A record", len(store.events), [e["event_id"] for e in store.events if not e["unit_id"].startswith("AU-AT-")])
    return out
