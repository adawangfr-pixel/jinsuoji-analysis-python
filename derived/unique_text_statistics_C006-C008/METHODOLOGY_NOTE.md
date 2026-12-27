# Source-record counts and unique-text counts: methodology note

**These tables were calculated after the runs. They are no original search outputs.** No search was run. RUN-C006, RUN-C007, RUN-C008, their reports and Dictionary V1.2 are unchanged.

## Results

| Run | `source_record_matches` | `unique_text_matches` | Chinese, unique text | English, unique text |
| --- | --- | --- | --- | --- |
| RUN-C006 | 1,560 | 1,288 | 1,028 | 260 |
| RUN-C007 | 1,531 | 1,264 | 1,005 | 259 |
| RUN-C008 | 1,543 | 1,272 | 1,013 | 259 |

From RUN-C007 to RUN-C008, source-record matches rise by 12 and unique-text matches by 8. All of this is 寂寂.

## What each metric counts

| Metric | Counts | Rule |
| --- | --- | --- |
| `source_record_matches` | Source records | Every match that counts, in each of the six source records |
| `unique_text_matches` | Unique textual positions | The same matches, but each position of a text version once |
| `entry_level_matches_...` | Entry-level matches | A match that belongs to two dictionary entries is counted under both |

A match counts if it is not inside a longer listed form or compound, and if it is not a second form of the same entry on the same words. `metric_definitions.csv` explains every metric. The run reports call the first metric "Independent matches". That name does not say what is counted, so it is not used here.

## Units

- **Source record:** one registered file record, for example JSJ-RTF. There are six.
- **Text version:** a text as registered. JSJ-PDF and JSJ-RTF share `AT-JSJ-1`. JSJ-V2 is `AT-JSJ-2`, GC-PDF is `AT-GC-1`, and YN-PDF is `AT-YN-PDF`.
- **YN-DOCX** has 15 registered text version IDs, one for each chapter file. `by_unique_text_version.csv` shows them as one text, as the run reports do. `by_registered_text_version_id.csv` shows each ID.
- **Textual position:** `text_position_id` joins the text version ID and the character offsets, for example `AT-JSJ-1:7767-7769`. The offsets are those of the prepared text of RUN-C002.

## How positions are linked

1. Two records can be linked only if they come from JSJ-PDF and JSJ-RTF. No other files are ever linked.
2. Text version, offsets, matched form, dictionary entry and overlap status must agree. The script also compares the listed form, shared entries, counting status and the position of the longer form.
3. If one record is missing, the position is `unmatched`. If a field differs, the pair is `ambiguous`, and both records stay apart. The differing fields are named.
4. Page and sentence numbers are not compared, because the RTF file has no pages and other line breaks.

| Run | Paired | Unmatched | Ambiguous |
| --- | --- | --- | --- |
| RUN-C006 | 295 | 0 | 0 |
| RUN-C007 | 292 | 0 | 0 |
| RUN-C008 | 296 | 0 | 0 |

Positions in the other texts are marked `single_record_version`: there is no second record of that text.

## Validation

All 108 checks agree; see `validation_results.csv`. They compare the results with the run reports, the status and frequency tables, the figures you expected and the original fingerprints. A second count that leaves out JSJ-RTF, without using the linkage, gives the same totals.

Claude wrote the script and the checks. They are not an independent validation.

## Limitations

- **The total of all texts is no result about one work.** It holds two versions of *Jinsuo ji*, two of *Yuannü* and one English text. The four 寂寂 places therefore count as eight: four in each version of *Jinsuo ji*.
- **Chinese and English** should be reported separately. The joint total only describes the size of the data.
- **Entry-level matches** must not be used as a total. In RUN-C008 they give 1,329 instead of 1,272 for unique texts.
- **`text_position_id`** is stable as long as the registered text version and its prepared text stay the same. A new preparation of the texts could move the offsets.
- **Differences between runs** come from changes in the dictionary. They say nothing about the texts.
- Every counted match is still a `raw_match`. Nothing here decides on meaning or metaphor.

## Repeat the calculation

From the project folder:

```
python derived/unique_text_statistics_C006-C008/derive_unique_text_statistics.py
```

The script needs only Python. It refuses to write into a run folder. `provenance.json` lists the fingerprints of the script, all input files and all results.
