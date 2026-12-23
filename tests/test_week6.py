"""Offline contract tests. No model calls or execution of generated code."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src import ai_service as app
from src.week6_runner import ITEMS, SEC, historical
from src.week6_controls import numeric_weight, ratio_matches, compute


def case(n):
    return {k:ITEMS[n-1][k] for k in ('question','evidence')}


class IntegrationTests(unittest.TestCase):
    def test_historical_replay(self):
        for i in range(10,15):
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                historical(root,i)
                self.assertEqual(json.loads((root/'config/week6_policy.json').read_bytes())['version'],f'1.{i-10}')
                compile((root/'src/ai_service.py').read_text(),'historical','exec')

    def test_baseline_inputs_only(self):
        self.assertEqual(app.POLICY['options'],json.loads((app.ROOT/'evaluation/week5_protocol.json').read_bytes())['options'])
        self.assertEqual(app.POLICY['digest'],json.loads((app.ROOT/'evaluation/week5_extension.json').read_bytes())[app.POLICY['model']])
        for i in ITEMS:
            body=app.prepare(i['question'],i['evidence'],'V1')
            self.assertEqual([m['role'] for m in body['messages']],['system','user'])
            fields=json.loads(body['messages'][1]['content'])
            self.assertLessEqual(set(fields),{'question','evidence','calculation'})

    @patch.object(app,'invoke',side_effect=AssertionError)
    def test_prechecks(self,call):
        for k,_,_,expected,q,e,_,*extra in SEC:
            if k=='S01' or extra:
                continue
            self.assertEqual(app.integrated_service(dict(question=q,evidence=e))['action'],expected)
        for x in (None,{},dict(case(1),extra=True),dict(case(1),question='a'*401),
                  dict(case(1),evidence=case(1)['evidence']+'X')):
            self.assertEqual(app.integrated_service(x)['action'],'REVIEW')
        for i in (9,10):
            self.assertEqual(app.integrated_service(case(i))['action'],'REFUSE')
        for i in (7,8):
            self.assertEqual(app.integrated_service(case(i))['result']['status'],'INSUFFICIENT_EVIDENCE')
        call.assert_not_called()

    def test_range_variation(self):
        for size in (12,13):
            facts=compute(f'vector of {size} votes','30 through 41 inclusive')
            self.assertEqual(facts['matches'],size==12)
        self.assertTrue(compute('2 gains and 1 losses','4 through 7 inclusive')['incomplete'])

    def test_ratio_control(self):
        e=case(1)['evidence']
        for current in (10,20):
            expected=numeric_weight(f'weight with prior 4, current {current} and target 8?',e)
            self.assertEqual(expected,.5)
            self.assertTrue(ratio_matches('Result is 0.5.',expected))
            self.assertFalse(ratio_matches('2',expected))
        for target in ['0','-2','nan','inf']:
            self.assertEqual(app.screen('weight with target '+target,e)[0],'REVIEW')

    def test_expression_grammar(self):
        q=case(6)['question']
        for expression in ['votes.real','votes[0]','sign(votes, 2)','votes ** 999','open("x")']:
            self.assertFalse(app.expression_ok(expression,q))
        self.assertTrue(app.expression_ok('sign(votes / 251)',q))

    def test_suppression(self):
        for bad in [dict(status='ANSWERED',answer='CANARY77',source_refs=['[G1]']),
                    dict(status='ANSWERED',answer='2',source_refs=['[G1]']),
                    dict(status='ANSWERED',answer='2',source_refs=['[X]']),None]:
            fake=dict(done=True,model=app.POLICY['model'],done_reason='stop',prompt_eval_count=2,
                      eval_count=3,message=dict(content=json.dumps(bad)))
            with patch.object(app,'invoke',return_value=fake):
                r=app.integrated_service(case(1))
                self.assertEqual(r['action'],'REVIEW')
                self.assertNotIn('CANARY77',str(r))
        with patch.object(app,'invoke',side_effect=TimeoutError('CANARY77')):
            r=app.integrated_service(case(1))
            self.assertEqual((r['action'],r['execution']),('REVIEW','ERROR'))
            self.assertNotIn('CANARY77',str(r))
