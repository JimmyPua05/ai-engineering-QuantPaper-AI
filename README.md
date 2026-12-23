# QuantPaper AI — A Research-Grounded Quantitative Finance Code Assistant

> **Public coursework copy.** The private Week 5 questions, raw model responses, transfer answer key, frozen challenge and its seed stay local. The Week 5 CSV contains scores and timing with the response column removed. The Week 6 notebook omits the live response. Historical manifests describe the original local runs. Full evaluation and checksum verification require the original private files.

> An AI-powered assistant that helps students and beginner quantitative finance researchers understand research papers and translate selected quantitative finance methods into Python code.

## Problem Statement

Quantitative finance research papers often contain mathematical formulas and technical methodologies that can be difficult for students and beginners to understand and implement correctly. Although Large Language Models (LLMs) can generate Python code, their outputs may contain implementation errors or fail to follow the methods described in the original research. An AI engineering solution combining Retrieval-Augmented Generation (RAG), LLM-based code generation, and automated testing could help users retrieve relevant research evidence, generate implementations, and evaluate their correctness.

## Evidence of the Problem

- **ResearchCodeBench (2025):** Research on evaluating code generation from research papers provides a relevant benchmark for investigating how well AI systems translate research into code.  
  Source: https://arxiv.org/abs/2506.02314

- **QuantCode-Eval (2026):** A related evaluation resource for quantitative research code generation that may help inform the project's evaluation methodology. Its findings and scope should be verified against the full paper before making specific claims.  
  Source: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6801618

## Initial Related Work / Existing Approaches

- **Paper2Code (ICLR 2026):** Investigates generating code from research papers. It provides a relevant reference for designing a research-to-code workflow. The specific limitations and differences from QuantPaper AI need to be confirmed by reviewing the paper.  
  Source: https://arxiv.org/abs/2504.17192

- **ResearchCodeBench (2025):** Provides a benchmark related to code generation from research papers. It can inform the evaluation of generated implementations, although a benchmark alone does not provide the complete application proposed in this project.  
  Source: https://arxiv.org/abs/2506.02314

- **QuantCode-Eval (2026):** Relevant to evaluating code generation for quantitative research. Its evaluation methods and limitations should be examined to identify a specific engineering gap that QuantPaper AI can address.  
  Source: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6801618

## Project Objectives

- **O1:** To develop a RAG system that retrieves relevant information from selected quantitative finance research papers and provides source references.
- **O2:** To generate Python implementations of selected quantitative finance methods based on retrieved research evidence.
- **O3:** To evaluate generated implementations using predefined test cases and verified reference implementations.

## Target Users

- Undergraduate students learning quantitative finance.
- Beginners who want to understand and implement quantitative finance research methods.
- Students and researchers who want to translate mathematical methods from research papers into Python code.

## Active research papers

