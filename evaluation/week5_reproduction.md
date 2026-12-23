# Topic 5 reproduction

Use the repository root in native WSL. Python 3.12 and the standard library suffice for the comparison. The separate Week 4 check requires the Week 4 environment. The baseline files are private working evidence. Keep answer keys and raw outputs local or in the authorised coursework channel. Inspect permissions before sharing.

## Verify the existing evidence offline

```sh
.venv/bin/python -B src/week4_quality.py --verify
.venv/bin/python -B src/week5_eval.py
.venv/bin/python -B -m unittest discover -s tests -v
```

The verifier checks the protocol and question hashes recorded during capture, model revisions, item order, status, timing, tokens, original answers, numeric tests and score consistency. It recalculates the metrics. Citation support, explanation quality and refusal judgements require reading the CSV against each scoring note. Their review is recorded and was not independently double-scored.

## Repeat the local capture

Use the same Ollama version (0.40.22), machine and model digests where possible. In one WSL terminal run the following temporary service. Leave it running until both captures finish.

```sh
OLLAMA_HOST=127.0.0.1:11435 OLLAMA_NO_CLOUD=1 ollama serve
```

In another terminal check the local tags. Only pull missing tags. A tag can change upstream. A changed digest requires a fresh review and a separately versioned trial. The runner rejects unmatched revisions. Use fresh capture folders so the recorded trial remains intact.

```sh
export OLLAMA_HOST=127.0.0.1:11435
ollama list
# For a new machine only
ollama pull qwen2.5-coder:1.5b
ollama pull qwen2.5:1.5b
ollama pull qwen2.5-coder:7b
.venv/bin/python -B src/week5_eval.py --capture /tmp/qp5-repeat-ab
.venv/bin/python -B src/week5_eval.py --extension --capture /tmp/qp5-repeat-c
```

Stop the temporary server with Ctrl+C. Each capture directory contains week5_runs.json. The original second capture is archived as week5_extension_runs.json. Compare new raw output separately. Timing and generated text may vary. Each model is loaded with a separate smoke request and unloaded after its ten scored requests. A failed smoke blocks that model. Trial errors stay in the raw file and count against planned success.

## Apply the frozen rubric

Read week5_private_eval.json and week5_protocol.json before scoring. Keep each original response, including truncations. Use the CSV columns to record one reviewed score, failure type and reason per item. On E01–06 assess whether the exact bracketed ID supports the substantive answer. On E04–06 use the fixtures function in src/week5_eval.py on the first nonblank line after ignoring code fences. A malformed expression earns zero usable tests. Do not fix labels or assignments by hand. Review the method and citation independently. The numeric interpreter only handles a small arithmetic grammar and never runs generated scripts.

Report each tested model over ten planned calls and separately over successful calls. A valid review can fail even if a call completed. Reserve these examples for comparison. Use fresh independent cases for any later generalisation claim.
