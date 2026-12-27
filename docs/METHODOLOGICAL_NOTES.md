# Methodological notes

## Two tracks

Track A records what the 2022 dissertation says. Track B holds new computational work. A result in Track B never changes a record in Track A.

## Original markings

Three questions are answered separately and never combined into one figure.

| Question | Values | What it means |
| --- | --- | --- |
| `register_match` | yes, no | Page, type, colour, date, user and note are the same as in the register |
| `text_match` | exact_match, partial_match, no_comparable_text, mismatch | How far the marked text could be compared |
| `location_status` | unique_document_location, unique_page_location, ambiguous_on_page, unlocated | Whether the text has one known place |

- A **partial match** means that the start, end and length agree. The register does not hold the middle of longer markings.
- **No comparable text** covers lines, boxes and notes that mark no words.
- A text found **once on the marked page** but more often in the document is placed on that page.
- Nine short markings appear several times at the marked page. They stay unresolved.
- The register was itself extracted from the same files. Agreement shows that the result can be repeated, not that somebody checked it independently.

## Frequency

- A raw match is a dictionary hit. It is not a metaphor.
- `sample_passage_rate` is the number of matches per 10,000 units of the **selected passages**. The passages were chosen because they contain these words, so the rate says nothing about the complete text.
- A rate per Chinese character, per Chinese word and per English word are three different measures. They are kept in separate tables and are not compared.

## Figurative spans

- A word keeps its own status when it stands inside a figurative span. 下弦月, 月亮 and 满月 can name the real moon while the comparison around them is a simile.
- In the *Yuannü* passage the relation is face as moon. Glass and the glass window are not metaphors for that reason alone.
- The three spans from Example 3 are computational candidates. The dissertation quotes the sentence but does not analyse the image.
- All ten spans are undecided.

## Alignment

- The result (match, partial, none, undecided) and the condition of the source (normal, gap, garbling, other, unknown) are two answers.
- A proposal does not show an addition, an omission, a translation strategy or an intention.

## Sources (Stage 5A)

- Every file is a separate witness. None is treated as authoritative.
- `JSJ-PDF` and `JSJ-RTF` hold the same literary text. They stay two records, and the text counts once.
- `YN-DOCX` and `YN-PDF` are never merged. Phrases missing from the Word files are not filled in from the PDF.
- Unusual or misread characters are listed and left as they are.
- Everything outside the literary text is listed in `exclusions`. For each file, literary text and exclusions add up to the complete extraction.
- Copies are compared on Chinese characters without punctuation. The cause of a difference is not decided.

## Segmentation of the complete texts (Stage 5B)

- Five levels: source, chapter, research scene, paragraph, sentence. Only paragraphs and sentences are passages with IDs. In RUN-C002 there are 2,506 paragraphs and 12,075 sentences, together 14,581 records. Every sentence lies inside a paragraph, so the two levels overlap by design.
- An ID belongs to one place and one text in one file. A later run gives the same ID to the same passage and a new number to a new one.
- The six scenes follow the Word folders. A passage of `YN-PDF` gets the scene of the Word chapter with the same text, not of the PDF chapter with the same number.
- Links to the sample, to expressions, spans and markings rest on file and position, never on similar wording.

## Frequency in the complete texts (Stage 5C)

The method is described in `outputs/RUN-C003/full_corpus_frequency_methodology.md`. The rates of the complete texts replace nothing: `sample_passage_rate` in RUN-S006 describes only the sample.

## Dissertation examples and search dictionary (Stage 5G)

The method is described in `outputs/RUN-C004/stage5G_methodological_notes.md`. The wording of the dissertation is cut out of the PDF and never paraphrased. The author approved the 32 records on 2026-12-27, and they entered Track A as `TA-002`. The terms are not approved yet.

- **Status of an example.** `dissertation_explicit` means that the dissertation comments on the example as a whole. It does not mean that every word or image in it was analysed.
- **Single words and images** have their own evidence in `single_word_evidence`: the dissertation speaks about the expression itself, only about the passage or group, or not at all.
- **Example 3** shows the difference. The window and the translation "through" are discussed for this example. The interpretation of glass is said of Examples 3 to 6. The lithograph simile is only quoted.
- **Example 27** is unresolved. The comment, the quotation and the discrepancy are kept. No other passage is suggested.
- **2005 edition.** The Harbin edition is unavailable. Its quotations are known only from the dissertation.

