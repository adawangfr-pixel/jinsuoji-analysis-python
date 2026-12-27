"""What may leave the researcher's computer."""
import csv
import importlib.util
import re
from conftest import ROOT, local_text, need_originals
from jinsuoji.tables import read

spec = importlib.util.spec_from_file_location("make_package", ROOT / "tools" / "make_package.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


def test_no_package_holds_originals_or_complete_texts():
    for public in (False, True):
        assert not any({"originals", "full_text", "local"} & set(r.parts) for r in M.files(public))
    assert not any(r.parts[0] in ("data", "outputs", "review") or r.suffix in (".xlsx", ".pdf", ".docx") for r in M.files(True))


def test_the_public_package_holds_no_passage_of_the_texts():
    """No run of 25 Chinese characters or 15 English words from the literary texts."""
    need_originals()
    csv.field_size_limit(10 ** 9)
    zh, en = set(), set()
    han, words = lambda t: re.sub("[^\u4e00-\u9fff]", "", t), lambda t: re.sub("[^a-z]+", " ", t.lower()).split()
    for r in read(local_text()):
        if r["level"] == "paragraph":
            a, w = han(r["normalised_text"]), words(r["normalised_text"])
            if r["source_id"] == "GC-PDF":
                en |= {" ".join(w[i:i + 15]) for i in range(len(w) - 14)}
            else:
                zh |= {a[i:i + 25] for i in range(len(a) - 24)}

    def holds(path):
        lines = [(han(t), words(t)) for t in path.read_text(encoding="utf-8-sig", errors="ignore").splitlines()]
        return any(any(a[i:i + 25] in zh for i in range(len(a) - 24)) or any(" ".join(w[i:i + 15]) in en for i in range(len(w) - 14)) for a, w in lines)
    assert holds(ROOT / "data" / "track_a" / "examples.csv")          # the test itself must be able to find a passage
    assert [str(r) for r in M.files(True) if holds(ROOT / r)] == []
