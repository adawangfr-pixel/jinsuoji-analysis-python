"""Stage 5C. How often characters, words and the existing keywords occur in the complete texts.
Three units are kept apart: Chinese characters, segmented Chinese words, English words. Knows nothing about metaphor.
Raw counts come from the text as it stands. Normalised counts are a second result; every difference is listed place by place."""
import json
import re
from collections import Counter, defaultdict
from . import fullcorpus, frequency, language, report, schema, sources
from .segment import ORDER
from .tables import read, check_schema, write_report, NA

UNITS = {"characters": "Chinese characters", "words_zh": "segmented Chinese words", "words_en": "English words"}
WHOLE = "complete literary text"
WARNING = "A count is a lexical observation. It does not show metaphor, meaning, importance or a translation strategy."


class Text:
    """One source as sentences from the Stage 5B run, with raw and normalised tokens."""
    def __init__(self, source_id, rows, pipe, variants):
        self.id, self.rows, self.pipe = source_id, rows, pipe
        self.variants = [v for v in variants if source_id in v["sources"]]
        self.normal = [self._normalise(r["normalised_text"]) for r in rows]
        self.raw_tokens = [pipe.tokens(r["normalised_text"]) for r in rows]
        self.norm_tokens = [pipe.tokens(t) for t in self.normal]
        for v in self.variants:
            n = sum(r["normalised_text"].count(v["raw"]) for r in rows)
            if n != v["expected"]:
                raise ValueError(f"{v['variant_id']}: {n} places found in {source_id}, {v['expected']} approved")

    def _normalise(self, text):
        for v in self.variants:
            text = text.replace(v["raw"], v["normalised"])
        return text

    def place(self, r, i):
        """Position in the source text; chapter number first for the Word chapters."""
        n = int(r["start_offset"]) + i
        return f"{ORDER[r['chapter_reference']]}:{n}" if self.id == "YN-DOCX" else str(n)


def load(project, base_run):
    """Sentences of the Stage 5B run. Each text is checked against the fingerprint stored with its permanent ID."""
    folder = project.root / "outputs" / base_run
    path = folder / "full_text" / "passages.csv"
    if not path.exists():                      # after a new installation the texts are rebuilt in the local folder
        path = project.root / "local" / base_run / "passages.csv"
    if not path.exists():
        raise FileNotFoundError("The complete texts are not part of the package. Run `prepare-text` first")
    meta = json.loads((folder / "run_metadata.json").read_text(encoding="utf-8"))
    if sources.fingerprint(path) != meta["passages_sha256"]:
        raise ValueError(f"The passages of {base_run} were changed after the run")
    stored = {r["corpus_id"]: r["text_sha256"] for r in read(project.track_b / "corpus_ids.csv")}
    rows = [r for r in read(path) if r["level"] == "sentence"]
    bad = [r["passage_id"] for r in rows if stored.get(r["passage_id"]) != sources.text_fingerprint(r["normalised_text"])]
    if bad:
        raise ValueError(f"{len(bad)} passages do not match their permanent record, first {bad[0]}")
    pipes = language.pipelines(project)
    by = defaultdict(list)
    for r in rows:
        by[r["source_id"]].append(r)
    return {s: Text(s, rs, pipes["en" if s.startswith("GC") else "zh"], project.settings["search_variants"]) for s, rs in by.items()}, pipes, meta


def _table(t, raw, norm, places, unit, base, fold):
    """One row per written form. A form that is counted under another one has a normalised count of 0."""
    nr, nn = sum(raw.values()), sum(norm.values())
    rows = []
    for f in set(raw) | set(norm):
        under = fold.get(f, f)
        rows.append(dict(source_id=t.id, form=f, normalised_form=under, raw_count=raw[f], normalised_count=norm[f], unit=unit, raw_denominator=nr, raw_rate_per_10000=round(raw[f] * base / nr, 2), normalised_denominator=nn, normalised_rate_per_10000=round(norm[f] * base / nn, 2), occurrence_positions=" ".join(places[f])))
    return sorted(rows, key=lambda r: (-r["raw_count"], -r["normalised_count"], r["form"]))


