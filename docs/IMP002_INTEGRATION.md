# IMP-002: mapping and import

**State: not imported.** The registered workbook is unchanged. It waits for your answers.

## What the workbook holds

Four sheets take answers. The full mapping of all 75 fields is in `config/imp002_field_map_v1.csv`, and `outputs/RUN-I001/imp002_report.md` shows it with the present answers.

| Sheet | Rows | Answers go to |
| --- | --- | --- |
| Flagged Metaphors | 18 | `metaphor_decisions`, `review_progress` |
| Other Metaphors | 17 | `metaphor_decisions` |
| Categories | 18 | `semantic_tags` |
| Reading Links | 12 | `interpretations` |

Nine changes were filled in earlier from your message of 26 December. They occupy 21 cells. Please check them.

## Steps

1. `python run.py imp002-export local/workbooks/imp002.xlsx` writes an exact copy.
2. Fill in the yellow cells, the date and `yes`.
3. `python run.py imp002-check local/workbooks/imp002.xlsx` reports the answers and any conflict.
4. `python run.py import local/workbooks/imp002.xlsx --dry-run` shows what would be added.
5. The same command without `--dry-run` imports it.

## Safeguards

- Nothing is imported without a name, a date and `yes`.
- Each answer becomes a new row. Earlier decisions stay.
- The import stops if a cell for reading was changed, or if rows, columns or sheets are missing or in another order.
- An unknown column or sheet is reported and kept in your file. It is not imported.
- If another reviewer decided in the meantime, the row is refused and reported.
- The number IMP-002 stays reserved. Other imports get IMP-003 and later numbers.
