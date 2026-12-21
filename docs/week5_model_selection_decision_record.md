# Week 5 Model Selection Decision Record — Part A
Status: Part A documentary comparison, provisional. No model has been selected for deployment or evaluated on the held corpus. Sources checked 21 December 2026.

## A1 — Project and data boundary
QuantPaper AI helps students and beginner researchers interpret selected finance papers and produce Python. FR2 retrieves passages; FR3 cites sources; FR4 generates Python with assumptions; FR6 flags insufficient evidence. Retrieval, generation and controlled validation are separate (docs/week2_requirements.md; docs/week2_architecture_decisions.md)

Topic 4 gate: HOLD the corpus for downstream indexing, formula-based code generation and public release. All 426 reviewed chunks lack page numbers; formula defects and unresolved sharing permissions remain. Saved exports are for local review under applicable access terms, not approved model input. See docs/week4_data_quality_report.md sections 5 and 8.

Topic 3 boundary: notebooks/week4_quality.ipynb audits notebooks/week3_project/data/prepared_chunks.jsonl and chunks.pkl; week3_manifest.json records provenance of prepared inputs. Risks include restricted-source terms, contact details, missing page references and corrupted equations. Recheck permissions, citations and equations against PDFs, then rerun validation before lifting the gate. Output contract: source-linked explanation and Python with explicit assumptions, or an insufficient-evidence response; generated code is not validated merely by generation.

## A2 — Build, buy, adopt or adapt
Build a foundation model from scratch offers control but disproportionate data, compute and skills costs. Buy a hosted API reduces serving work but adds recurring cost, vendor dependence and a data-transfer boundary. Adopt open weights gives deployment control but adds hardware, serving and licence obligations. Adapt or fine-tune adds data and maintenance burden and cannot use the held corpus.

Provisional route: evaluate an adopted code-oriented model first, without fine-tuning, on separately cleared or synthetic examples. Keep a hosted model as a comparator only after its terms, data handling and cost are verified. This is a research preference, not a deployment approval.

## A3 — Constraints and priorities
Hard checks: (H1) the input, model licence and deployment route must be permitted for the intended use, with appropriate privacy controls. Verify source rights and provider terms; the held corpus fails the current input gate. (H2) text input and text output are required for questions, explanations and Python. Check official model documentation and route availability. (H3) the integrated system must support FR3 and FR6: citations must resolve to supporting supplied evidence and unsupported cases must be flagged. Verify on a cleared test set; a model card alone is not proof.

Soft priorities: (S1) grounded code quality and test pass rate; (S2) latency and total operating cost. Topic 2's initial targets include NFR2 test pass rate at least 80% and NFR4 p90 at most 15 seconds. Treat them as evaluation targets, not measured results. Record hardware, prompt, dataset and workload before comparing.

## A4 — Candidate comparison
Sources checked 21 December 2026. The following are documentary facts and open questions, not benchmark results.

- Qwen/Qwen2.5-Coder-7B-Instruct (Qwen): Privacy: self-hosting is possible but the actual route is unverified. Lineage/licence: model card and Apache-2.0; training-data lineage not independently checked. Performance: unmeasured on this task. Functionality: text generation oriented to code. Control: weights allow local deployment. Cost: hardware and operating costs unknown. Effort: serving, integration and evaluation required. Source: https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct
- Meta Llama 3.2 1B, Ollama tag llama3.2:1b: Privacy: local route possible, not verified here. Lineage/licence: Meta model distributed via Ollama; applicable licence conditions remain to be checked. Performance: unmeasured. Functionality: text input/output; listing gives 128K context. Control: local serving possible. Cost: listing shows 1.3 GB; compute and operating costs unknown. Effort: runtime setup and evaluation required. Source: https://ollama.com/library/llama3.2
- OpenAI gpt-6.1-terra: Privacy: provider-hosted; data handling and suitability are unverified. Lineage/licence: OpenAI model; service terms and training lineage need review. Performance: unmeasured. Functionality: text and image input, text output; code grounding remains to be tested. Control: provider-dependent. Cost: listed $1 input and $5 output per million tokens; total workload cost unestimated. Effort: API integration and evaluation, plus access checks. Source: https://developers.openai.com/api/docs/models/gpt-6.1-terra

## A5 — Hard screen and next decision
FAIL excludes a candidate for the specified use; NOT VERIFIED blocks execution until resolved. The held corpus fails H1 for downstream use for every route. The text-interface part of H2 is documented for all three, but operational access is not established. H3 is not verified for any candidate.

Qwen: H1 blocked by the corpus gate and unverified deployment controls; H2 interface documented, runtime unverified; H3 untested. Llama: H1 blocked, including licence applicability; H2 interface documented, runtime unverified; H3 untested. OpenAI: H1 blocked, including provider data terms; H2 interface documented, access unverified; H3 untested. None is approved for the held corpus or deployment.

Conditional evaluation priority: Qwen first, because its card is code-oriented and weights permit a local route, not because it has proved best. Llama is a smaller local comparator; OpenAI is a paid hosted comparator only if its route and cost are approved. No inference, installation or API call was made.

Next: resolve rights, page references and equation defects, then rerun Topic 4 validation and review its gate. Separately prepare a cleared or synthetic test set with supported and unsupported cases. Verify route and terms, adjudicate citations and abstentions, run predefined Python tests, and measure p90 latency and costs under the same documented workload. Re-screen against H1–H3 before selecting a model; compare the results with docs/week2_evaluation_criteria.md.