def characters(t, base):
    raw, norm, places, fold = Counter(), Counter(), defaultdict(list), {}
    for r, text in zip(t.rows, t.normal):
        for m in language.HAN.finditer(r["normalised_text"]):
            raw[m.group()] += 1
            places[m.group()].append(t.place(r, m.start()))
            fold[m.group()] = t.pipe.fold(m.group())
        norm.update(t.pipe.fold(c) for c in language.HAN.findall(text))
    return _table(t, raw, norm, places, UNITS["characters"], base, fold)


def words(t, base):
    raw, norm, places, fold = Counter(), Counter(), defaultdict(list), {}
    for r, a, b in zip(t.rows, t.raw_tokens, t.norm_tokens):
        for k in a:
            if k.kind == "word":
                raw[k.text] += 1
                places[k.text].append(t.place(r, k.start))
                fold[k.text] = t.pipe.fold(k.text)
        norm.update(t.pipe.fold(k.text) for k in b if k.kind == "word")
    return _table(t, raw, norm, places, UNITS["words_zh"], base, fold)


def english(t, base):
    """One row per case-normalised word, with the surface forms and their own counts."""
    forms, places = defaultdict(Counter), defaultdict(list)
    for r, ks in zip(t.rows, t.raw_tokens):
        for k in ks:
            if k.kind == "word":
                forms[t.pipe.fold(k.text)][k.text] += 1
                places[t.pipe.fold(k.text)].append(t.place(r, k.start))
    n = sum(sum(c.values()) for c in forms.values())
    rows = [dict(source_id=t.id, normalised_form=w, surface_forms="; ".join(f"{f} ({k})" for f, k in sorted(c.items(), key=lambda i: (-i[1], i[0]))), count=sum(c.values()), unit=UNITS["words_en"], denominator=n, rate_per_10000=round(sum(c.values()) * base / n, 2), occurrence_positions=" ".join(places[w])) for w, c in forms.items()]
    return sorted(rows, key=lambda r: (-r["count"], r["normalised_form"]))


def not_counted(t):
    """What stands in the text besides the counted unit."""
    c, sample = Counter(), defaultdict(Counter)
    for r, ks in zip(t.rows, t.raw_tokens):
        left = [r["normalised_text"][k.start:k.end] for k in ks if k.kind != "word"] if t.id.startswith("GC") else [x for x in r["normalised_text"] if not language.HAN.match(x)]
        for x in "".join(left) if t.id.startswith("GC") else left:
            kind = "digit" if x.isdigit() else "Latin letter" if re.match(r"[A-Za-zＡ-Ｚａ-ｚ]", x) else "blank" if x.isspace() else "punctuation" if x in "，。！？、；：“”‘’（）《》…—·,.!?;:\"'()-`＂＇．－" else "other sign"
            c[kind] += 1
            sample[kind][x if x.isprintable() else f"U+{ord(x):04X}"] += 1
    return [dict(source_id=t.id, kind=k, occurrences=n, most_frequent="  ".join(f"{x} ({m})" for x, m in sample[k].most_common(10)), treatment="not in the denominator; kept in the text") for k, n in c.most_common()]


