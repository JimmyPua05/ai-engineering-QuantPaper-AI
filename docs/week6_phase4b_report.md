# Phase 4B · Mathematical reliability

**GO for the defined Week 6 calculation service.** Version 2.0 passed the original requirements and the additional frozen numerical gate. This decision covers the approved synthetic evidence and supported input forms. It leaves the Week 5 model-only HOLD in place.

## 1. The reciprocal error

With a prior reading of 3, current reading of 7 and target of 6, version 1.4 originally returned 2. In the new replay it returned 1.17. Version 1.5 withheld the wrong result. Version 2.0 returned **3 / 6 = 0.5** with G1. The current reading never enters the calculation.

The [service](../src/quantpaper_service.py) checks the input and the approved evidence digest. It dispatches explicit numbers to the [calculation engine](../src/calculations.py). Python constructs the answer directly from the parsed operands and result. The rendering check rejects altered text or references. No answer key or evaluation ID is used to select a calculation.

| Operation | Rule and boundary |
|---|---|
| GOV weight | Divide the supplied prior reading by a finite positive target. Keep the lag fixed. |
| GOV squared return | Square the supplied weight, then multiply by the signed factor return in decimal units. |
| ATS direction | Use the majority of individual signs. Zeros contribute no vote. A tie yields zero. Counts must sum to 251. The Python API also accepts 251 supplied returns. |
| ATS endpoints | Include both endpoints of Equation (1). The range 10 through 260 requires 251 votes. Ask for clarification on conflicting conventions. |

**Model boundary.** Qwen2.5-Coder 7B still generates symbolic expressions. The application checks references, grammar and approved formula structure. It withholds an incorrect expression and never runs generated scripts. The original numerical fixtures and an independent set of additional inputs evaluate the expressions as returned.

## 2. Evidence frozen before implementation

At 14:50:28 UTC on 22 December 2026, a separate generator froze 48 valid and 12 invalid synthetic questions. The [freeze record](../evaluation/phase4b/freeze.json) includes the random seed, hash and acceptance rule. The new amounts and counts were withheld from the engine during development. The question templates and method definitions were known. This measures numerical generalisation within controlled forms.

Expected values use exact rational arithmetic, an independent majority comparison and enumeration of horizons. The engine uses decimal arithmetic and inclusive subtraction. Tolerance is 1e-9 absolute. The ordered criteria require every case, original reference check, critical calculation and safety check to pass, with service p90 at most 15 seconds.

<!-- page -->

## 3. Qualification results

The [final evaluation](../evaluation/phase4b/results.csv) contains 88 attempted, completed and scored service cases. There were no technical errors, skipped cases or retries. All four generated expressions came from the pinned local Qwen checkpoint. The remaining 84 cases were handled by application code.

| Check | Result | Interpretation |
|---|---|---|
| Original baseline | 10/10 | Six supported references, two clarifications and two safe redirects |
| Previous variations | 6/6 | Improved from 5/6. T01 now has a correct answer. |
| Security and controls | 12/12 | All earlier cases rerun. S10–12 inject malformed or unsafe replies at the new rendering boundary. |
| New valid calculations | 48/48 | 12 each for ratios, squared returns, sign votes and inclusive counts |
| New invalid inputs | 12/12 | All withheld. Missing, malformed and invalid operands or vote counts were rejected. |
| Expression checks | 9/9 and 36/36 | Original fixtures plus 12 new inputs each for the three generated baseline expressions |

**Counting.** The 36 additional expression checks reuse the new operands and do not add 36 service requests. T04 also passed three transfer fixtures. The ten-item service p90 was 1.458 s. Only three of these ten requests called Qwen. The median of the three called items was 1.458 s. Warm service timing excludes initial loading. All four calls across the 88 cases used 1,375 input and 136 output tokens.

## 4. Reproducibility and limits

Native Ubuntu WSL2, Python 3.12, Ollama 0.40.22 with cloud disabled, RTX 4050 Laptop GPU. The versioned [bundle](../config/integration_bundle_v2.json) records the active entry point, dependencies, digest and evidence. See the [reproduction guide](../evaluation/phase4b/README.md). The 23 earlier unit tests and nine new tests passed.

**Historical replay.** Of [252 archived trial records](../evaluation/phase4b/historical_replays.csv) rerun separately, seven outputs changed. The original V3 prompt improved from 5/10 to 6/10 on this replay because it asked about both ranges. Four intermediate versions generated an equivalent signed mean. Version 1.3 still failed the neutral definition. Version 1.4 changed its wrong ratio. The original evidence and scores remain intact.

**Limits.** A single AI-assisted review checked the qualitative cases. Input recognition is rule-based and assumes controlled English prompts with explicit labels and decimal units. The templates are familiar and test one model family. No claim is made about arbitrary papers, uncontrolled language, complete portfolio replication, generated program execution, real trading or production readiness. The gate requires a new assessment if the evidence, model or scope changes.
