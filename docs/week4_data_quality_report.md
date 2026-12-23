# QuantPaper AI · Topic 4 data quality, bias and responsible data

**GO for the next local engineering stage.** The reviewed dataset supports two teaching tasks, calculating a Government exposure weight with a supplied target (GOV) and finding the direction of one asset under Equation (1) (ATS). The [method evidence](../data/week4_method_evidence.json) brings each rule, its source pages and its limitations together. No individual passage authorises code generation.

The previous decision covered 157 passages. We recovered 36 and withdrew five after checking repetition and context. The result is **188 of 324 passages**, with a recorded decision for every input and no open quarantine cases.

The [executed notebook](../notebooks/week4_quality.ipynb) and [reviewer](../src/week4_quality.py) inspect the [324 Week 3 passages](../data/prepared_chunks.jsonl) and compatibility pickle. The [Week 3 manifest](../data/week3_manifest.json) and fresh temporary rebuild verify the original files. The [Week 4 manifest](../data/week4_manifest.json) pins the input, separate notes, reviewed outputs and logs. This review used native Ubuntu on WSL2.

## 1. Data quality scorecard

These are judgements for the two selected teaching tasks. A 1 means unusable, 3 means useful with significant controls and 5 means all checks for the stated dimension passed without known gaps. N.V. means evidence is insufficient.

| Dimension | Rating | Observed evidence | Remaining action |
|---|---|---|---|
| Completeness | 4/5 | 32 input pages, 26 retained. All ten notes and 12 required method checks have cited evidence. | Full ATS position sizing remains outside the two tasks. |
| Consistency | 4/5 | 324 input pairs and 188 output pairs agree on text and metadata. All 32 passages requiring companions have them. | Preserve the ATS discrepancy and ask for the convention when unspecified. |
| Accuracy | 3/5 | Printed equations checked on GOV pp. 8–10, 12 and ATS pp. 5, 7. Eight labelled paraphrases. Six second-reader mismatches excluded. | Transcription accuracy across all prose is N.V. Check additional formulas visually. |
| Timeliness | 4/5 | Both frozen editions match the dated [source checks](week4_publication_checks.json). Neither DOI had an indexed Crossref update or OpenAlex retraction flag. | Complete GOV revision history is N.V. Recheck before a new edition or release. |
| Uniqueness | 4/5 | No exact repeats or pairs above the review threshold remain in the final text. | Similar meanings can escape word matching. |

## 2. Validation and data-defect findings

[Profile](week4_profile.csv) · [Validation and review log](week4_validation_failures.csv) · [Repair decisions](week4_repair_review.md)

The input median was 399 characters, with a range of 10–500. The notebook includes ten reproducibly sampled records and targeted checks. Pandera enforces structural rules. Input mismatch, missing data, invalid IDs, broken locators and contact markers stop the run. Other flags trigger decisions before publication. A single passage may trigger several rules. The original rules produced **243 flags on 201 distinct passages**. The log now has **321 entries for 204 passages**, including 78 follow-up reviews. These extra entries record decisions on existing data. Each percentage below uses 324 as the denominator.

| Observable condition | Count | Example and response |
|---|---:|---|
| JSONL and pickle text or metadata disagree | 0 (0%) | Halt the hand-off if either fingerprint or record comparison fails. |
| Missing text or source | 0 each (0%) | Hard fail. Neither an empty passage nor an unidentified source can support a citation. |
| Duplicate or malformed record IDs, invalid index, page mismatch or length outside 1–500 | 0 each (0%) | Hard fail against the Week 3 contract and source metadata. |
| Email, labelled telephone or correspondence marker | 0 (0%) | Hard fail. Review the original and remove unnecessary contact information upstream. |
| Four consecutive spaces or newlines | 0 (0%) | Quarantine possible layout noise. Double newlines remain valid paragraph separators. |
| Replacement, private-use or control characters | 55 (16.98%) | ATS-p05-002 was repaired from verified notes. Overall, 33 repaired, 21 excluded and one deduplicated. |
| Shorter than 100 stripped characters | 8 (2.47%) | Under one fifth of the chunk budget signals possible fragmentation. Six excluded and two retained with required context. |
| Formula layout cue | 23 (7.10%) | Equals, summation, sigma, indexed beta or a fused GOV label trigger review. GOV-p10-006 lost a fraction bar. Six repaired and 17 excluded. |
| Section outside prose scope | 74 (22.84%) | Exclude registered front matter, back matter and table regions, including ATS-p15-001. |
| First-page DOI footer marker | 3 (0.93%) | Remove the two journal footers. Exclude the front-matter record. Retain DOI metadata. |
| Additional fragments confirmed by inspection | 13 (4.01%) | GOV-p12-010 ends mid-word. Ten excluded, two linked and one repaired. |
| Conflicting horizon or signal interpretation | 3 (0.93%) | ATS-p05-002, 006 and 007 require joint context. Preserve alternatives. |
| Exact normalized copy after first occurrence | 6 (1.85%) | Suppress the later ID. Assess each first occurrence independently. |
| Substantial word sequence overlap | 58 records (17.90%) | Review 32 candidate pairs. Overlap alone cannot establish duplication. |
| Former quarantine reviewed | 71 (21.91%) | Check page alignment, layout and scope. Recover 36 and exclude 35. |
| Additional context review | 7 (2.16%) | Withdraw five records. Repair the GOV window and footnote. |