def keywords(texts, lexicon, base, run_id):
    """The existing dictionary only. Matched in the text as in Stage 4: longest form first, English as whole words."""
    active = [l for l in lexicon if l["active"] == "yes"]
    table, places = [], []
    size = {}
    for s, t in texts.items():
        lang = "en" if s.startswith("GC") else "zh"
        raw, norm, spot = Counter(), Counter(), defaultdict(list)
        for r, text in zip(t.rows, t.normal):
            line = r["normalised_text"]
            for a, b, m, l in frequency.match(line, lang, active, t.pipe):
                raw[l["lexicon_id"]] += 1
                spot[l["lexicon_id"]].append(t.place(r, a))
                places.append(dict(keyword_id=l["lexicon_id"], group=l["group"], source_id=s, passage_id=r["passage_id"], position=t.place(r, a), page_reference=r["page_reference"], chapter_reference=r["chapter_reference"], research_scene=r["research_scene"],
                                   left=line[max(0, a - (20 if lang == "zh" else 50)):a], match=m, right=line[b:b + (20 if lang == "zh" else 50)], run_id=run_id))
            for *_, l in frequency.match(text, lang, active, t.pipe):
                norm[l["lexicon_id"]] += 1
        units = [("words_en", t.raw_tokens, t.norm_tokens)] if lang == "en" else [("characters", None, None), ("words_zh", t.raw_tokens, t.norm_tokens)]
        for u, a, b in units:
            nr = sum(k.kind == "word" for ks in a for k in ks) if a else sum(len(language.HAN.findall(r["normalised_text"])) for r in t.rows)
            nn = sum(k.kind == "word" for ks in b for k in ks) if b else sum(len(language.HAN.findall(x)) for x in t.normal)
            size[(s, u)] = (nr, nn)
            for l in active:
                if l["language"] == lang:
                    i = l["lexicon_id"]
                    table.append(dict(unit_key=u, keyword_id=i, group=l["group"], source_id=s, source_version=t.rows[0]["text_version"] if s != "YN-DOCX" else "YN; 15 chapter files; edition: unknown", original_form=l["form"], normalised_form=t.pipe.fold(l["form"]), raw_count=raw[i], normalised_count=norm[i], unit=UNITS[u],
                                      raw_denominator=nr, raw_rate_per_10000=round(raw[i] * base / nr, 2), normalised_denominator=nn, normalised_rate_per_10000=round(norm[i] * base / nn, 2), denominator_type=WHOLE, occurrence_positions=" ".join(spot[i]) or "none", run_id=run_id))
    return table, places, size


def totals(texts, size, chosen):
    """Three views of the same sizes. Only the second may be added up, and then as witnesses, not as works."""
    group = {"JSJ-PDF": "JSJ text 1 (JSJ-PDF = JSJ-RTF)", "JSJ-RTF": "JSJ text 1 (JSJ-PDF = JSJ-RTF)"}
    edition = {r["source_id"]: r["text_version"].split("edition: ")[1] for t in texts.values() for r in t.rows[:1]}
    out = []
    for (s, u), (n, _) in size.items():
        out.append(dict(view="source", name=s, members=s, unit=UNITS[u], size=n, note="every source on its own"))
    for u in UNITS:
        mine = {s: n for (s, v), (n, _) in size.items() if v == u}
        for g in dict.fromkeys(group.get(s, s) for s in mine):
            m = [s for s in mine if group.get(s, s) == g]
            out.append(dict(view="unique text", name=g, members="; ".join(m), unit=UNITS[u], size=mine[m[0]], note="identical text, counted once" if len(m) > 1 else "text of its own"))
        once = [s for s in mine if s != "JSJ-RTF"]
        if len(once) > 1:
            out.append(dict(view="unique text", name="all unique Chinese texts", members="; ".join(once), unit=UNITS[u], size=sum(mine[s] for s in once), note="JSJ-RTF left out. Holds two versions of each work, so it is not the size of the two works"))
        for s in mine:
            if s != "JSJ-RTF":
                out.append(dict(view="edition", name={"JSJ": "《金锁记》", "GC-": "The Golden Cangue", "YN-": "《怨女》"}[s[:3] if s[:3] != "JSJ" else "JSJ"] + f", edition {edition[s]}", members="JSJ-PDF; JSJ-RTF" if s == "JSJ-PDF" else s, unit=UNITS[u], size=mine[s], note="editions are never added together"))
    return out


