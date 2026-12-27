"""Install the packaged project in an empty folder and run all tests there, first without and then with the original files.
Usage: python tools/clean_install_report.py PROJECT.zip ORIGINALS.zip DISSERTATION.pdf REPORT.md"""
import datetime
import platform
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

archive, originals, dissertation, target = (Path(a).resolve() for a in sys.argv[1:5])
log, shown = [], []


def step(command, cwd, title):
    """Run one command and keep its complete output."""
    r = subprocess.run([str(c) for c in command], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    text = "\n".join(l for l in (r.stdout + r.stderr).splitlines() if not l.startswith("[workbook-note]"))
    text = text.replace(str(box), "TEST_FOLDER")
    log.append((title, r.returncode, text))
    print(f"{title}: exit code {r.returncode}", flush=True)
    return r.returncode, text


def counts(text):
    last = next((l for l in reversed(text.splitlines()) if re.search(r"\d+ (passed|failed|skipped|error)", l)), "")
    found = {k.rstrip("s") if k == "errors" else k: int(n) for n, k in re.findall(r"(\d+) (passed|skipped|failed|errors?|warnings?)", last)}
    return {k: found.get(k, 0) for k in ("passed", "skipped", "failed", "error")}


with tempfile.TemporaryDirectory() as t:
    box = Path(t).resolve()
    with zipfile.ZipFile(archive) as z:
        z.extractall(box)
    project = next(p.parent for p in box.rglob("pyproject.toml"))
    step([sys.executable, "-m", "venv", box / "venv"], box, "Create an empty Python environment")
    py = box / "venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    step([py, "-m", "pip", "install", "--no-cache-dir", "-r", "requirements.txt"], project, "Install the required packages")
    step([py, "-m", "pip", "install", "--no-cache-dir", "-e", "."], project, "Install the programme")
    freeze = step([py, "-m", "pip", "freeze", "--exclude-editable"], project, "List installed versions")[1]
    ran = step([py, "--version"], project, "Python version")[1]
    first = step([py, "-m", "pytest", "-v", "-rs", "-p", "no:cacheprovider"], project, "Tests without the original files")
    added = step([py, "run.py", "setup", originals, "--dissertation", dissertation], project, "Set up: add the original files and rebuild the texts")
    verify = step([py, "-m", "jinsuoji", "verify"], project, "Verify originals, Track A and history")
    second = step([py, "-m", "pytest", "-v", "-rs", "--no-skips", "-p", "no:cacheprovider"], project, "Tests with the original files; a skip counts as a failure")
    after = step([py, "-m", "jinsuoji", "verify"], project, "Verify again after the tests")
    schema = step([py, "-m", "jinsuoji", "check-schema"], project, "Check the new tables")
    work = step([py, "run.py", "all"], project, "Complete workflow: compare versions, report, validate")
    old, new = project / "outputs" / "RUN-V001", project / "outputs" / "RUN-V002"
    differ = [f.name for f in old.glob("*.csv") if f.read_bytes() != (new / f.name).read_bytes()] if new.exists() else ["no run"]
    state = step([py, "run.py", "status"], project, "Status")

a, b = counts(first[1]), counts(second[1])
reasons = sorted(set(re.findall(r"SKIPPED \[\d+\] \S+: (.+)", first[1])))
zh = [l for l in second[1].splitlines() if l.startswith("tests/test_04") and ("PASSED" in l or "FAILED" in l or "SKIPPED" in l)]
zh_first = [l for l in first[1].splitlines() if l.startswith("tests/test_04") and "SKIPPED" not in l and re.search(r"segment|names_stay|variant|counting|stored_passages", l)]
row = lambda name, c: f"| {name} | {c['passed']} | {c['skipped']} | {c['failed']} | {c['error']} |"
lines = ["# Clean-install test report", "", f"- Date: {datetime.date.today().isoformat()}", f"- Package tested: `{archive.name}`", f"- Python: {ran.strip().removeprefix('Python ')}", f"- System: {platform.system()} {platform.machine()}", "- The project was unpacked into an empty folder and installed in a new Python environment.",
         "- The programme's own author ran these tests. They show that the results can be repeated here. They are not an independent validation.", "", "## Result", "", "| Test run | Passed | Skipped | Failed | Errors |", "| --- | --- | --- | --- | --- |", row("Without the original files", a), row("With the original files", b), "",
         f"Reason for every skipped test: {'; '.join(reasons) or 'none'}", "", "In the second run a skipped test counts as a failure, so nothing can be left out silently.", "", "## Language tests", "",
         f"Chinese segmentation tests that run even without your files ({sum('PASSED' in l for l in zh_first)} passed):", "", *[f"- `{l.split('::')[1].split()[0]}`: {'passed' if 'PASSED' in l else 'NOT PASSED'}" for l in zh_first], "", f"All language and frequency tests with your files: {sum('PASSED' in l for l in zh)} passed of {len(zh)}.",
         "", "## Installed versions", "", "```", freeze.strip(), "```", "", "## Commands", "", "```", "python -m venv venv", "python -m pip install -r requirements.txt", "python -m pip install -e .", "python -m pytest -v -rs", 'python run.py setup "8. 金锁记文本.zip" --dissertation "03_03_Dissertation_details.pdf"',
         "python -m jinsuoji verify", "python -m pytest -v -rs --no-skips", "python -m jinsuoji check-schema", "python run.py all", "python run.py status", "```", "", "The package `setuptools` is installed because `jieba` needs it on recent Python versions.", "", "## Verification", "", "```", added[1].strip(), verify[1].strip(), "After the tests:", after[1].strip(), schema[1].strip(), "```", "", "## Complete workflow on the new installation", "", "```", work[1].strip(), "", state[1].strip(), "```", "", f"The comparison tables made here {'are identical to the delivered RUN-V001, byte for byte' if not differ else 'DIFFER from RUN-V001: ' + ', '.join(differ)}.", "", "## Complete output", ""]
for title, code, text in log:
    if title.startswith("Tests"):
        lines += [f"### {title} (exit code {code})", "", "```", text.strip(), "```", ""]
target.write_text("\n".join(lines), encoding="utf-8")
sys.exit(int(bool(b["failed"] or b["error"] or b["skipped"] or a["failed"] or a["error"] or work[0] or differ)))