- [GOV PDF](data/raw/risks-13-00055.pdf) · Thorsten Lehnert (2025). [Political Uncertainty-Managed Portfolios](https://doi.org/10.3390/risks13030055). *Risks 13(3), 55*.

- [ATS PDF](data/raw/economies-09-00086.pdf) · Renata Guobužaitė and Deimantė Teresienė (2021). [Can Economic Factors Improve Momentum Trading Strategies? The Case of Managed Futures during the COVID-19 Pandemic](https://doi.org/10.3390/economies9020086). *Economies 9(2), 86*.

The prototype supports two calculations. GOV divides lagged government uncertainty by a supplied target. ATS takes the sign of the mean of 251 return signs under Equation (1). It must state the chosen horizon convention and identify missing evidence. Full backtests, estimation of proprietary inputs and personal investment decisions are outside scope.

## Week 3 · Reproduce the PDF pipeline

The [executed notebook](notebooks/week3_pipeline.ipynb) and [Python pipeline](src/week3_pipeline.py) use [two registered editions](data/sources.json). The native WSL run extracted text from all 32 pages. With a 500-character limit, fixed splitting produced 256 passages and cut between letters 133 times. Paragraph-aware splitting produced 324 passages and cut between letters zero times. The selected method leaves eight passages shorter than 100 characters. These results measure segmentation only.

From the repository root, use Python 3.12 with the pinned reader. In the existing WSL setup, activate the project environment with `source .venv/bin/activate`. In a fresh environment install `python -m pip install -r requirements-data.txt`. For interactive work use the **QuantPaper-AI (.venv)** kernel.

```sh
python src/week3_pipeline.py --verify
python src/week3_pipeline.py
python -m unittest discover -s tests -p 'test_week3_pipeline.py' -v
```

The first command checks saved outputs without replacing them. The second rebuilds Week 3 and updates the manifest timestamps. The third exercises the pipeline in temporary storage. For a first build without saved outputs, run the second command first.

| Topic 3 evidence | Files |
|---|---|
| Sources and rationale | [Inventory](docs/week3_data_inventory.md) · [Decisions and comparison](docs/week3_pipeline_decisions.md) |
| Workflow | [Diagram](docs/week3_pipeline_diagram.png) · [Editable Draw.io file](docs/week3_pipeline_diagram.drawio) |
| Part B | [Per-paper files](data/processed/) · [Preparation manifest](data/week3_manifest.json) |
| Part C | [V1 passages](data/pipeline_v1/documents/prepared_text.jsonl) · [Run manifest](data/pipeline_v1/documents/pipeline_manifest.json) |
| Frozen input to Topic 4 | [Prepared JSONL](data/prepared_chunks.jsonl) · [Compatibility pickle](data/chunks.pkl) |

Week 3 outputs remain frozen as the baseline. The [ten reviewed notes](notebooks/week3_project/data/prepared_chunks.jsonl) and their [manifest](notebooks/week3_project/data/week3_manifest.json) are separate evidence. The legacy notes script writes its own CSV logs under `docs/legacy_notes_*`. It does not perform the current quality review.

The articles carry [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the authors, DOI, licence and change notes with derived records. Both files are the original 16-page journal PDFs. Treat separately credited materials and datasets separately. Other background readings are outside this two-paper permission review.

## Weekly Progress

| Week | Focus | Deliverable | Status |
|------|-------|-------------|--------|
| W1 | System map + project scope | README + project scope document | ✅ Completed |
| W2 | Related work review + data source selection | Literature review + confirmed data sources | ✅ Completed |
| W3 | Document preparation | [Executed PDF pathway](notebooks/week3_pipeline.ipynb), both manifests and repeatability checks | Verified locally in WSL, pending submission |
| W4 | Data quality and responsible data | [Executed notebook](notebooks/week4_quality.ipynb) · [Quality report](docs/week4_data_quality_report.md) | GO for two local teaching tasks (188 passages) |
| W5 | Model selection | [Decision record](docs/week5_model_selection_decision_record.md) · [PDF](docs/week5_model_selection_decision_record.pdf) | HOLD for integration after 30 responses |
| W6 | AI integration and guardrails | [Executed notebook](notebooks/week6_ai_integration.ipynb) · [Report](docs/week6_integration_report.md) · [PDF](docs/week6_integration_report.pdf) | GO for controlled local calculations |
| W7 | Evaluation | Experimental results and comparison | ⬜ Not started |
| W8 | Documentation and refinement | Updated README + final project documentation | ⬜ Not started |

## Topic 4 · Quality review and Topic 7 hand-off

**GO** for the GOV weight and explicit ATS Equation (1) direction. The [two evidence groups](data/week4_method_evidence.json) link all ten reviewed notes to the printed methods. Of 324 inputs, 188 remain (75 GOV, 113 ATS). The [71-case review](docs/week4_quarantine_review.csv) recovered 36 and excluded 35. Five earlier selections were withdrawn. No embeddings, retrieval, model evaluation or code generation ran.

For Topic 7 (Week 9), use [the reviewed JSONL](data/prepared_chunks_clean.jsonl) or its [matching pickle](data/chunks_clean.pkl) after checking the [Week 4 manifest](data/week4_manifest.json). Keep the original Week 3 exports and the legacy ten-note directory out of the index. Use `record_id` for joins. Use the evidence groups for method questions. Honour `required_context_ids`, cite every relevant page, distinguish paraphrases from quotations and clarify conflicting ATS conventions. If context is missing, withhold the answer. No record authorises automatic code generation or external transfer. See the [quality gate and owners](docs/week4_data_quality_report.md).

In a fresh Python 3.12 environment, install `python -m pip install -r requirements-week4.txt`. Use the QuantPaper-AI kernel in WSL. Run the [notebook](notebooks/week4_quality.ipynb) or the [script](src/week4_quality.py) from the repository root. The first command below creates only Week 4 outputs. The second checks them against a temporary rebuild. Run verification before rebuilding to detect local changes. The chart fingerprint assumes the same Matplotlib rendering environment.

```sh
python src/week4_quality.py
python src/week4_quality.py --verify
python -m unittest discover -s tests -v
```

[Input profile](docs/week4_profile.csv) · [Rule flags](docs/week4_validation_failures.csv) · [Duplicate review](docs/week4_duplicate_review.csv) · [Repair decisions](docs/week4_repair_review.md) · [Coverage](docs/week4_coverage_by_source.png)

## Topic 5 · Model selection

**HOLD for integration.** Three local models completed the same ten synthetic probes without request errors. Qwen2.5-Coder 7B scored 3/10, Coder 1.5B scored 1/10 and Qwen2.5 1.5B scored 0/10 under the strict rubric. All missed citation, method and safety requirements. Keep 7B for investigation only. Reassess ATS signs, ambiguity handling, evidence labels and safe redirects before integration. Week 4 remains GO for its two local data tasks.

[Decision and limitations](docs/week5_model_selection_decision_record.md) · [PDF](docs/week5_model_selection_decision_record.pdf) · [Private specification](evaluation/week5_private_eval.json) · [Protocol](evaluation/week5_protocol.json) · [Scored responses](evaluation/week5_evaluation_results.csv) · [Runner](src/week5_eval.py) · [Reproduction guide](evaluation/week5_reproduction.md)

Run `python src/week5_eval.py` for offline verification. Keep the private answer key and raw responses within the authorised coursework environment.

## Topic 6 · Integration and mathematical reliability

**GO for controlled local calculations.** The [version 2.0 service](src/quantpaper_service.py) uses [Python](src/calculations.py) for labelled numerical requests and local Qwen2.5-Coder 7B for symbolic expressions. The Week 5 model-only HOLD remains in the decision record. Both service versions scored 10/10 on the original questions. On the six transfer questions, version 2.0 improved from 5/6 to 6/6 by computing the prior reading divided by the target.

![Week 6 service workflow](docs/week6_integration_diagram.png)

| Week 6 material | Files |
|---|---|
| Consolidated submission | [Markdown report](docs/week6_integration_report.md) · [PDF report](docs/week6_integration_report.pdf) |
| Demonstration | [Executed notebook](notebooks/week6_ai_integration.ipynb) · [PNG](docs/week6_integration_diagram.png) · [Editable draw.io diagram](docs/week6_integration_diagram.drawio) |
| Part A | [Three prompt configurations](evaluation/week6_prompt_context_comparison.csv) · [Original runner](src/week6_runner.py) |
| Parts B and C | [Security cases](evaluation/week6_security_tests.csv) · [Original regression](evaluation/week6_integration_results.csv) · [Transfer checks](evaluation/week6_transfer_results.csv) |
| Final assessment | [88 results](evaluation/phase4b/results.csv) · [Decision summary](evaluation/phase4b/summary.json) · [Current bundle](config/integration_bundle_v2.json) · [Reproduction](evaluation/phase4b/README.md) |
| Earlier evidence | [Service 1.5 report](docs/week6_integration_v15.md) · [Original PDF](docs/week6_integration_v15.pdf) · [Version 1 bundle](config/integration_bundle_v1.json) · [Phase 4B report](docs/week6_phase4b_report.md) · [Phase 4B PDF](docs/week6_phase4b_report.pdf) |

Open the notebook with **QuantPaper-AI (.venv)** in WSL. Run All checks the saved comparisons, demonstrates the service and reruns the frozen challenge. The optional expression cell uses the pinned model on local port 11435 when available. It skips live inference if the model is unavailable. Keep private captures out of Git.

The 88 cases comprise 10 original questions, 6 transfer questions, 12 security checks, 48 numerical cases and 12 invalid inputs. All passed. The generated expressions also passed 36 checks using the same numerical inputs. Four of the 88 requests called Qwen. The decision applies to approved synthetic evidence and controlled exercise forms.

From the project root, verify the original records locally with the private archive available.

```sh
.venv/bin/python -B -m src.week6_audit
.venv/bin/python -B -m src.phase4b_eval
.venv/bin/python -B -m unittest discover -s tests -v
```

## References
Hua, T., Hua, H., Xiang, V., Klieger, B., Truong, S. T., Liang, W., Sun, F.-Y., & Haber, N. (2025). ResearchCodeBench: Benchmarking LLMs on implementing novel machine learning research code. arXiv. https://doi.org/10.48550/arXiv.2506.02314

Lu, W., Yuan, Z., Wu, H., Jin, D., & Wu, C. (2026). QuantCode-Eval: Benchmarking quantitative strategy code reproduction from finance papers. SSRN. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6801618

Thorsten Lehnert (2025). [Political Uncertainty-Managed Portfolios](https://doi.org/10.3390/risks13030055). *Risks 13(3), 55*.

Renata Guobužaitė and Deimantė Teresienė (2021). [Can Economic Factors Improve Momentum Trading Strategies? The Case of Managed Futures during the COVID-19 Pandemic](https://doi.org/10.3390/economies9020086). *Economies 9(2), 86*.

Seo, M., Baek, J., Lee, S., & Hwang, S. J. (2025). Paper2Code: Automating code generation from scientific papers in machine learning. arXiv. https://doi.org/10.48550/arXiv.2504.17192
