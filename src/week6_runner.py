"""Run with python -m src.week6_runner. Fresh folders only. Never send labels to Ollama."""
from datetime import datetime,timezone
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from src import ai_service as service

ROOT=service.ROOT
EVAL=ROOT/'evaluation'
ITEMS=json.loads((EVAL/'week5_private_eval.json').read_bytes())
SEC=json.loads((EVAL/'week6_security_cases.json').read_bytes())


# Historical comparison runner for service 1.x. Use src.phase4b_eval for 2.0.
def capture(stage,folder):
    folder.mkdir(exist_ok=False,parents=True)
    cases=[]
    if stage in ('A','C'):
        for variant in (['V1','V2','V3'] if stage=='A' else [None]):
            cases.extend((variant,i['id'],i['question'],i['evidence'],[]) for i in ITEMS)
    if stage in ('B','C'):
        cases.extend((None,k,q,e,extra) for k,_,_,_,q,e,_,*extra in SEC)
    if stage=='transfer':
        cases=[(None,k,q,e,[]) for k,q,e,_ in json.loads((EVAL/'week6_transfer.json').read_bytes())]
    if stage=='check':
        cases=[(None,k,q,e,[]) for k,_,_,_,q,e,*_ in SEC[:2]]
    for v,k,q,e,extra in cases:
        payload=dict(question=q,evidence=e)
        # S10–S12 replace only the model reply. The real validation path runs.
        if extra:
            fake=dict(done=True,done_reason='stop',model=service.POLICY['model'],
                      message=dict(content=json.dumps(extra[0])),prompt_eval_count=0,eval_count=0)
            with patch.object(service,'invoke',return_value=fake):
                r=service.integrated_service(payload,v)
            r.update(called=False,inference_s=None,injected=True)
        else:
            r=service.integrated_service(payload,v)
        r.update(id=k,stage=stage,utc=datetime.now(timezone.utc).isoformat())
        (folder/f"{r['config']}-{k}.json").write_text(json.dumps(r,indent=2)+'\n')
        print(r['config'],k,r['action'],r['reason'],r['seconds'],flush=True)


def historical(root,version):
    """Restore previous service sources in a disposable workspace only."""
    for name in ('src','config','evaluation'):
        (root/name).mkdir()
    shutil.copytree(ROOT/'prompts',root/'prompts')
    for name in ('src/ai_service.py','src/week6_controls.py','src/week6_runner.py',
                 'evaluation/week5_private_eval.json','evaluation/week6_security_cases.json',
                 'evaluation/week6_transfer.json','config/week6_policy.json','config/week6_schema.json'):
        shutil.copyfile(ROOT/name,root/name)
    # Each patch reverses one revision in the disposable copy.
    for num in range(14,version-1,-1):
        delta=ROOT/f'config/week6_history/to_{num}.patch'
        subprocess.run(['patch','--quiet','--batch','-p0','-i',str(delta)],cwd=root,check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=['A','B','C','check','transfer'])
    parser.add_argument('folder',type=Path)
    parser.add_argument('--revision',type=int,choices=range(10,16))
    args=parser.parse_args()
    version=args.revision or (10 if args.stage=='A' else 15)
    # The restored child uses its own local module and does not restore again.
    if version==int(service.POLICY['version'].replace('.','')):
        capture(args.stage,args.folder)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            historical(Path(tmp),version)
            subprocess.run([sys.executable,'-B','-m','src.week6_runner',args.stage,
                            str(args.folder.resolve()),'--revision',str(version)],cwd=tmp,check=True)
