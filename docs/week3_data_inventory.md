# Week 3 · Source inventory

## Part A · Registered PDF inputs

Only the two editions in [sources.json](../data/sources.json) enter the PDF pathway. The working copies in `data/raw/` match the original replacement PDFs under `notebooks/week3_project/data/raw/` byte for byte. The three background readings at the top of `data/`, the archived papers and the hand-written notes are outside this input list.

| ID and purpose | Owner and edition | Access | Inspection evidence | Prepared output |
|---|---|---|---|---|
| GOV · FR2, FR3, FR4 · government uncertainty and exposure timing | Thorsten Lehnert, 18 March 2025, journal PDF | CC BY 4.0 | 16 readable pages, 55,802 extracted characters, 55,225 prepared. Page 10 discusses the lagged input and next month’s exposure. | [Pages](../data/processed/GOV_pages.jsonl) · [147 passages](../data/processed/GOV_prepared_text.jsonl) |
| ATS · FR2, FR3, FR6 · momentum direction and conflicting lookbacks | Renata Guobužaitė and Deimantė Teresienė, 2021, journal PDF | CC BY 4.0 | 16 readable pages, 66,620 extracted characters, 65,865 prepared. Page 5 contains Equation (1) and the conflicting narrative. | [Pages](../data/processed/ATS_pages.jsonl) · [177 passages](../data/processed/ATS_prepared_text.jsonl) |

The [executed notebook](../notebooks/week3_pipeline.ipynb) displays text samples. Counts use Unicode characters after line-ending normalization. Prepared pages omit matched headers and contact lines, reflow whitespace and mark damaged controls. The [manifest](../data/week3_manifest.json) records these changes and checksums. Text extraction does not capture all visual information. The new passages await quality review.

Both PDFs identify their authors and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) terms on page 1. Preserve the author, journal, DOI, licence and change notice on derivatives. Underlying datasets and separately credited material require their own review. Keep source PDFs intact. Do not forward contact information or unreviewed passages to a model.

## GOV · Risks 13(3), 55

Thorsten Lehnert (2025). [Political Uncertainty-Managed Portfolios](https://doi.org/10.3390/risks13030055). *Risks 13(3), 55*.

- [Local PDF](../data/raw/risks-13-00055.pdf) · 16 pages · [source](https://doi.org/10.3390/risks13030055)
- Original journal PDF with matching local and printed pagination.
- PDF SHA-256 `eeba15849738e4abd2c99ea007edb337012b61f371f2a78404a1101707c0cc5e`
- [Reviewed notes](../notebooks/week3_project/data/raw/GOV.json) · 5 records. Selected method summaries in our own words. Page numbers follow the printed journal article.
- © 2025 Thorsten Lehnert. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain attribution and note changes.

## ATS · Economies 9(2), 86

Renata Guobužaitė and Deimantė Teresienė (2021). [Can Economic Factors Improve Momentum Trading Strategies? The Case of Managed Futures during the COVID-19 Pandemic](https://doi.org/10.3390/economies9020086). *Economies 9(2), 86*.

- [Local PDF](../data/raw/economies-09-00086.pdf) · 16 pages · [source](https://doi.org/10.3390/economies9020086)
- Original journal PDF with matching local and printed pagination.
- PDF SHA-256 `2c5ee9b66febd7b4fb5e40da39234f45f4805caeb76a4b50ff4d47969676c394`
- [Reviewed notes](../notebooks/week3_project/data/raw/ATS.json) · 5 records. Selected method summaries in our own words. Page numbers follow the printed journal article.
- © 2021 Renata Guobužaitė and Deimantė Teresienė. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain attribution and note changes.

## Citation map for the separate ten reviewed summaries

These IDs identify paraphrases under `notebooks/week3_project/data/`. Automatic passages use IDs such as `GOV-p10-005`. The pipeline never reads the paraphrases to construct passages.

| Record | Local PDF | Journal | Evidence |
|---|---:|---:|---|
| GOV-01 | 8 | 8 | Section 3.2 |
| GOV-02 | 9 | 9 | Section 3.2, volatility comparison |
| GOV-03 | 10 | 10 | Section 3.2, policy weight |
| GOV-04 | 10 | 10 | Section 3.2, Figure 3 discussion |
| GOV-05 | 12 | 12 | Section 3.2, limitation |
| ATS-01 | 5 | 5 | Equation (1), inner signal |
| ATS-02 | 5 | 5 | Equation (1), direction |
| ATS-03 | 5 | 5 | Discussion following Equation (2) |
| ATS-04 | 5 | 5 | Equation (2) |
| ATS-05 | 7 | 7 | Lookback comparison |

Local and journal page numbers now match. Use the [typeset GOV article](https://doi.org/10.3390/risks13030055/pdf?version=1742290187) for displayed fractions. Original market data, third-party assets and other readings are outside the corpus.
