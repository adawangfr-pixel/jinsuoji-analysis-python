"""Module 6. Keyword matches, word frequency and concordance. Knows nothing about metaphor.
Input: passage rows, lexicon, language pipelines. Output: descriptive tables with their denominators."""
from collections import Counter


def match(text, language, lexicon, pipe):
    """Longest form first, no overlaps. Returns (start, end, form in text, lexicon row)."""
    folded, taken, hits = pipe.fold(text), set(), []
    for l in sorted((l for l in lexicon if l["language"] == language and l["active"] == "yes"), key=lambda l: (-len(l["form"]), l["lexicon_id"])):
        for m in pipe.pattern(l["form"]).finditer(folded):
            if not taken.intersection(range(*m.span())):
                taken.update(range(*m.span()))
                hits.append((m.start(), m.end(), text[m.start():m.end()], l))
    return sorted(hits, key=lambda h: h[0])


def keyword_matches(passages, lexicon, pipes):
    return [dict(passage_id=p["passage_id"], source_id=p["source_id"], relative_path=p["relative_path"], scene=p["scene"], chapter=p["chapter"],
                 page=p["page_start"], paragraph_index=p["paragraph_index"], language=p["language"], lexicon_id=l["lexicon_id"], group=l["group"], form=l["form"], match=t,
                 start_in_passage=a, end_in_passage=b, char_start=p["char_start"] + a, char_end=p["char_start"] + b)
            for p in passages for a, b, t, l in match(p["normalised_text"], p["language"], lexicon, pipes[p["language"]])]


def denominators(passages, pipes, key):
    """Characters or words per group of passages. Overlapping passages would be counted twice, so they are refused."""
    seen, out = {}, {}
    for p in passages:
        for a, b in seen.get(p["relative_path"], []):
            if p["char_start"] < b and a < p["char_end"]:
                raise ValueError(f"Overlapping passages in {p['relative_path']}")
        seen.setdefault(p["relative_path"], []).append((p["char_start"], p["char_end"]))
        k = key(p)
        n, unit = out.get(k, (0, pipes[p["language"]].unit))
        out[k] = (n + pipes[p["language"]].count(p["normalised_text"]), unit)
    return out


SAMPLE = "validation sample"
SELECTED = "selected passages, not a complete text"


def rate_table(matches, passages, lexicon, pipes, key, names, base, language, by_form=False, scope=SAMPLE, denominator_type=SELECTED, rate="sample_passage_rate"):
    """Raw matches and rate for one language, zeros included. Every row names its own denominator.
    One language at a time: a rate per Chinese character and a rate per English word are different measures."""
    passages = [p for p in passages if p["language"] == language]
    size = denominators(passages, pipes, key)
    label = (lambda m: (m["group"], m["form"])) if by_form else (lambda m: (m["group"],))
    counts = Counter((key(m), label(m)) for m in matches if m["language"] == language)
    used = Counter(key(p) for p in passages)
    rows = []
    for k in sorted(size):
        for lab in sorted({(l["group"], l["form"]) if by_form else (l["group"],) for l in lexicon if l["language"] == language}):
            n, (d, unit) = counts[(k, lab)], size[k]
            rows.append(dict(scope=scope) | dict(zip(names, k)) | dict(zip(("group", "form"), lab))
                        | {"raw_matches": n, "denominator": d, "denominator_unit": unit, "denominator_type": denominator_type, "passages_counted": used[k],
                           rate: round(n * base / d, 1) if d else "", "rate_unit": f"matches per {base:,} {unit}"})
    return rows


def word_frequency(passages, pipes, language, scope=SAMPLE, denominator_type=SELECTED):
    counts, total = Counter(), Counter()
    unit = "Chinese words (segmented)" if language == "zh" else pipes[language].unit
    for p in passages:
        if p["language"] != language:
            continue
        for t in pipes[language].tokens(p["normalised_text"]):
            if t.kind == "word":
                counts[(p["source_id"], pipes[language].fold(t.text) if language == "en" else t.text)] += 1
                total[p["source_id"]] += 1
    return [dict(scope=scope, source_id=s, word=w, count=n, denominator=total[s], denominator_unit=unit, denominator_type=denominator_type)
            for (s, w), n in sorted(counts.items(), key=lambda i: (i[0][0], -i[1], i[0][1]))]


def concordance(matches, passages, settings):
    text = {p["passage_id"]: p["normalised_text"] for p in passages}
    rows = []
    for m in matches:
        w, t = settings[f"context_chars_{m['language']}"], text[m["passage_id"]]
        rows.append(dict(source_id=m["source_id"], relative_path=m["relative_path"], page=m["page"], paragraph_index=m["paragraph_index"], scene=m["scene"], passage_id=m["passage_id"],
                         group=m["group"], left=t[max(0, m["start_in_passage"] - w):m["start_in_passage"]], match=m["match"],
                         right=t[m["end_in_passage"]:m["end_in_passage"] + w], char_start=m["char_start"], char_end=m["char_end"]))
    return rows
