# Week 3 · Preparing research passages

## Decision and scope

Use Topic 3 Pathway A for two journal PDFs. Both include machine-readable text. The [registry](../data/sources.json) supplies bibliographic metadata and the expected SHA-256 fingerprints. The prepared statements come directly from PDF text. The separate ten reviewed notes remain available as a mathematical reference. Their JSON files do not supply passage text or select passage locations.

![Week 3 PDF workflow](week3_pipeline_diagram.png)

[Editable Draw.io diagram](week3_pipeline_diagram.drawio) · [Source inventory](week3_data_inventory.md) · [Week 2 architecture](week2_architecture_v1.png) · [Executed notebook](../notebooks/week3_pipeline.ipynb)

| Requirement | What preparation supplies | What remains untested |
|---|---|---|
| FR2, NFR1 | Passages from every page of GOV and ATS | Retrieval on independently labelled questions |
| FR3, RAI1 | Source, edition hash, DOI, page and exact prepared-text offsets | Whether a citation supports the answer |
| FR4, NFR2 | The text around GOV exposure and ATS sign calculations | Agreement with typeset formulas and independent test outputs |
| FR6 | Both ATS horizon descriptions remain available, including conflicting endpoints | Whether an assistant asks for clarification |

## Part A · Inspect the inputs

[Part A in the notebook](../notebooks/week3_pipeline.ipynb) checks the PDF bytes before parsing. All 32 pages yielded text. The extracted pages contain 122,422 characters after converting line endings to LF. The prepared pages contain 121,090 characters, counting the page strings separately. The inventory reports each source. PDFium reads text, so diagrams, complex tables, superscripts and fraction bars still require visual inspection.

Run a batch ETL job when an edition or configuration changes. Two fixed editions need no streaming service. We extract text, transform it in memory and load the resulting page records and passages into files. Keeping the inputs immutable makes the steps reversible by rebuilding from the registered edition. Only the page text after preparation is stored separately. To admit another paper, review its rights, register its edition, confirm its pagination and tune the layout rules before rebuilding.

## Part B · Compare two preparation methods

Both methods use the same page text, a maximum of 500 Unicode characters, no overlap and no cross-page chunks. The implementation normalizes line endings, omits recognized running headers and contact lines containing an email marker or telephone label, and marks remaining control characters with a replacement symbol. It omitted one contact line in GOV and two in ATS. Raw PDFs retain the original layout.

PDFium often returns a single break between lines even at paragraph boundaries. Before reflowing the lines, the pipeline looks for blank lines, section numbers, captions and a first-line indent. For a unique 24-character line prefix it checks whether the first glyph starts 184–193 PDF points from the left edge. That range fits the observed journal layout. Repeated prefixes and short lines cannot supply this indent signal. Inferred boundaries are stored as double newlines. This heuristic can misclassify headings, table rows and captions in other layouts.

- **Fixed** takes consecutive 500-character slices and a final remainder on each page.
- **Paragraph-aware** chooses the last complete paragraph boundary that fits. For a longer paragraph it prefers sentence punctuation followed by whitespace, then a whitespace boundary. A single overlong token may require a hard cut. Separating whitespace can be skipped. Each non-whitespace character must occur exactly once in its original order.

### Observed comparison in native WSL

| Paper | Split | Passages | Min / median / max characters | Cuts between letters | Under 100 characters |
|---|---|---:|---:|---:|---:|
| GOV | Fixed | 117 | 19 / 500 / 500 | 58 | 2 |
| GOV | Paragraph-aware | 147 | 34 / 399 / 500 | 0 | 4 |
| ATS | Fixed | 139 | 38 / 500 / 500 | 75 | 1 |
| ATS | Paragraph-aware | 177 | 10 / 399 / 499 | 0 | 4 |

A cut counts when the two adjacent characters on the original page are alphabetic. Short passages prompt inspection. Neither measurement is a retrieval score. See the [Part B manifest](../data/week3_manifest.json) for the figures and the notebook for both sides of actual boundaries.

