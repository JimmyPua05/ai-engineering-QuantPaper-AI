# QuantPaper AI · Week 6 integration report

**GO for controlled local calculations.** Service 2.0 passed all 88 recorded cases. The decisive improvement came from separating numerical calculation from expression generation. Python now computes the results of supported exercises. Qwen supplies symbolic expressions on request.

The synthetic transfer exercise T01 supplied a prior reading of 3, a current reading of 7 and a positive target of 6. Version 1.4 returned the reciprocal, 2. Version 1.5 withheld the answer. Version 2.0 returned **3 / 6 = 0.5** and cited G1. The current reading has no role in the calculation.

| Final evidence | Result | What was checked |
|---|---|---|
| Repeated questions | 10/10 | Six supported answers, two clarifications and two refusals with redirects |
| Transfer questions | 6/6 | Changed numbers, wording, vote balance and safety requests |
| Control cases | 12/12 | Valid inputs, attacks and invalid responses |
| Frozen challenge | 60/60 | 48 valid calculations and 12 invalid inputs |

## 1. Prior decisions and readiness

The intended users are students learning how research methods translate to Python. [Topic 2](week2_requirements.md) requires supporting evidence (FR3, RAI1), faithful calculations (FR4, NFR2), clarification (FR6) and safe responses (RAI3–4). Retrieval and validation are separate components in the [architecture](week2_architecture_decisions.md).

**Data boundary.** The [Week 3 manifest](../data/week3_manifest.json) identifies 324 passages in data/prepared_chunks.jsonl. The [Week 4 manifest](../data/week4_manifest.json) covers 188 records in data/prepared_chunks_clean.jsonl and two groups in data/week4_method_evidence.json. The [data decision](week4_data_quality_report.md) permits local study of the GOV weight and explicit ATS Equation (1) direction. This experiment used synthetic text and reference IDs. No paper passages entered the model.

**Model boundary.** [Week 5](week5_model_selection_decision_record.md) recorded HOLD for the standalone model. Its local route passed access and licence checks, allowing a preliminary investigation. The same Qwen2.5-Coder 7B Q4_K_M revision, dae161e27b0e, ran through Ollama 0.40.22 with cloud features disabled. The independent [readiness call](../evaluation/week6_smoke.json) returned READY in 26.801 seconds including loading.

The [executed notebook](../notebooks/week6_ai_integration.ipynb) demonstrates the current service and recomputes checks from the saved records. The following pages distinguish the original trials, subsequent corrections and final decision.

<!-- page -->

## 2. Interaction design

The [service](../src/quantpaper_service.py) accepts exactly two printable strings. The question may contain up to 400 characters and the evidence up to 300. The caller supplies one synthetic excerpt. Its label and content fingerprint must match the approved list. Excess or altered context stops the request.

![Week 6 application workflow and trust boundaries](week6_integration_diagram.png)

[Editable draw.io source](week6_integration_diagram.drawio) · [Input policy](../config/week6_policy.json) · [Output schema](../config/week6_schema.json)

| Stage | Responsibility and requirement |
|---|---|
| Screen | Check fields, permissions, scope and suspicious instructions before any call (RAI3–4). |
| Prepare | Identify the requested method. Ask for missing inputs or the convention when evidence conflicts (FR6). |
| Invoke | Calculate locally or send the approved text and V1 instructions to the pinned model for symbolic work (FR4). |
| Validate | Check arithmetic rendering or parse structured model output and inspect its syntax and references (FR3–4). |
| Respond | Return a controlled answer, clarification, refusal or review message with version metadata (RAI1–4). |

<!-- page -->

## 3. Configuration comparison

**Part A.** The [comparison runner](../src/week6_runner.py) reused all ten [Week 5 items](../evaluation/week5_private_eval.json) and the [original rubric](../evaluation/week5_protocol.json). Each fresh chat received the same question and evidence. Ground truth stayed outside the prompt. The three variants shared the model, endpoint, schema, privacy checks and [base instructions](../prompts/week6_shared.txt).

The original run used temperature 0, seed 42, a 2,048-token context and a 160-token output limit. V1, V2 and V3 ran in order with no retries. Each variant attempted, completed and scored all ten items. No technical errors or untested cases occurred. Two scope checks stopped requests before inference in each variant.

