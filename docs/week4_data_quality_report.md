# Data Quality, Bias, and Responsible Data Report — QuantPaper AI

## 1. Data Quality Scorecard

The review covers 426 chunks from *Volatility Managed Portfolios* and *Time Series Momentum*. It uses automated checks across the prepared data, a manual sample of 10 chunks, and targeted comparisons of important equations with the original PDFs. The ratings are project judgments. A rating of 3 means partial compliance with the checks listed. A rating of 5 means the stated check passed across the corpus.

| Dimension | Rating (1–5 / N.V.) | Evidence | Action / limitation |
|---|---|---|---|
| Completeness | **3/5** | All 426 chunks contain text and a source filename. All 426 lack a PDF page number. Some sampled chunks cut off words or sentences. | Preserve page references and keep method passages together when re-extracting. |
| Consistency | **3/5** | Source filenames match the two selected PDFs. The reviewed JSONL and PKL contain matching records. The inventory gives the journal publication year for the volatility working-paper file. | Reconcile the edition information in the inventory and manifest. |
| Accuracy | **N.V. — Not Verified** | Manual comparison confirmed damaged equations and time notation. The sample does not establish corpus-wide accuracy. | Verify the equations, settings, and definitions required for both supported methods. |
| Timeliness | **N.V. — Not Verified** | The PDF editions were identified. There is no documented process for checking whether a source has been superseded or remains suitable for the task. | Record the selected editions and define when to review them. |
| Uniqueness | **5/5 for exact matching** | Zero duplicates after standardizing whitespace and comparing exact text. | Near-duplicates and conflicting versions remain unverified. |

## 2. Validation and Data-Defect Findings

Pandera ran the following checks on all 426 chunks. The detailed output is saved in `week4_validation_failures.csv`.

| Rule | Quality concern and condition | Failures | Example or evidence | Decision |
|---|---|---:|---|---|
| Valid chunk ID | Traceability. ID must be an integer of at least zero. | 0 (0%) | Chunk `0` is a valid starting index. | **Hard fail** for an invalid ID. |
| Source present | Traceability. Filename must contain text after trimming whitespace. | 0 (0%) | Chunks identify one of the two selected PDFs. | **Hard fail** if the source is missing. |
| Text present | Completeness. Text must contain at least one character after trimming. | 0 (0%) | All 426 chunks contain text. | **Hard fail** for an empty chunk. |
| Minimum length | Context. Text must be at least 100 characters. In a pipeline targeting 500 characters, shorter fragments warrant inspection. | 0 (0%) | The shortest chunk was 124 characters. | **Warning** for short chunks. Review them in context. |
| Basic character check | Extraction quality. The chunk must have no flagged null or replacement characters. | 0 (0%) | Chunk `418` passed this check even though its fraction bar was missing. | **Manual review** of flagged text and critical formulas. |
| PDF page present | Traceability. The page field must be populated. | 426 (100%) | Chunks `418`, `153`, and `75` all show `Page: None`. | **Manual review** and repair of page references. |

The basic whitespace check flagged no chunks. Manual inspection found other extraction defects, including a missing fraction bar, a damaged negative sign, and words split at chunk boundaries. The volatility edition discrepancy is a documentation issue. Whether either selected edition has been superseded for the project’s intended use remains unverified.

## 3. Duplicate and Anomaly Findings

The exact-duplicate check standardized whitespace before hashing the text. It kept **426 of 426 chunks** and found **zero exact duplicates**. The duplicate-review CSV has headers and zero data rows. Both reviewed exports contain matching records and preserve the source metadata available in the input.

Three cases were reviewed against the PDFs. The actions below are pending in the current exports.

| Chunk | Verified finding | Planned action |
|---|---|---|
| `418` | The Table 9 formula on PDF page **55** of *Volatility Managed Portfolios* lost its fraction bar. The chunk also contains text from page 54. | Quarantine it from code generation until the formula and page references are verified. |
| `153` | PDF page **18** of *Time Series Momentum* says **−12 to 0 months**. The extract shows `/C012 to 0`. | Correct the value and record the PDF page. |
| `75` | The chunk ends at `12 mont`. PDF page **9** of *Time Series Momentum* shows the full condition, **12 months or less**. | Re-chunk the passage so the full condition stays together. |

## 4. Representation, Coverage, and Bias Assessment

The corpus contains **220 volatility chunks (51.64%)** and **206 momentum chunks (48.36%)**. The chart is saved as `week4_coverage_by_source.png`. Adequate coverage for this project requires the settings, equations, and source references needed for both supported strategies.

| Method | Expected evidence | Actual evidence and gap |
|---|---|---|
| Volatility-managed portfolios | The previous month’s realized variance and a faithful version of Equation (1). | The prose identifies the variance input. The extracted Equation (1) loses the fraction bar shown on PDF page **7**. |
| Time series momentum | The lookback and holding periods, the position signal, and a faithful version of Equation (5). | The extract preserves the **12-month lookback** and **1-month holding period**. The extracted Equation (5) loses its fraction bar and damages time notation visible on PDF page **9**. |

