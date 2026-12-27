"""Pack the project.
python tools/make_package.py TARGET.zip            for your own computers: without originals, complete texts and `local/`
python tools/make_package.py --public TARGET.zip   for a public place: programme, documentation and number tables only"""
import sys
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
ALWAYS_OUT = {"originals", "full_text", "local", "__pycache__", ".pytest_cache", ".git", "build", "dist"}
PUBLIC = ("src", "tests", "docs", "tools", "config", "migrations", "derived")            # everything else can hold passages, short contexts or personal review data
PUBLIC_FILES = ("run.py", "README.md", "CHANGELOG.md", "requirements.txt", "pyproject.toml", ".gitignore")


def files(public=False):
    """Relative paths of the files that belong in the package."""
    out = []
    for p in sorted(root.rglob("*")):
        r = p.relative_to(root)
        if not p.is_file() or ALWAYS_OUT & set(r.parts) or ".egg-info" in str(r):
            continue
        if public and not (r.parts[0] in PUBLIC or str(r) in PUBLIC_FILES):
            continue
        out.append(r)
    return out


def main(arguments):
    public = "--public" in arguments
    target = Path(next(a for a in arguments if not a.startswith("--")))
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for r in files(public):
            z.write(root / r, Path(root.name) / r)
        z.writestr(f"{root.name}/data/originals/PUT_ORIGINALS_HERE.txt", "Your original files belong here. See README, Install.\n")
    print(f"{target}: {len(files(public))} files{' (public version)' if public else ''}")


if __name__ == "__main__":
    main(sys.argv[1:])