def variant_tables(project, texts, base):
    """Where raw and normalised counts differ, and why."""
    rules = [dict(rule_id=v["variant_id"], raw_form=v["raw"], normalised_form=v["normalised"], sources="; ".join(v["sources"]), kind=v["kind"], cause=v["cause"], approved=v["approved"], effect="search and second count only; the text is unchanged") for v in project.settings["search_variants"]]
    rules += [dict(rule_id="FOLD", raw_form=r["variant"], normalised_form=r["standard"], sources="all Chinese sources", kind="character variant from Stage 4", cause="traditional or variant character", approved="Stage 4 dictionary", effect="search and second count only; the text is unchanged") for r in read(project.config / "variants_zh.csv")]
    places, effect = [], []
    for s, t in texts.items():
        for r, text, a in zip(t.rows, t.normal, t.raw_tokens):
            line = r["normalised_text"]
            for v in t.variants:
                for n, m in enumerate(re.finditer(re.escape(v["raw"]), line)):
                    lo, hi = m.span()
                    near = [k.text for k in a if k.start < hi and k.end > lo]
                    at = len(t._normalise(line[:lo]))
                    after = [k.text for k in t.pipe.tokens(text) if k.start < at + len(v["normalised"]) and k.end > at]
                    places.append(dict(rule_id=v["variant_id"], source_id=s, passage_id=r["passage_id"], position=t.place(r, lo), page_reference=r["page_reference"], raw_form=v["raw"], normalised_form=v["normalised"], raw_words=" | ".join(near), normalised_words=" | ".join(after), context=line[max(0, lo - 10):hi + 10], cause=v["cause"]))
            for i, c in enumerate("" if s.startswith("GC") else line):
                if t.pipe.fold(c) != c:
                    places.append(dict(rule_id="FOLD", source_id=s, passage_id=r["passage_id"], position=t.place(r, i), page_reference=r["page_reference"], raw_form=c, normalised_form=t.pipe.fold(c), raw_words=" | ".join(k.text for k in a if k.start <= i < k.end), normalised_words=t.pipe.fold(" | ".join(k.text for k in a if k.start <= i < k.end)), context=line[max(0, i - 10):i + 11], cause="traditional or variant character"))
        if s.startswith("GC"):                # capital letters are no difference here; only the listed variants count
            raw, norm = (Counter(t.pipe.fold(k.text) for ks in tokens for k in ks if k.kind == "word") for tokens in (t.raw_tokens, t.norm_tokens))
            effect += [dict(source_id=s, unit=UNITS["words_en"], form=w, normalised_form=t.pipe.fold(t._normalise(next((v["raw"] for v in t.variants if t.pipe.fold(v["raw"]) == w), w))), raw_count=raw[w], normalised_count=norm[w], difference=norm[w] - raw[w], raw_denominator=sum(raw.values()), normalised_denominator=sum(norm.values())) for w in sorted(set(raw) | set(norm)) if raw[w] != norm[w]]
            continue
        for table, unit in ((characters(t, base), "characters"), (words(t, base), "words_zh")):
            effect += [dict(source_id=s, unit=UNITS[unit], form=r["form"], normalised_form=r["normalised_form"], raw_count=r["raw_count"], normalised_count=r["normalised_count"], difference=r["normalised_count"] - r["raw_count"], raw_denominator=r["raw_denominator"], normalised_denominator=r["normalised_denominator"]) for r in table if r["raw_count"] != r["normalised_count"]]
    return rules, places, effect


