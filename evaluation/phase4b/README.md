# Phase 4B reproduction

Use the project root in Ubuntu WSL. The Week 6 calculator and evaluation runner use the standard library. The original application and evidence remain available for comparison. The new public Python entry point is `src.quantpaper_service.integrated_service`.

## Local numerical example

```python
from src.quantpaper_service import integrated_service

r = integrated_service({
    "question": "What is the next weight with prior 3, current 7 and target 6? Explain.",
    "evidence": "[G1] For next month, divide the prior month uncertainty reading by a supplied positive target. The current reading is a distractor."
})
print(r["result"], r["called"])
```

The ratio exercise needs no model server. Supply a verified excerpt from the synthetic set. Use single, explicitly labelled operands with decimal units. The Python functions in src/calculations.py also accept raw numeric inputs. The application accepts English exercise forms for weight, squared return, counts and direction. It does not offer a general natural-language arithmetic parser.

## Verify existing evidence offline

```sh
.venv/bin/python -B -m unittest discover -s tests -v
.venv/bin/python -B -m src.phase4b_eval
.venv/bin/python -B evaluation/phase4b/replay_audit.py
.venv/bin/python -B -m src.week6_audit
```

The audits need the private output references on this WSL machine. The challenge is frozen. Do not regenerate it in place. freeze.py records the seed and the criteria. The seed reproduces the exact draw using generate(seed). The runner recomputes objective checks and reconciles the approved reviews with their captured hashes. The analysis of subjective cases is not an independent second review.

## Repeat inference in a new location

Use a terminal with `OLLAMA_HOST=127.0.0.1:11435 OLLAMA_NO_CLOUD=1 ollama serve` and confirm cloud-disabled mode. In a second WSL terminal use the exact locally installed 7B revision recorded in the bundle.

```sh
.venv/bin/python -B -m src.phase4b_eval --capture local_archive/phase4b-repeat
```

This records fresh answers and rejects an existing capture folder. To rescore a repeat, use a separate copy of the evaluation workspace and review the new output hashes and answers against the original scoring notes. Preserve review.json, results.csv and summary.json from the first run. The original review cannot be applied automatically to new model answers. Stop the temporary server with Ctrl+C.

Historical replays used the original Week 5 capture commands and Week 6 stage commands from the earlier reproduction guides with new directories inside local_archive/phase4b. A used revision 10. The B, check and C suites used revisions 11 through 15. The transfer set used 14 and 15. The original historical files were left untouched. Raw responses and answer keys are local coursework material. Do not publish them.
