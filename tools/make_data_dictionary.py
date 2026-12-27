"""Write docs/DATA_DICTIONARY.md from config/schemas_v1.csv and config/schemas.csv."""
import csv
from collections import defaultdict
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def read(name):
    with open(root / "config" / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


new, old = defaultdict(list), defaultdict(list)
for r in read("schemas_v1.csv"):
    new[r["table"]].append(r)
for r in read("schemas.csv"):
    old[r["table"]].append(r)
versions = ("version_", "chinese_", "english_", "expression_comparison", "alignment_references")
where = lambda t: t if "/" in t else "outputs/RUN-V…/" + t if t.startswith(versions) else "outputs/RUN-I…/" + t if t.startswith("imp002") else "outputs/RUN-R…/" + t
L = ["# Data dictionary", "", "Made by `python tools/make_data_dictionary.py`. All tables are CSV files in UTF-8.", "", "## Tables of the research phase", ""]
for t in sorted(new, key=lambda t: ("/" not in t, where(t))):
    L += [f"### `{where(t)}`", "", "| Column | Required | Allowed values | Meaning |", "| --- | --- | --- | --- |", *[f"| `{r['column']}` | {r['required']} | {r['allowed_values'] or 'free'} | {r['description']} |" for r in new[t]], ""]
L += ["## Earlier tables", "", "The columns of these tables are described in `config/schemas.csv`, which is unchanged.", "", "| Table | Columns |", "| --- | --- |", *[f"| `{t}` | {len(r)} |" for t, r in sorted(old.items())], ""]
(root / "docs" / "DATA_DICTIONARY.md").write_text("\n".join(L), encoding="utf-8")
print(f"{len(new)} new and {len(old)} earlier tables")
