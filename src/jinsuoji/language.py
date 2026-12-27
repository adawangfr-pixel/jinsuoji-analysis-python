"""Module 5. Separate Chinese and English processing. Neither pipeline alters the stored text."""
import re
from dataclasses import dataclass
from importlib.metadata import version
from .sources import fingerprint
from .tables import read

HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")


@dataclass(frozen=True)
class Token:
    text: str
    start: int
    end: int
    kind: str            # word or punctuation


class Chinese:
    unit = "Chinese characters"

    def __init__(self, project):
        import jieba
        import logging
        jieba.setLogLevel(logging.ERROR)
        s = project.settings["chinese"]
        self.hmm, self.fold_on = s["hmm"], s["fold_variants"]
        self.dictionary = project.config / s["dictionary"]
        self._cut = jieba.Tokenizer()           # own instance: no settings leak between runs
        for w in self.dictionary.read_text(encoding="utf-8").split():
            self._cut.add_word(w)
        self.variants = {r["variant"]: r["standard"] for r in read(project.config / "variants_zh.csv")}

    def fold(self, text):
        """One-to-one form for matching (陽 to 阳). Same length, so positions stay valid."""
        return "".join(self.variants.get(c, c) for c in text) if self.fold_on else text

    def count(self, text):
        return len(HAN.findall(text))

    def tokens(self, text):
        return [Token(text[a:b], a, b, "word" if HAN.search(t) else "punctuation")
                for t, a, b in self._cut.tokenize(self.fold(text), HMM=self.hmm)]

    def pattern(self, form):
        return re.compile(re.escape(self.fold(form)))

    def describe(self):
        return dict(language="zh", tokeniser="jieba", tokeniser_version=version("jieba"), mode=f"precise; HMM {'on' if self.hmm else 'off'}",
                    dictionary=self.dictionary.name, dictionary_sha256=fingerprint(self.dictionary), variant_folding=self.fold_on, unit=self.unit)


class English:
    unit = "English words"

    def __init__(self, project):
        s = project.settings["english"]
        self.token_pattern, self.ignore_case = s["token_pattern"], s["ignore_case"]
        self._word = re.compile(s["token_pattern"])
        self._any = re.compile(f"{s['token_pattern']}|[^\\w\\s]")

    def fold(self, text):
        return text.lower() if self.ignore_case else text

    def count(self, text):
        return len(self._word.findall(text))

    def tokens(self, text):
        return [Token(m.group(), m.start(), m.end(), "word" if self._word.fullmatch(m.group()) else "punctuation") for m in self._any.finditer(text)]

    def pattern(self, form):
        return re.compile(rf"\b{re.escape(self.fold(form))}\b")

    def describe(self):
        return dict(language="en", tokeniser="regular expression", tokeniser_version="config/settings.toml", mode=self.token_pattern,
                    dictionary="none", dictionary_sha256="none", variant_folding=self.ignore_case, unit=self.unit)


def pipelines(project):
    return {"zh": Chinese(project), "en": English(project)}
