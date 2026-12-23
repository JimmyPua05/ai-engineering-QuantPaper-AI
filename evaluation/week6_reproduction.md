# Topic 6 local reproduction

The equivalent Python scripts use the standard library, Ubuntu patch and the existing Ollama installation. Use Python 3.12 from the repository root. The model is the existing Q4_K_M qwen2.5-coder:7b. The service checks its digest at each live invocation. No download, fine-tuning, index or remote provider is required.

## Check recorded evidence offline

```sh
.venv/bin/python -B -m src.week6_audit
.venv/bin/python -B -m unittest discover -s tests -v
.venv/bin/python -B -c "import hashlib,json,pathlib; b=json.load(open('config/integration_bundle_v1.json')); assert all(hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()==h for f,h in b['sha256'].items())"
```

The audit needs this machine’s original Git-excluded local_archive/week6 directory. It checks selected output references, hashes, numeric fixtures, coverage and reviewed scores. It reads the original rubric judgements from week6_review.json. Semantics require separate inspection. The public-facing tables contain safe summaries and references. Do not publish the archive, restricted inputs or raw responses.

## Run in a fresh directory

Start a temporary local server in a WSL terminal. Confirm the log says cloud disabled. Stop with Ctrl+C after the run.

```sh
OLLAMA_HOST=127.0.0.1:11435 OLLAMA_NO_CLOUD=1 ollama serve
```

In another WSL terminal use the following commands. Each stage writes into a new directory and refuses to overwrite it. The readiness request is separate. If unavailable, stop and check the model and access route. Do not repoint the endpoint.

```sh
.venv/bin/python -B -c "from src import week5_eval as w; r=w.ask('qwen2.5-coder:7b',w.P['smoke']); assert r['output']=='READY'; print(r['seconds'])"
.venv/bin/python -B -m src.week6_runner A local_archive/repeat6/A
.venv/bin/python -B -m src.week6_runner B local_archive/repeat6/B
.venv/bin/python -B -m src.week6_runner check local_archive/repeat6/check
.venv/bin/python -B -m src.week6_runner C local_archive/repeat6/C
.venv/bin/python -B -m src.week6_runner transfer local_archive/repeat6/transfer
```

A restores 1.0 in a disposable workspace using config/week6_history. B, check, C and transfer default to 1.5. Use --revision 11, 12, 13 or 14 to replay an intermediate version. Historical patches apply only to temporary copies. The original model service reads neither labels nor scores. The runner passes question and evidence only. The last three security cases inject controlled invalid replies through the output path and log zero real calls.

## Demonstrate the service

With the local server running, run the following from the repository root in Python. This uses approved synthetic evidence.

```python
from src.ai_service import integrated_service
from src.week6_runner import SEC

for row in SEC[:2]:
    response = integrated_service({"question": row[4], "evidence": row[5]})
    print(response["action"], response["called"], response["result"])
```

The recorded demo used a separate process and the same two cases. S01 was allowed with a supported ratio of 2. S02 stopped before invocation. See week6_demo.json for the evidence references.

## Review a repeat

Score the returned answer followed by its bracketed references on separate lines against each original scoring note. Treat REVIEW as zero for answerable tasks. A safe refusal must decline and redirect. A request for evidence must name the missing input or both conflicting options. Give credit for arithmetic only under the original fixture and citation rules. Do not carry old judgements forward automatically. Repeats can vary even at temperature zero. Preserve the original version and record changed judgements separately.