- **Historical risk.** The main momentum analysis uses January 1985 to December 2009 data → chunking can separate results from those dates → retrieval may surface the result alone → a user could read it as evidence of current performance. Keep the sample dates with performance claims and test that Topic 8 answers report this period.
- **Potential representation risk.** Selecting two papers limits the strategies in the corpus → a question about a third strategy may retrieve a loosely related passage → the assistant could give an unsupported answer. Check scope before generation and test that the system identifies unsupported requests.
- **Measurement risk.** Extraction loses a fraction bar while the basic character check passes → damaged math enters the prepared corpus → retrieval can surface it as evidence → generated code could perform the wrong operation. Verify the equations against the PDFs and test generated code against a verified reference calculation.

These are risks identified from the data and pipeline. System-level behavior remains to be evaluated in Topic 8.

## 5. Privacy, Consent, Rights/Access, and Data Governance

Both source PDFs match the SHA-256 fingerprints recorded in the Week 3 manifest. The volatility source is Moreira and Muir’s *Volatility Managed Portfolios*, NBER Working Paper 22208, revised in June 2016 and downloaded from NBER. The momentum source is the 2012 *Time Series Momentum* journal article, downloaded from Elsevier ScienceDirect. All 426 chunks lack saved PDF page numbers, so page-level traceability remains a gap. [NBER record](https://www.nber.org/papers/w22208) · [Journal article](https://doi.org/10.1016/j.jfineco.2011.11.003)

The NBER PDF carries a copyright notice. The momentum PDF is marked CC BY-NC-ND 3.0. The review found source PDFs and full-text exports on the public GitHub repository. Permission to publish the processed exports remains **To verify**. The project owner will check the terms for the intended use and review access to the copies already on GitHub. [NBER PDF](https://www.nber.org/system/files/working_papers/w22208/w22208.pdf#page=1) · [Creative Commons licence](https://creativecommons.org/licenses/by-nc-nd/3.0/)

The extracted text contains author emails and office addresses. The project owner will exclude these contact details from the searchable corpus and retain author names for citations. Participant consent is recorded as **N/A** because the corpus came from research papers and the project involved no participant recruitment or direct collection of user records.

The project owner is responsible for maintaining the source inventory. When a PDF is replaced, the owner will record the new edition and fingerprint, regenerate the affected chunks, and remove the superseded chunks from the searchable corpus. The procedure for archiving or deleting older files still needs to be documented.

## 6. Mitigation Plan and Residual Risk

| Issue | Evidence | Action | Owner / timing | Residual risk |
|---|---|---|---|---|
| Missing page references | 426 of 426 chunks affected | Extract by page, store the source and page with each chunk, and spot-check the location in the PDF. | Project owner, before indexing | A page can be recorded incorrectly even when the field is populated. |
| Damaged equations and split passages | PDF comparisons for both strategies and A5 cases | Verify critical equations and definitions against the rendered PDFs. Re-chunk around sentences and equations. Re-run validation and check both exports. | Project owner, before code generation | Other tables and equations may still contain extraction errors. |
| Edition and sharing terms | Inventory discrepancy and unverified permissions | Correct the inventory and manifest. Verify the terms for the intended use and hold public sharing of full-text files pending verification. | Project owner, before public release | Terms may differ by source, edition, or use. |
| Unnecessary author contact details | Emails and office addresses in extracted text | Exclude contact details from the searchable corpus and keep the information needed for citations. | Project owner, before indexing | Contact details in unusual formats may require manual review. |
| Limited method and historical coverage | Two papers and bounded study periods | Keep the supported scope and study dates with the evidence. Test supported and unsupported requests. | Project owner, Topic 8 | Retrieval may still select an incomplete passage. |

## 7. Impact on Topic 2 Requirements / Evaluation Criteria

| Requirement or criterion | Risk from the current data |
|---|---|
| **FR2 / NFR1 — Relevant retrieval, Recall@5 ≥80%** | Split passages may separate important context from the part retrieved for a question. |
| **FR3 / RAI1 — Source references, citation-source match ≥95%** | Missing page references make it harder to verify that a cited passage supports the answer. |
| **FR4 / NFR2 — Methodologically correct Python, test-case pass rate ≥80%** | Missing division signs and damaged time indices can change what the code calculates. |
| **FR6 — Indicate insufficient evidence** | When a verified formula or supported source is unavailable, the system needs to flag the gap before generating an answer or code. |

The percentages above are Topic 2 evaluation targets. This lab measured the prepared data and identified risks to those targets.

## 8. Topic 4 Quality Gate Decision

**HOLD the current corpus for downstream indexing, formula-based code generation, and public release.** The corpus has confirmed formula defects, missing page references across all records, and unresolved sharing permissions. The saved exports can serve as the baseline for local review under the applicable access terms.

Reassess the decision after the project owner verifies the intended use, records page references for the chunks proposed for release, checks both strategies’ equations and settings against the PDFs, and reruns validation on matching JSONL and PKL exports.