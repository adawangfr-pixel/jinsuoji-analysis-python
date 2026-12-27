"""Stage 5G. The dissertation as evidence: its 32 numbered examples and its own words about them.
Every wording is cut out of the PDF between two anchors, never typed or paraphrased. Line breaks are joined; nothing else changes."""
import bisect
import re
from .sources import path_of
from .tables import read

FIRST_PAGE = 13                       # PDF page of printed page 1
EDITIONS = {"2005a": ("《金锁记》", "zh", "Harbin: Harbin Publishing House, 2005", "unavailable: known only from this quotation"),
            "1997a": ("《怨女》", "zh", "Guangzhou: Huacheng, 1997", "available as YN-PDF"),
            "1971": ("The Golden Cangue", "en", "in Twentieth-Century Chinese Stories, ed. C. T. Hsia. New York: Columbia University Press, 1971", "edition itself not supplied; GC-PDF is of unknown edition")}
CJK = re.compile(r"[\u3000-\u303f\u3400-\u9fff\uff00-\uffef“”…—]")


class Dissertation:
    """Joined text of the body with the printed page of every character."""
    def __init__(self, project):
        import pymupdf
        s = next(s for s in project.table("sources") if s["source_id"] == "DISS")
        self.text, self.starts, self.pages = "", [], []
        with pymupdf.open(path_of(project, s)) as d:
            self.pdf_pages = len(d)
            for n in range(FIRST_PAGE, len(d) + 1):
                lines = [l.strip() for l in d[n - 1].get_text().split("\n")]
                if lines[0].startswith("Translation of Authority"):
                    lines = lines[2:]             # running title and page number
                self.starts.append(len(self.text))
                self.pages.append(n - FIRST_PAGE + 1)
                for l in lines:
                    if l:
                        self.text += self._gap(l) + l
        self.sections = [(m.start(), m.group(1)) for m in re.finditer(r"(?<!\d)([1-5]\.\d) (?=[A-Z])(?=(?:Studying|Deconstructing|Authority|Street|Glass|Moon|Morbid|Cruel|Title|Interlingual|Intralingual))", self.text)]

    def _gap(self, line):
        t = self.text
        if not t or t.endswith("-") and not t.endswith(" -"):
            return ""
        zh = lambda c: bool(CJK.match(c)) and c not in "—“”…"
        return "" if zh(t[-1]) and (zh(line[0]) or line[0] in "“”…—") or t[-1] in "“”…—" and zh(line[0]) and zh(t[-2]) else " "

    def page(self, i): return self.pages[bisect.bisect_right(self.starts, i) - 1]

    def section(self, i): return next((s for p, s in reversed(self.sections) if p <= i), "Introduction")

    def cut(self, start, end, page):
        """Wording from the first anchor to the end of the second. The first anchor must be on the stated page, once."""
        lo = self.starts[self.pages.index(page)]
        hi = self.starts[self.pages.index(page) + 1] if page != self.pages[-1] else len(self.text)
        n = self.text.count(start, lo, hi)
        if n != 1:
            raise ValueError(f"Printed page {page}: {n} places for the beginning {start!r}")
        a = self.text.index(start, lo)
        b = self.text.find(end, a)
        if b < 0 or b - a > 2500:
            raise ValueError(f"Printed page {page}: no end {end!r}")
        return a, b + len(end)

    def span(self, a, b):
        p, q = self.page(a), self.page(b - 1)
        return str(p) if p == q else f"{p}-{q}"

    def quotations(self):
        """All numbered examples with their parts, as printed."""
        heads = [(m.start(), m.end(), int(m.group(1))) for m in re.finditer(r"e\.g\. ?(\d+): ?", self.text)]
        out = []
        for (i, j, n), after in zip(heads, [h[0] for h in heads[1:]] + [len(self.text)]):
            at, want = j, "a"
            while True:
                m = re.compile(rf"\s*{want}\.\s+").match(self.text, at)
                if not m:
                    break
                none = re.compile(r"\(No Chinese version in Jinsuo Ji\)").match(self.text, m.end())
                c = None if none else re.compile(r"\(Eileen, ?(\d{4}[ab]?): ?([\d\-– ]+)\)").search(self.text, m.end(), after)
                if not none and not c:
                    raise ValueError(f"Example {n}{want}: no reference")
                a, b = m.end(), none.end() if none else c.start()
                while self.text[b - 1] == " ":
                    b -= 1
                work, lang, edition, state = EDITIONS[c.group(1)] if c else ("《金锁记》", "zh", "none cited", "the dissertation states that there is no Chinese version")
                out.append(dict(example_number=n, part=want, wording=self.text[a:b], pages=self.span(a, b), section=self.section(a), work=work, language=lang, cited_as=f"Eileen, {c.group(1)}: {c.group(2).strip()}" if c else "none", edition=edition, edition_status=state, start=a))
                at, want = (none or c).end(), chr(ord(want) + 1)
        return out


def evidence(project, diss):
    """Statements chosen in review/stage5G/evidence_selection.csv, with the exact wording cut from the PDF."""
    out = []
    for r in read(project.root / "review" / "stage5G" / "evidence_selection.csv"):
        a, b = diss.cut(r["begins"], r["ends"], int(r["page"]))
        out.append(r | dict(wording=diss.text[a:b], pages=diss.span(a, b), section=diss.section(a)))
    return out