def inspection(texts):
    """Six sentences per source at fixed distances, cut into words, for checking by eye."""
    out = []
    for s, t in texts.items():
        fit = [i for i, r in enumerate(t.rows) if (12 <= len(r["normalised_text"]) <= 45 if not s.startswith("GC") else 40 <= len(r["normalised_text"]) <= 140)]
        for i in fit[len(fit) // 12::max(1, len(fit) // 6)][:6]:
            out.append(dict(source_id=s, passage_id=t.rows[i]["passage_id"], sentence=t.rows[i]["normalised_text"], words=" | ".join(k.text for k in t.raw_tokens[i]), your_check=""))
    return out


def _near_names(words):
    """Capitalised hyphenated forms that differ from a more frequent one by an apostrophe, one letter or added letters."""
    bare = lambda w: re.sub(r"['’-]", "", re.sub(r"['’]s$", "", w)).lower()
    c = Counter(w for _, w in words if "-" in w and w[0].isupper())
    def one_apart(a, b):
        return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1
    near = set()
    for w in c:
        if re.sub(r"['’]s$", "", w) != w and c[re.sub(r"['’]s$", "", w)]:
            continue                           # an ordinary possessive
        for f, n in c.items():
            if n > c[w] and n >= 5 and re.sub(r"['’]s$", "", w) != f and (bare(w) == bare(f) or one_apart(bare(w), bare(f)) or len(bare(w)) > len(bare(f)) and bare(w).startswith(bare(f))):
                near.add(w)
    return [(r, w) for r, w in words if w in near]


def english_notes(t):
    """Forms that need a rule, and damaged places that disturb the count."""
    out, line = [], [(r, r["normalised_text"]) for r in t.rows]
    def add(kind, found, treatment):
        c = Counter(x for _, x in found)
        out.append(dict(kind=kind, occurrences=sum(c.values()), different_forms=len(c), examples="; ".join(f"{x} ({n})" for x, n in c.most_common(20)), treatment=treatment))
    word = [(r, k.text) for r, ks in zip(t.rows, t.raw_tokens) for k in ks if k.kind == "word"]
    add("Words with a hyphen", [w for w in word if "-" in w[1]], "One word, for example Ch'i-ch'iao")
    add("Contractions and possessives", [w for w in word if re.search(r"['’](s|t|re|ve|ll|d|m)$", w[1])], "One word: don't and Chi-tse's are not split")
    add("Words with a capital letter", [w for w in word if w[1] != w[1].lower()], "Counted under the small-letter form; surface forms are listed")
    add("Letters mixed with digits, or a lone digit", [(r, m.group()) for r, x in line for m in re.finditer(r"\S*\d\S*", x)], "Looks like damage: 10 appears where to or ro is expected, 1 where I is expected. Left unchanged. The letters around the digit are counted as separate pieces")
    add("Names close to a more frequent form", _near_names(word), "Each form is counted on its own. Whether it is the same name is not decided")
    add("Word divided by a hyphen and a blank", [(r, m.group()) for r, x in line for m in re.finditer(r"\w+- \w+", x)], "Left unchanged; counted as two words")
    add("Full stop inside a sentence", [(r, f"{p[-12:]} | {x[:12]}") for (q, p), (r, x) in zip(line, line[1:]) if q["parent_passage_id"] == r["parent_passage_id"] and re.search(r"\w\.$", p) and x[0].islower()], "Left unchanged; the sentence is cut there")
    return out


def run(project, run_id, base_run="RUN-C002", date=None, record=True):
    folder, date, before = fullcorpus.start(project, run_id, "5C", date)
    texts, pipes, base_meta = load(project, base_run)
    base, lexicon = project.settings["frequency"]["rate_base"], project.table("lexicon")
    zh = [t for s, t in texts.items() if not s.startswith("GC")]
    gc = texts["GC-PDF"]
    chars, wzh, wen = {t.id: characters(t, base) for t in zh}, {t.id: words(t, base) for t in zh}, english(gc, base)
    kw, kw_places, size = keywords(texts, lexicon, base, run_id)
    total = totals(texts, size, project.table("corpus_sources"))
    rules, places, effect = variant_tables(project, texts, base)
    left, notes, look = [r for t in texts.values() for r in not_counted(t)], english_notes(gc), inspection(texts)
    approved = {v["raw"] for v in project.settings["search_variants"]}
    names = [n for n in read(project.root / "outputs" / base_run / "other_name_forms.csv") if n["form"] not in approved]
    split = lambda u: [{k: v for k, v in r.items() if k != "unit_key"} for r in kw if r["unit_key"] == u]

    problems = []
    for t in zh:
        whole = "".join(r["normalised_text"] for r in t.rows)
        if sum(r["raw_count"] for r in chars[t.id]) != len(language.HAN.findall(whole)):
            problems.append(f"{t.id}: characters do not add up")
        if sum(len(r["form"]) * r["raw_count"] for r in wzh[t.id]) < len(language.HAN.findall(whole)):
            problems.append(f"{t.id}: words do not cover all characters")
    for t in texts.values():
        for r, ks in zip(t.rows, t.raw_tokens):
            if any(r["normalised_text"][k.start:k.end] != k.text for k in ks) or (t in zh and "".join(k.text for k in ks) != r["normalised_text"]):
                problems.append(f"{r['passage_id']}: tokens do not give back the text")
    bare = lambda rows: [{k: v for k, v in r.items() if k != "occurrence_positions"} for r in rows]
    named = {"chinese_characters": bare([r for v in chars.values() for r in v]), "chinese_words": bare([r for v in wzh.values() for r in v]), "english_words": bare(wen), "keywords_zh_per_characters": split("characters"), "keywords_zh_per_words": split("words_zh"), "keywords_en_per_words": split("words_en"),
             "corpus_totals": total, "variant_rules": rules, "variant_places": places, "variant_effects": effect, "signs_not_counted": left, "english_forms_and_damage": notes}
    dictionary = project.table("schemas")
    for k, v in named.items():
        problems += check_schema(v, dictionary, f"outputs/{k}")

    folder.mkdir(parents=True)
    report.tables(folder, named)
    write_report(folder / "full_text" / "keyword_occurrences.csv", kw_places)
    d = pipes["zh"].describe()
    tok = {"zh": f"jieba {d['tokeniser_version']}, {d['mode']}, names from {d['dictionary']} [{d['dictionary_sha256'][:12]}]; the same as in Stage 4", "en": f"Regular expression {pipes['en'].token_pattern}; the same as in Stage 4", "both": ""}
    tok["both"] = f"Chinese: {tok['zh']}. English: {tok['en']}"
    norm = "Raw counts: none. Normalised counts: " + "; ".join(f"{v['variant_id']} {v['raw']} to {v['normalised']} ({', '.join(v['sources'])})" for v in project.settings["search_variants"]) + ". SV-02 is a possible form only, its cause is unresolved. Also the character variants of Stage 4"
    def about(unit, denominator, lang, rules=norm, limits=""):
        return [("Run", f"{run_id}, based on the passages of {base_run}"), ("Processing date", date), ("Source scope", WHOLE.capitalize() + " of each source; sources are not added together"), ("Source versions", fullcorpus.versions(project)), ("Source warnings", fullcorpus.source_warnings(project)), ("Denominator", denominator), ("Statistical unit", unit), ("Tokenisation", tok[lang]), ("Normalisation", rules),
                ("Exclusions", f"Everything outside the literary text: see source_exclusions.csv in {base_run}"), ("Known limitations", " ".join(filter(None, [limits, WARNING]))), ("Verification status", "Automatic counts, recalculated by a second method in the tests. Not checked by a person"),
                ("Positions", "Counted from 0 in the normalised text of the file. For YN-DOCX the chapter number comes first, for example 7:1520")]
    v2 = "JSJ-V2 has 138 unreadable signs that count as Chinese characters. YN-DOCX lacks phrases next to speech. YN-PDF has recognition errors."
    report.research_workbook(folder / "full_text" / "chinese_character_frequency.xlsx", "Chinese character frequency", about(UNITS["characters"], "All Chinese characters of the source. Punctuation, digits, Latin letters and signs are not counted", "zh", limits=v2), {**chars, "totals": [t for t in total if t["unit"] == UNITS["characters"]], "not counted": [r for r in left if r["source_id"] != "GC-PDF"]})
    report.research_workbook(folder / "full_text" / "chinese_word_frequency.xlsx", "Chinese word frequency", about(UNITS["words_zh"], "All segmented words that contain a Chinese character", "zh", limits=v2 + " Segmentation is automatic and can divide words wrongly, above all in damaged text."), {**wzh, "totals": [t for t in total if t["unit"] == UNITS["words_zh"]], "sentences to check": [r for r in look if r["source_id"] != "GC-PDF"]})
    report.research_workbook(folder / "full_text" / "english_word_frequency.xlsx", "English word frequency", about(UNITS["words_en"], "All words of GC-PDF as cut by the rule", "en", "Capital letters are counted under the small-letter form. No other change", "The file has reading errors, such as witb, tbe and Ch'i-chlao beside Ch'i-ch'iao. They are left as they are and counted on their own; words such as f10m are counted in pieces."), {"GC-PDF": wen, "forms and damage": notes, "not counted": [r for r in left if r["source_id"] == "GC-PDF"], "sentences to check": [r for r in look if r["source_id"] == "GC-PDF"]})
    side = []
    for l in lexicon:
        if l["language"] == "zh" and l["active"] == "yes":
            g = {r["source_id"]: r for r in kw if r["keyword_id"] == l["lexicon_id"] and r["unit_key"] == "characters"}
            side.append(dict(keyword_id=l["lexicon_id"], group=l["group"], form=l["form"], **{f"{s} raw count": r["raw_count"] for s, r in g.items()}, **{f"{s} per 10,000 characters": r["raw_rate_per_10000"] for s, r in g.items()}))
    report.research_workbook(folder / "full_text" / "keyword_frequency_comparison.xlsx", "Existing keywords in the complete texts", about("Given in each sheet: characters, segmented words or English words", "Given in each row", "both", limits="Chinese and English rates have different units and must not be compared. The dictionary is the one of Stage 4; it has no entry for forms such as windows or glass. 懒怠 and languid are not in it. A short form such as 街 is also found inside longer words."),
                             {"zh per characters": split("characters"), "zh per words": split("words_zh"), "en per words": split("words_en"), "zh sources side by side": side, "occurrences": kw_places, "totals": total})
    report.research_workbook(folder / "normalisation_variants_report.xlsx", "Raw and normalised forms", about("Characters and segmented words, in separate rows", "Given in each row, before and after", "zh"), {"rules": rules, "places": places, "effect on counts": effect, "name forms not normalised": names})
    (folder / "full_corpus_frequency_methodology.md").write_text(methodology(about, total, notes, left, effect, names, run_id), encoding="utf-8")
    if record:
        fullcorpus.log(project, run_id, "stage5c_frequency", date, pipes)
    problems += schema.check(project)
    fullcorpus.finish(project, folder, before, fullcorpus.metadata(project, run_id, "5C", date, problems, based_on=dict(run_id=base_run, passages_sha256=base_meta["passages_sha256"]), tokenisers=[p.describe() for p in pipes.values()]))
    lines = [f"# Run report: {run_id} (Stage 5C)", "", WARNING, "", f"- Date: {date}", f"- Based on: {base_run}", f"- Problems found: {len(problems)}", *[f"  - {p}" for p in problems], "", "## Sizes", "", "| View | Name | Unit | Size | Note |", "| --- | --- | --- | --- | --- |", *[f"| {t['view']} | {t['name']} | {t['unit']} | {t['size']:,} | {t['note']} |" for t in total], "", "## Tables", "", "| Table | Rows |", "| --- | --- |", *[f"| {k} | {len(v)} |" for k, v in named.items()], ""]
    (folder / "run_report.md").write_text("\n".join(lines), encoding="utf-8")
    return folder, named, problems


def methodology(about, total, notes, left, effect, names, run_id):
    head = [f"- **{k}:** {v}" for k, v in about("Chinese characters, segmented Chinese words and English words, never mixed", "The complete literary text of one source, in the unit named", "both")]
    size = [f"| {t['name']} | {t['unit']} | {t['size']:,} |" for t in total if t["view"] == "source"]
    unique = [f"| {t['name']} | {t['unit']} | {t['size']:,} | {t['note']} |" for t in total if t["view"] == "unique text"]
    other = Counter()
    for r in left:
        other[(r["source_id"], r["kind"])] += r["occurrences"]
    ch = [f"| {r['source_id']} | {r['unit']} | {r['form']} | {r['raw_count']} | {r['normalised_count']} |" for r in effect if r["form"] in ("梯", "娣", "银梯", "银娣", "皮", "包", "陽", "阳")]
    return "\n".join([f"# Full-corpus frequency: method ({run_id})", "", *head, "", "## Three units", "",
        "1. **Chinese characters.** Every character of the Chinese blocks of Unicode counts, including unreadable ones in damaged places. Punctuation, blanks, digits, Latin letters and other signs do not.", "2. **Segmented Chinese words.** Every piece that the segmenter returns and that contains a Chinese character.", "3. **English words.** Letters, joined by hyphens or apostrophes inside a word.", "",
        "A rate is the number of occurrences per 10,000 units of the same source. Rates with different units are never compared or drawn on one axis.", "", "| Source | Unit | Size |", "| --- | --- | --- |", *size, "", "## Counting identical text once", "",
        "- **Source level:** each file or set of chapter files on its own. JSJ-PDF and JSJ-RTF both appear.", "- **Unique text level:** JSJ-PDF and JSJ-RTF hold one text, which counts once.", "- **Edition level:** each edition on its own. Two versions of one work are never added together as if they were one work.", "", "| Unique text | Unit | Size | Note |", "| --- | --- | --- | --- |", *unique, "",
        "## Raw and normalised counts", "", "The raw count describes the text as it stands. The normalised count is a second result. It never replaces the first, and every place where the two differ is listed.", "", "| Source | Unit | Form | Raw | Normalised |", "| --- | --- | --- | --- | --- |", *ch, "",
        "- **Name variants:** SV-01 and SV-03 to SV-07 search six misread forms in YN-PDF as 银娣. SV-08 and SV-09 search two misread forms in GC-PDF as Ch'i-ch'iao. The author approved them for search only.", "- **SV-02:** 包皮 at eight places in JSJ-PDF and JSJ-RTF has the possible normalised form 包. The cause is unresolved.", f"- **Name forms not normalised:** {len(names)}.", "- No other difference between the copies is normalised.", "",
        "## Chinese segmentation", "", "- Each sentence is cut on its own, with the Stage 4 settings. New-word guessing is off, so unknown words fall into single characters.", "- When a sentence can be cut in more than one way, the segmenter takes the most probable way by its dictionary. The text itself stays unchanged.", "- `chinese_word_frequency.xlsx` holds six sentences per source for checking by eye.", "", "## English words", "", "| Case | Places | Treatment |", "| --- | --- | --- |", *[f"| {n['kind']} | {n['occurrences']} | {n['treatment']} |" for n in notes], "",
        "## Signs that are not counted", "", "| Source | Kind | Places |", "| --- | --- | --- |", *[f"| {s} | {k} | {n} |" for (s, k), n in other.items()], "", "## Keywords", "", "- Only the 23 forms of the existing dictionary are counted. 懒怠 and languid are not among them.", "- The longest form wins, so 玻璃窗 does not also count as 玻璃.", "- Chinese forms are found in the running text, also inside longer words. English forms are whole words: window does not include windows.", "",
        "## What the figures do not show", "", WARNING, "", "Differences between sources can come from missing text, reading errors or the edition. No significance test was made.", ""])
