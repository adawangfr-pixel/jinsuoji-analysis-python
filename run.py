"""Start the project without installing it: python run.py --help
Needs the packages in requirements.txt. The same commands work as `python -m jinsuoji` after installation."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":       # Windows consoles cannot always print Chinese
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from jinsuoji.__main__ import main  # noqa: E402

if __name__ == "__main__":
    arguments = sys.argv[1:] or ["--help"]
    sys.exit(main(arguments if "--project" in arguments else ["--project", str(ROOT), *arguments]))