**Select paragraph-aware splitting.** On GOV page 10 the first fixed cut splits “the” after its first letter. On ATS page 5 the first fixed cut splits “which” after its third letter. Both corresponding paragraph-aware passages end at sentence boundaries. Across both papers we observed 133 cuts between letters with fixed splitting and zero with paragraph-aware splitting. This comes at the cost of 68 extra records and eight short records compared with three.

Three examples show why this choice still requires review.

- GOV-p10-005 gives the time lag. The ratio occurs in the following passage. Keep the page and nearby context available.
- ATS-p05-002 contains a flattened equation with damaged glyphs and ends after “60-day”. ATS-p05-003 begins with “rolling window”. Compare against the typeset article before interpreting the expression. ATS-p05-007 contains the alternative narrative horizon.
- ATS-p15-001 is a ten-character appendix heading. It remains in the prepared data so the later reviewer can decide how to handle it.

## Storage and contracts

Part B source filenames resolve from `data/raw/`. Prepared paths and Part C mappings resolve from the repository root, as in the lab’s lineage check. The Part B aggregate export keys are filenames under `data/`. The [per-paper files](../data/processed/) contain prepared page text and selected passage JSONL. The combined [JSONL](../data/prepared_chunks.jsonl) adds a zero-based integer `chunk_id` in registry order. The [pickle](../data/chunks.pkl) is a compatibility copy using standard Python objects with `.page_content` and `.metadata`. Prefer JSONL for inspection. Only load a pickle generated in a trusted environment.

Each record includes text, ID, original filename, SHA-256, method, page and metadata. The ID encodes source, one-based page and passage ordinal. Offsets count Unicode characters from zero in that prepared page, excluding the end index. Printed and physical pages match for these editions. Record IDs may shift after a change to the edition or segmenter. Keep the manifest fingerprint with downstream references. The passages carry a change notice, attribution, pending status and `retrieval_eligible=false`.

| Stage | What a successful run establishes | Failure response |
|---|---|---|
| Ingest | Registered filenames, identifiers, licence field, DOI URL and byte hashes match | Stop. Inspect the approved edition and registry before accepting changes. |
| Inspect | Page count matches the edition and every page yields text | Stop. Inspect the affected page for scanning or extraction problems. |
| Transform | Ordered, nonempty, page-local spans cover all non-whitespace text without overlap | Stop and examine the page and split rules. |
| Store and validate | Read-back matches the expected JSONL and pickle bytes. IDs are unique. | Stop and inspect the file or serialization problem. |
| Record lineage | Source mappings, output bytes, hashes and counts agree on rerun | Withhold staged files and investigate the mismatch. |

## Part C · Repeatability and hand-off

The [runner](../src/week3_pipeline.py) stages Part B and independently reopens the registered PDFs twice for Part C. Both V1 runs use the same selected configuration. The comparison ignores only the UTC run timestamp. The latest [run manifest](../data/pipeline_v1/documents/pipeline_manifest.json) links each input to its range of records in the [combined V1 output](../data/pipeline_v1/documents/prepared_text.jsonl). That output matched Part B byte for byte across 324 records and 561,940 bytes. Its SHA-256 was `dbc47475e8140440ec853629c84b42b2324059651679db83311ba5bb9628127d`.

Run from the repository root in Python 3.12 with the [pinned reader](../requirements-data.txt).

```sh
python src/week3_pipeline.py
python src/week3_pipeline.py --verify
python -m unittest discover -s tests -v
```

The first command replaces Week 3 outputs after comparison. The second regenerates them in temporary storage and checks saved files. The [tests](../tests/test_week3_pipeline.py) include changed editions, missing page text, altered exports and compatibility checks. WSL execution is the recorded evidence. For Colab, supply the permitted project files including the registry, raw inputs and Python source, set the repository as the working directory and install the pinned reader before running all notebook cells. Colab execution has not been verified.

**Stop before Topic 4.** No new clean files, retrieval index or model inputs are approved. The existing [quality report](week4_data_quality_report.md) applies only to the separate ten-note collection. The original archive and the older review workflow remain outside this build.
