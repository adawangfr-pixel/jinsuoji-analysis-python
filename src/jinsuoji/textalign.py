"""Two ways of putting texts side by side.

same_language(): places of one Chinese text in another copy or edition, from shared wording.
bilingual():     proposals for sentences that correspond in Chinese and English, from the order of the text, names and length.

Both return places and measurements. Neither says why two texts differ, and a proposal is never a decision."""
import math
import re
from bisect import bisect_right
from difflib import SequenceMatcher

HAN = re.compile(r"[\u3400-\u9fff]")
SEED = 12                 # a run of 12 characters that occurs once in each text fixes the order of the texts
SECURE = 8                # a shared run of at least 8 characters counts as securely aligned


def _increasing(pairs):
    """Longest chain of pairs that rises in both texts. Pairs are sorted by the first text."""
    tails, last, before = [], [], {}
    for i, (_, b) in enumerate(pairs):
        k = bisect_right(tails, b)
        before[i] = last[k - 1] if k else None
        if k == len(tails):
            tails.append(b)
            last.append(i)
        else:
            tails[k], last[k] = b, i
    out, i = [], last[-1] if last else None
    while i is not None:
        out.append(pairs[i])
        i = before[i]
    return out[::-1]


def same_language(a, b):
    """Shared blocks (start in a, start in b, length) of two character strings, in order and without overlap."""
    def once(t):
        seen = {}
        for i in range(len(t) - SEED + 1):
            k = t[i:i + SEED]
            seen[k] = -1 if k in seen else i
        return {k: i for k, i in seen.items() if i >= 0}
    ub = once(b)
    seeds = _increasing(sorted((i, ub[k]) for k, i in once(a).items() if k in ub))
    blocks, i, j = [], 0, 0

    def gap(i1, j1):
        if i1 > i and j1 > j:
            for x, y, n in SequenceMatcher(None, a[i:i1], b[j:j1], autojunk=False).get_matching_blocks():
                if n:
                    blocks.append((i + x, j + y, n))
    for x, y in seeds:
        if x < i or y < j:
            continue                       # already covered by the block before
        gap(x, y)
        n = 0
        while x + n < len(a) and y + n < len(b) and a[x + n] == b[y + n]:
            n += 1
        blocks.append((x, y, n))
        i, j = x + n, y + n
    gap(len(a), len(b))
    joined = []
    for x, y, n in blocks:
        if joined and joined[-1][0] + joined[-1][2] == x and joined[-1][1] + joined[-1][2] == y:
            joined[-1] = (joined[-1][0], joined[-1][1], joined[-1][2] + n)
        else:
            joined.append((x, y, n))
    return joined


def differences(a, b, blocks):
    """The stretches between shared blocks: (start in a, end in a, start in b, end in b)."""
    out, i, j = [], 0, 0
    for x, y, n in blocks + [(len(a), len(b), 0)]:
        if x > i or y > j:
            out.append((i, x, j, y))
        i, j = x + n, y + n
    return out


# --- Chinese and English --------------------------------------------------------------------------------
BEADS = {(1, 1): 0.0, (1, 2): 2.0, (2, 1): 2.0, (1, 3): 3.5, (3, 1): 3.5, (2, 2): 3.5, (1, 4): 4.5, (1, 0): 5.0, (0, 1): 5.0}      # cost of each kind of pairing
SPREAD = 9.0              # how far lengths may differ; larger means more tolerant
NAME_BOTH, NAME_ONE = -2.5, 1.2     # a shared name supports a pairing; a name on one side only speaks a little against it, since a pronoun may stand there


def bilingual(zh, en, names, band=170):
    """Pairings of sentences: a list of (zh indexes, en indexes, cost, shared names). zh, en: lists of texts."""
    lz, le = [len(HAN.findall(t)) + 0.0 for t in zh], [len(t) + 0.0 for t in en]
    ratio = sum(le) / sum(lz)
    has_z = [frozenset(n for n, (z, _) in enumerate(names) if z in t) for t in zh]
    has_e = [frozenset(n for n, (_, e) in enumerate(names) if e in t) for t in en]
    sum_z, sum_e = [0.0], [0.0]
    for v in lz:
        sum_z.append(sum_z[-1] + v)
    for v in le:
        sum_e.append(sum_e[-1] + v)

    def cost(i, m, j, n):
        base = BEADS[m, n]
        if not m or not n:
            return base + 0.02 * ((sum_z[i] - sum_z[i - m]) * ratio + sum_e[j] - sum_e[j - n])
        z, e = (sum_z[i] - sum_z[i - m]) * ratio, sum_e[j] - sum_e[j - n]
        d = (e - z) / math.sqrt(SPREAD * (z + e) / 2 + 40)
        a, b = frozenset().union(*has_z[i - m:i]), frozenset().union(*has_e[j - n:j])
        return base + 0.5 * d * d / (1 + abs(d) / 6) + NAME_BOTH * len(a & b) + NAME_ONE * len(a ^ b)
    best, came = {(0, 0): 0.0}, {}
    for i in range(len(zh) + 1):
        centre = round(sum_e and _place(sum_e, sum_z[i] * ratio))
        for j in range(max(0, centre - band), min(len(en), centre + band) + 1):
            if (i, j) == (0, 0):
                continue
            top = None
            for (m, n) in BEADS:
                v = best.get((i - m, j - n))
                if v is not None:
                    v += cost(i, m, j, n)
                    if top is None or v < top[0]:
                        top = (v, m, n)
            if top:
                best[i, j], came[i, j] = top[0], top[1:]
    i, j, out = len(zh), len(en), []
    if (i, j) not in best:
        raise ValueError("The two texts are too different in length to be aligned")
    while (i, j) != (0, 0):
        m, n = came[i, j]
        a, b = frozenset().union(*has_z[i - m:i]) if m else frozenset(), frozenset().union(*has_e[j - n:j]) if n else frozenset()
        out.append((list(range(i - m, i)), list(range(j - n, j)), best[i, j] - best[i - m, j - n], sorted(a & b), sorted(a ^ b)))
        i, j = i - m, j - n
    return out[::-1]


def _place(sums, value):
    return max(0, bisect_right(sums, value) - 1)