**Publication status on 22 December 2026 UTC.** The [GOV article](https://www.mdpi.com/2227-9091/13/3/55) matches the 2025 edition. Its revision endpoint returned HTTP 403. The [ATS history](https://www.mdpi.com/2227-7099/9/2/86/notes) lists the 2021 PDF and a 2022 HTML update. The checks found no evidence invalidating either frozen PDF. This does not establish that all notices are indexed. The notebook reads the dated snapshot offline. A changed DOI, PDF fingerprint, recorded update or retraction flag blocks export.

## 3. Duplicate and anomaly findings

The [duplicate log](week4_duplicate_review.csv) preserves both IDs, filenames, pages, normalized hashes and decisions. Exact matching collapses whitespace and hashes the case-sensitive text with SHA-256. Suppressing six copies leaves 318 records before other decisions. The repeated GOV page 5 caption illustrates why keeping the first occurrence automatically would be unsafe. It also contains a damaged character.

For possible repeats, the reviewer compares sets of consecutive five-word sequences, ignoring case and punctuation. It flags pairs sharing at least 65% of the smaller set when each contains at least 12 sequences. This heuristic tolerates appended captions and reduces matches on short phrases. It is a review aid with no measured recall. The [repair record](week4_repair_review.md) explains the four pairs previously retained on both sides and a fifth pair exposed by correcting a broken word. The final comparison finds zero pairs above the threshold.

The [71-case review](week4_quarantine_review.csv) compares each disputed passage with the same page extracted by pypdf. After normalisation, 65 matched on letters and digits. All six mismatches and 29 matching but unsuitable cases were excluded. The remaining 34 repairs and two context links are documented individually. Text agreement cannot establish fraction order or restore missing symbols.

| Final action | Records | Meaning |
|---|---:|---|
| Retain | 139 | Screened text, with context links where needed |
| Repair | 45 | 34 quarantine repairs, eight labelled paraphrases, two footer removals and one footnote correction |
| Link | 4 | Unchanged fragments requiring a companion |
| Exclude | 130 | Outside scope, redundant or unreliable |
| Deduplicate | 6 | Later exact copies |

The first three rows total 188. All 136 withheld passages remain in Week 3. The [JSONL](../data/prepared_chunks_clean.jsonl) and [pickle](../data/chunks_clean.pkl) were reopened and compared. Each record retains its original ID, input index, text fingerprint and original page offsets. The offsets refer to Week 3 text, including when the new text is a paraphrase.

## 4. Representation, coverage and bias assessment

![Week 3 and Week 4 coverage by source](week4_coverage_by_source.png)

GOV retained 75/147 passages across 13 pages. ATS retained 113/177 across 13 pages. These are observed source counts. The following groups use the ten reviewed annotations as a domain-specific coverage check.

| Required area | Expected support | Observed support and limit |
|---|---|---|
| GOV exposure | Input timing, ratio, calibration, squared variant and limitation | GOV-01 through GOV-05 cover seven checks linked to eight passages on pages 8–10 and 12. Target must be supplied. |
| ATS direction | Inner signs, outer sign, competing bounds and volatility distinction | ATS-01 through ATS-05 cover five checks linked to four passages on pages 5 and 7. Direction is supported under an explicit convention. |
| Full portfolio calculation | Sizing, asset inputs, calibration and verified implementation | Insufficient. ATS sizing is the weakest area despite the larger passage count. Its full equations are withheld. |

| Risk and affected user | Origin → prepared data → retrieval opportunity → possible effect | Intervention and later Topic 8 test |
|---|---|---|
| Historical bias affecting students interpreting GOV | Full-sample uncertainty series → isolated lag statement → timing rule found without limitation → false impression of a prospective test | Link GOV-p12-007. Test that explanations disclose the limitation when queried only about the lag. |
| Measurement bias affecting ATS implementers | PDF layout loss → damaged nested signs and bounds → prose outranks equation → wrong vote count or sign | Use reviewed direction and paired horizon notes. Test explicit and ambiguous queries and missing evidence. |
| Representation risk affecting learners outside these markets | Two English-language settings and more surviving ATS passages → narrower evidence pool → unsupported markets matched to familiar examples → unwarranted generalisation | Limit answers to the two editions. Compare per-method recall and unsupported-question handling on held-out cases. |

These are plausible risks. No user-facing fairness, retrieval or model performance was measured.

## 5. Privacy, consent, rights/access and governance

The [inventory](week3_data_inventory.md) and [source registry](../data/sources.json) identify Thorsten Lehnert (2025) and Renata Guobužaitė and Deimantė Teresienė (2021), journal editions, DOIs, fingerprints and CC BY 4.0 notices. Keep attribution, licence URL and change descriptions with the passages. Separate tables, third-party assets and underlying datasets have no independent clearance here.

No participant data was collected for this exercise. Consent for new participant collection is therefore inapplicable. The publications contain public professional contact details. Week 3 omitted three contact lines. The Week 4 scan found no matching markers in prepared text. Bibliographic names remain necessary for attribution. This limited scan cannot establish absence of all personal information.

The student project owner controls local review. Keep the frozen inputs and decisions for reproducibility. Restrict superseded material to local storage. Before sharing, check the repository history, unrelated readings, identifiable information, publisher notices and permissions. On a correction, withdrawal or removal request, suspend affected records and derived copies, review retention obligations, update the registry and repeat both checks before reuse. External transfer remains unapproved.

## 6. Mitigation plan and residual risk

| Issue | Evidence | Action | Owner and timing | Remaining risk |
|---|---|---|---|---|
| Equation damage | GOV pp. 8–10 and ATS p. 5 | Use reviewed evidence groups. Block standalone code use. | Student at each rebuild | New mathematical claims need visual checks. |
| Split context | 32 dependent records | Verify all required IDs and include companions in the evidence groups. | Student at export and later integration | A future retriever could ignore links. |
| Extraction layout | 71 cases resolved | Withhold 35 and log the evidence for each recovery. | Student on source or parser change | A new edition can change reading order. |
| Currency and transfer | Dated checks, incomplete GOV history | Retain the local editions and recheck notices and permissions. | Student before a new release or external use | New notices may appear. |

## 7. Impact on Topic 2 requirements and evaluation

[Requirements](week2_requirements.md) and [evaluation criteria](week2_evaluation_criteria.md) set targets. Withheld or separated evidence threatens FR2/NFR1 recall at five (80%) and FR3/RAI1 citation match (95%). Wrong bounds or inverted ratios threaten FR4/NFR2 test correctness (80% overall, all critical checks required). FR6 requires correct handling of all predefined ambiguity cases. Verification here establishes neither those targets nor successful code execution. Keep pass/fail reporting and execution controls separate under FR5 and RAI2–4.

## 8. Quality gate decision

**GO** for the two local tasks in the opening decision. No further data repair is pending for these tasks. Each has a complete cited evidence group, all disputed records have decisions, and the reviewed exports agree. The student owns the decision for these input fingerprints. A failed check suspends the hand-off.

Interpret the ATS equation explicitly. The paper's narrative gives different bounds, so an unspecified request needs clarification. Require a supplied, finite positive GOV target. Preserve page links, change notices and the full-sample warning. These controls are recorded in the data. Their enforcement by a future assistant remains untested.

**HOLD** for withheld records, complete portfolio replication, automatic code generation, external transfer, public release and live trading. No retrieval or model evaluation ran in Topic 4.
