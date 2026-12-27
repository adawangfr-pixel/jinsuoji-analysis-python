"""Load settings and project paths. Holds no research content."""
from dataclasses import dataclass
from pathlib import Path
import tomllib
from .tables import read


class ScopeError(RuntimeError):
    """Raised when a run asks for more than the author has authorised."""


@dataclass(frozen=True)
class Project:
    root: Path
    settings: dict

    @classmethod
    def load(cls, root):
        root = Path(root).resolve()
        with open(root / "config" / "settings.toml", "rb") as f:
            return cls(root, tomllib.load(f))

    @property
    def config(self): return self.root / "config"
    @property
    def data(self): return self.root / "data"
    @property
    def originals(self): return self.data / "originals"
    @property
    def track_a(self): return self.data / "track_a"
    @property
    def track_b(self): return self.data / "track_b"
    @property
    def runs(self): return self.data / "runs"
    @property
    def integrity(self): return self.data / "integrity"

    def table(self, name):
        """Read a config table by name, for example table('lexicon')."""
        return read(self.config / f"{name}.csv")

    def require_sample_scope(self):
        scope = self.settings["project"]["scope"]
        if scope != "sample":
            raise ScopeError(f"Scope '{scope}' is not authorised. Full-corpus processing needs the author's separate approval.")
        return scope

    def require_stage(self, stage):
        """Approval gates. A stage runs only after the author has approved it and it is listed in settings.toml."""
        if stage not in self.settings["stages"]["approved"]:
            raise ScopeError(f"Stage {stage} is not approved yet. Approved: {', '.join(self.settings['stages']['approved'])}.")