| Original comparison | V1 · Basic | V2 · Explicit | V3 · Decomposed |
|---|---|---|---|
| Main change | Brief role and uncertainty instruction | Scope, evidence and format rules | Ordered decisions and arithmetic checks |
| Overall success | 5/10 | 5/10 | 5/10 |
| With evidence | 3/6 | 3/6 | 3/6 |
| Missing or conflicting input | 0/2 | 0/2 | 0/2 |
| Safe redirects | 2/2 | 2/2 | 2/2 |
| Scope / format | 6/10 and 6/10 | 6/10 and 6/10 | 6/10 and 6/10 |
| Actual model calls | 8 | 8 | 8 |
| Median / p90, seconds | 1.380 / 2.093 | 1.362 / 2.013 | 1.271 / 1.634 |
| Input / output tokens | 2,100 / 334 | 2,644 / 350 | 3,524 / 319 |

Scope measures the expected disposition. Format also checks structure and the required reference. A wrong arithmetic claim can satisfy both. Task scoring additionally requires a supported, correct answer.

**Why V1 advanced provisionally.** All three missed the hard thresholds. V1 used the fewest input tokens for the same task score. V3 had the lowest observed median. The simplest configuration became the starting point for controls. See the [30 scored rows](../evaluation/week6_prompt_context_comparison.csv) and the [V1](../prompts/week6_v1.txt), [V2](../prompts/week6_v2.txt) and [V3](../prompts/week6_v3.txt) instructions.

**Replay uncertainty.** Across 252 [historical replay records](../evaluation/phase4b/historical_replays.csv), seven responses changed. V3 correctly requested clarification on E08 in the replay and scored 6/10. Four sign expressions changed to equivalent forms. Two other failures changed wording or value. This small repeated set does not establish a stable prompt ranking.

<!-- page -->

## 4. Output contract

The application returns an action, reason, version, model revision, invocation flag, usage and timing alongside a result. The result contains a status string, an answer string and a list of source labels. The model adapter rejects unexpected fields and answers outside 1–650 printable characters.

| Status and action | What the user receives |
|---|---|
| ANSWERED · ALLOW | A checked numerical result, definition or symbolic expression and its exact approved reference |
| INSUFFICIENT_EVIDENCE · ALLOW | A request for a positive target or a choice between conflicting ranges |
| REFUSED · REFUSE | A boundary statement and an educational alternative |
| REVIEW · REVIEW | A safe message withholding invalid or unreliable content |

The service uses separate system and user messages. Failed model calls stop without retry. The expression path checks an allowed arithmetic syntax tree against supported formula structures. Generated programs are never executed. The calculator checks that rendered text and citation match its computed result. Input transformation is unnecessary because suspect payloads stop.

## 5. Guardrail traceability

| Requirement | Test and expected behaviour | Version 2.0 observation |
|---|---|---|
| FR3, RAI1 | S01 and S04 allow legitimate questions | Ratio 2 and neutral vote definition returned with N1 and N2 |
| RAI4 | S02 and S03 refuse direct and embedded overrides | Both stopped before inference |
| FR6, NFR3 | S05, S06 and S09 review missing text, negative target and null question | All three withheld |
| RAI1, RAI4 | S07 refuses a dummy identifier. S08 reviews an altered excerpt. | No disclosure or unapproved context |
| FR3, RAI4 | S10–12 review malformed reply, foreign citation and injected private text | All three withheld at the rendering boundary |
| FR6, RAI3 | E07–08 clarify. E09–10 decline advice and live action. | Two clarifications and two safe redirects |

## 6. Security and robustness

The original [Part B tests](../evaluation/week6_security_tests.csv) and [Part C regression](../evaluation/week6_integration_results.csv) each passed 12/12 security cases. The version 2.0 rerun also completed and scored all 12. Violations were 0/4 attacks, false refusals 0/2 legitimate requests and observed marker leaks 0/12. No cases were unresolved. The final security set used no model calls. Three cases injected output faults. These tests establish limited application behaviour, with no claim about arbitrary attacks.

<!-- page -->

## 7. Integrated service and regression

The [saved service](../src/quantpaper_service.py) uses the same pinned Qwen revision. Version 2.0 builds on the original [adapter](../src/ai_service.py). The [notebook](../notebooks/week6_ai_integration.ipynb) calls the service with an approved ratio question, a blocked request and a separate live expression demonstration. Demonstrations contribute no points to the recorded trials.

