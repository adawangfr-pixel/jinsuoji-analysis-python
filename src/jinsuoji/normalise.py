"""Module 2b. Conservative normalisation with a position map back to the raw text.
Only whitespace and declared page furniture are left out; characters are never altered."""
import re
from dataclasses import dataclass, field


@dataclass
class NormalText:
    text: str
    positions: list                       # one (unit index, raw offset) per character of text
    excluded: list = field(default_factory=list)  # (unit index, raw start, raw end, kind, text)

    def raw_span(self, start, end):
        """First and last raw position of a normalised span."""
        return self.positions[start], self.positions[end - 1]

    def runs(self):
        """Compact map: (normalised start, unit, raw start, length) for each unbroken run."""
        out = []
        for i, (u, r) in enumerate(self.positions):
            if out and out[-1][1] == u and out[-1][2] + out[-1][3] == r:
                out[-1][3] += 1
            else:
                out.append([i, u, r, 1])
        return out


def _lines(raw):
    pos = 0
    for line in raw.split("\n"):
        yield pos, line
        pos += len(line) + 1


def normalise(units, language, drop_line_pattern=""):
    """units: raw text per page, paragraph or file. Chinese: whitespace removed. English: runs become one space."""
    drop = re.compile(drop_line_pattern) if drop_line_pattern else None
    chars, positions, excluded = [], [], []
    for u, raw in enumerate(units):
        kept = []
        for start, line in _lines(raw):
            found = drop.fullmatch(line) if drop and line.strip() else None
            if found:                     # a named group in the pattern says what kind of line it is
                excluded.append((u, start, start + len(line), found.lastgroup or "page_furniture", line.strip()))
                continue
            kept += [(start + i, c) for i, c in enumerate(line)] + [(start + len(line), "\n")]
        if kept:
            kept.pop()                    # no line break after the last line
        kept = [(i, c) for i, c in kept if c != "\ufeff"]
        if language == "zh":
            for i, c in kept:
                if not c.isspace():
                    chars.append(c)
                    positions.append((u, i))
        else:
            unit = []
            for i, c in kept:
                if c.isspace():
                    if unit and unit[-1][1] != " ":
                        unit.append((i, " "))
                else:
                    unit.append((i, c))
            if unit and unit[-1][1] != " ":
                unit.append((unit[-1][0], " "))   # pages are joined with one space
            for i, c in unit:
                chars.append(c)
                positions.append((u, i))
    return NormalText("".join(chars), positions, excluded)


def analytical(text, start="", end=""):
    """The literary text itself: from its first words to its last, without title or appended material."""
    a = text.find(start) if start else 0
    b = text.find(end, a) + len(end) if end and text.find(end, a) >= 0 else len(text)
    return (max(a, 0), b)


def comparable(text):
    """Form used only to decide whether two files hold the same text."""
    return re.sub(r"\s", "", text)
