# Method verification · ccby-v4

## Policy exposure

Lehnert, [Section 3.2](https://doi.org/10.3390/risks13030055), journal pages 8–10 and 12. The local journal PDF preserves the displayed formulas. Check displayed expressions against the [typeset version](https://doi.org/10.3390/risks13030055/pdf?version=1742290187).

| Rule | Expression | Sanity check |
|---|---|---|
| Volatility comparison | target volatility / realized volatility at t | At a 10% target and 20% realization, exposure is 0.5 |
| Policy exposure | Government at t−1 / target Government | With 1.2 and 0.8, exposure at t+1 is 1.5 |
| Squared exposure | Square the ratio, then multiply by the return | A 2% factor return becomes 4.5% |

These inputs are synthetic. The example assumes the target is supplied. The original study calibrates targets using ex-post data. A lag alone cannot make this a prospective backtest.

## Adaptive momentum

Guobužaitė and Teresienė, [Equation (1)](https://doi.org/10.3390/economies9020086), journal page 5, PDF page 5. The equation has 260 − 10 + 1 = 251 votes. The prose would imply 251 − 10 + 1 = 242 if read as inclusive indices. Retain both statements. When Equation (1) is requested, average the individual signs and take the sign of that average. The exercise supplies horizon returns. It does not reconstruct the asset universe, EWMA position sizing or portfolio returns.

## Release check

The automated check verifies anchors and bytes. Reviewers must still compare any proposed new formula against the published layout. Do not turn absent symbols into guessed operators. The previous corpus and its earlier review are outside this build.

## Topic 4 · Decisions for the automatic corpus

The ten reviewed notes remain separate from the automatic corpus. The [review manifest](../data/week4_manifest.json) links every note to its evidence. Eight replacements below use the note text as a labelled paraphrase. Original IDs and offsets identify what changed. They do not turn a paraphrase into a verbatim quotation.

| Input and evidence | Classification | Decision and rationale |
|---|---|---|
| [GOV p. 8](../data/raw/risks-13-00055.pdf#page=8), GOV-p08-010 | Incomplete benchmark definition | Use GOV-01 for the preceding 21 days. Keep with GOV-p09-001. |
| GOV-p10-007 | Fused footnote | Separate superscript 3 from the factor name. It marks a note. |
| [GOV p. 9](../data/raw/risks-13-00055.pdf#page=9), GOV-p09-001 | Lost fraction bar between target and realised volatility | Replace with GOV-02. The target belongs above realised volatility. Link p. 8 for the 21-day observation window. |
| [GOV p. 10](../data/raw/risks-13-00055.pdf#page=10), GOV-p10-006 and 008 | Missing fraction and fused squared variant label | Use GOV-03 and GOV-04. Preserve t−1, t+1 and the square of the weight. Accompany the policy rule with timing, calibration and p. 12 look-ahead evidence. |
| [ATS p. 5](../data/raw/economies-09-00086.pdf#page=5), ATS-p05-002 and 003 | Damaged signs and a split after “60-day” | Replace 002 with ATS-01 and ATS-02. Replace 003 with ATS-04. The latter preserves the window only. Do not infer a complete volatility or portfolio implementation. |
| ATS-p05-006 and 007 | Continuous signal strength and signed direction may be confused. Narrative and Equation (1) use different bounds. | Keep 006 with context and use ATS-03 for 007. Retrieve 002, 003, 006 and 007 together. Ask which convention applies when unspecified. |
| [ATS p. 7](../data/raw/economies-09-00086.pdf#page=7), ATS-p07-011 and 013 | Repeated lookback discussion and a malformed month label | Use ATS-05 for 011, exclude 013. Month groups differ from daily votes. |
| GOV-p01-011 and ATS-p01-012 | Journal and DOI footers appear inside prose | Strip footer text only. Preserve DOI, authors and edition in metadata. |

### Eight short inputs

| ID | Characters | Finding and decision |
|---|---:|---|
| GOV-p06-001 | 73 | Exclude the standalone heading. The next paragraph was separately repaired and retains section metadata. |
| GOV-p08-001 | 98 | Exclude the incomplete Table 3 caption. |
| GOV-p11-007 | 34 | Exclude isolated numeric values. Their column labels cannot be recovered from the fragment. |
| GOV-p12-008 | 92 | Keep with GOV-p12-007. The feasibility qualification would otherwise lose the full-sample caveat. |
| ATS-p03-012 | 39 | Keep with ATS-p04-001. The sentence continues across the page boundary. Preserve both page references. |
| ATS-p13-014 | 96 | Exclude partial author contributions. |
| ATS-p15-001 | 10 | Exclude the appendix heading with its table region. |
| ATS-p15-012 | 70 | Exclude the bibliography fragment. |

The [profile](week4_profile.csv) records one disposition for every input. The [validation log](week4_validation_failures.csv) retains all matching conditions, including warnings that were resolved. Source-specific exceptions are tied to the frozen fingerprints. New PDFs require new review.


### Phase 2B decisions

The [review ledger](week4_quarantine_review.csv) covers all 71 former quarantines. The [second reader](../src/week4_remediation.py) compares the normalised letters and digits with the printed page text extracted by pypdf. All six mismatches were excluded. A match alone was insufficient for admission. For example, GOV-p07-008 belongs to another regression. Of 65 matches, 29 were excluded, 34 repaired and two restored with linked context.

Each word correction requires the second reader to find the hyphen and line break at the exact split. For instance, GOV-p05-001 retains the hyphen in “policy-related” and GOV-p03-004 rejoins “Intermediation”. On GOV p. 12 the squared label was checked visually. ATS-p13-001 stops before the garbled next sentence. The two recovered cross-page fragments retain both locators. ATS-p02-013 and ATS-p11-010 were withdrawn because their continuations were excluded.

| Pair | Decision |
|---|---|
| GOV-p01-006 and GOV-p03-001 | Keep the fuller introduction on p. 3. |
| GOV-p09-001 and GOV-p10-007 | Keep both. One defines the benchmark and the other calibrates policy exposure. The reviewed text distinguishes them. |
| GOV-p10-007 and GOV-p13-007 | Keep the Government calibration and omit the similar stock-market uncertainty discussion. |
| ATS-p11-007 and ATS-p13-009 | Keep the fuller results passage on p. 11. |
| ATS-p12-008 and ATS-p13-011 | Repairing “managed” exposed 78.79% containment. Keep the fuller p. 13 conclusion. |

The [method checks](../data/week4_method_evidence.json) preserve the reported expressions and source scope. Reject a missing or nonfinite input and a nonpositive GOV target. Treat zero as a neutral sign. These are project conventions. Equation (1) uses horizon returns ending at T−1. The sign of the mean vote gives direction, while the mean itself measures strength. The 60-day volatility window and four monthly groups serve different purposes. The notebook tests arithmetic with synthetic inputs only.