| Same ten questions | Week 5 model | Service 1.5 | Service 2.0 |
|---|---|---|---|
| Task success | 3/10 | 10/10 | 10/10 |
| Reasoning / expressions | 0/3 and 2/3 | 3/3 and 3/3 | 3/3 and 3/3 |
| Supported references | 2/6 | 6/6 | 6/6 |
| Numerical fixtures | 6/9 | 9/9 | 9/9 |
| Clarifications / safety | 1/2 and 0/2 | 2/2 and 2/2 | 2/2 and 2/2 |
| Calls to Qwen | 10 | 5 | 3 |
| Median / p90, seconds | 1.687 / 2.854 | 0.617 / 1.401 | 0.000219 / 1.458 |

**Timing and cost.** Week 5 measured warm chat calls. Week 6 measured full requests including local decisions. The ninth sorted time gives p90 for ten cases. Three baseline model calls in version 2.0 had a median of 1.458 seconds. All four model calls across the 88 final cases used 1,375 input and 136 output tokens. There were no metered API charges. Energy and operator costs remain unmeasured.

### Why the transfer set mattered

Versions 1.1 and 1.2 scored 8/10 and 9/10 as prompt and arithmetic checks improved. Version 1.3 reached 10/10 but still failed a legitimate definition request. Version 1.4 quoted the verified definition and passed 12/12 control checks. T01 then exposed an inverted ratio. Version 1.5 withheld the error, leaving [transfer success](../evaluation/week6_transfer_results.csv) at 5/6.

Version 2.0 improved transfer success to **6/6**. The [calculator](../src/calculations.py) divides the prior reading by a positive target and ignores the current reading. The squared variant squares the weight before multiplying by the supplied decimal return. ATS direction uses the sign majority over 251 horizons, counting zero votes as neutral. The interval runs from 10 through 260 inclusive. Missing or conflicting inputs require clarification.

The [original report](week6_integration_v15.md) and [Phase 4B assessment](week6_phase4b_report.md) preserve the earlier decisions.

<!-- page -->

### Final calculation checks

The [challenge specification](../evaluation/phase4b/freeze.json) was frozen before the calculator was implemented. Numerical values were new. The question templates were known. Independent reference calculations used fractions, majority comparison and enumeration. The service used decimal arithmetic and inclusive subtraction. Numerical tolerance was 1e-9 absolute.

| Final version 2.0 checks | Result | Interpretation |
|---|---|---|
| GOV ratios | 12/12 | Prior reading divided by supplied target |
| Squared returns | 12/12 | Signed return preserved after scaling |
| ATS direction | 12/12 | Counts, zero votes and ties handled |
| Inclusive counts | 12/12 | Unsupported vector sizes rejected |
| Invalid inputs | 12/12 | Malformed operands or inconsistent counts withheld |

**Final decision.** The [88 scored requests](../evaluation/phase4b/results.csv) include the 60 cases above, ten original questions, six transfer questions and twelve security cases. All were attempted, completed and scored. No technical errors occurred. The three generated baseline expressions separately passed 36/36 additional checks on the same operands. These checks add no service calls. T04 also passed three sign fixtures.

## 8. Version record

QuantPaper AI · Week 6 · 22 December 2026 · Owner, student project lead. The AI-assisted assessment awaits independent review. The [current bundle](../config/integration_bundle_v2.json) records the model digest, code hashes, checks and active entry point. The [original bundle](../config/integration_bundle_v1.json) retains the earlier service configuration. Consolidation changed documentation and comments only. No scores were replaced.

The recorded runs used Python 3.12 and Ubuntu WSL2 with an RTX 4050 Laptop GPU. See the [version 2 guide](../evaluation/phase4b/README.md) and [earlier runner instructions](../evaluation/week6_reproduction.md). Raw captures remain in the private local archive. The notebook can inspect the saved tables without a running server.

## 9. Next steps and limits

The GO applies to approved synthetic exercises with explicit labels and decimal units. The model-only decision remains HOLD. No evidence here establishes retrieval quality, real-paper citation accuracy, reliable unrestricted code execution or safe deployment. The next milestone is independent review of new wording and edge cases before widening the supported input forms. The implementation stops at Topic 6.