### Four classes of evidence for a search term

| Class | Meaning | Entries |
| --- | --- | --- |
| `direct_lexical_evidence` | The term itself stands in a comment of the dissertation | 64 |
| `indirect_conceptual_evidence` | The comment names the idea in other words or in the other language | 30 |
| `quoted_not_analysed` | The term stands only in a quotation without comment on it | 58 |
| `new_computational_candidate` | Added for the computational work | 14 |

- Eight entries with direct evidence have a caution, because the comment only cites the word. Their class was not changed; the author decides.
- No class says that a term is a metaphor. No class made a term active; the author did that in Dictionary V1.

## Madness as a research theme

"Madness and the representation of female subjectivity" is a possible research theme with evidence on pages 31 and 36. It is not a thirteenth category, and no terms were derived from it. See `outputs/RUN-C005/madness_evidence_note.md`.

## Name variants

- The rules change how a name is searched and counted a second time. They never change a text. Original form and position stay in every table.
- `confirmed_search_variant`: the page image or the Word text shows 银娣 (YN-PDF). Eight of the 14 further places have no corresponding text in the Word files.
- `approved_search_variant`: the author approved the rule, but the file has no page image to check (GC-PDF).
- For SV-01, 76 of the 107 places have 娣 at the paired place in the Word text. The assistant read the page images of the other 31, and each shows 银娣.
- RUN-C003 was made before the new rules. Its normalised counts are kept, and `name_variant_effect` in RUN-C005 lists every count that would now differ.

## Lexical candidates (Stage 5D)

- A match is a listed form at a place in a text. Its only status is `raw_match`. It is no metaphor, no category decision and no translation strategy.
- **Independent and contained.** The longest listed form counts. A shorter one inside it is kept as `contained`. If two forms only share some characters, both count and are marked `partial_overlap`.
- **Categories** come from the dictionary entry. They are not a classification of the match.
- **Word segmentation** stands beside each Chinese match as information. It never decides whether something is a match.
- **Contradictions in the approved workbook.** Where a row contradicts a rule or case that is approved in the same workbook, the entry stays inactive until the author decides.
- **Identical text.** JSJ-PDF and JSJ-RTF are searched separately and count as one text in `term_frequency_by_version`.

## Dictionary V1.1

- **Two forms of one entry on the same words**, for example "first watch" and "watch of the night", are both kept and counted once.
- **Construction** of smiled and smiling is a formal fact: whether "said" stands in the same sentence. It is no interpretation.
- **Possible sense** of 规矩 is a proposal by Claude from reading the sentence. It excludes nothing.
- **恨** is not counted inside 恨不得. The author asked for a closed list; Claude applied it to this word.
- **寂寂** is pending in V1.1 and is not searched there.
- **Difference between two runs.** A changed number shows a changed dictionary. It is no finding about a text.

## Dictionary V1.2

- **寂寂** is searched again. Its category is `undecided`; the earlier possible category stays in the history only.
- **Evidence for 寂寂:** `source_verified_in_registered_PDFs` means that the word is readable on the pages of the two registered PDF files. It was not checked against a printed edition (`edition_independently_verified = false`).
- **恨 inside 恨不得** stays in the records as `contained`. The author approved this handling, which is described under V1.1.

## Research phase

- **Five separate steps.** A match, a valid occurrence, a figurative expression, a metaphor and an interpretation are different records. No step follows from another by itself.
- **Unit of annotation:** the textual position. JSJ-PDF and JSJ-RTF share their positions.
- **Statistics of decisions** count your recorded decisions only. Verified and provisional decisions stand in separate columns and are never added up.
- **Chinese texts** are compared by shared wording. A place is secure when at least 8 shared characters run through it, or stand on both sides of it.
- **Chinese and English** are aligned by the order of the text, names and sentence length, without a translation model. Each Chinese copy is aligned separately. The grade shows whether both lead to the same English sentences.
- **`missing`** describes two files. The cause can be a gap in a file, a different edition or a revision by the author. The programme does not decide this.

## What the tests show

The tests show that the programme does what it describes and that results can be repeated. They do not show that a linguistic reading is right. They were run by the programme's author and are not an independent validation.
