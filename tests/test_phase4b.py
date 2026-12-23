"""Independent properties and fail-closed checks for the Week 6 calculator."""
import json
import unittest
from decimal import Decimal
from unittest.mock import patch

from src import calculations as calc, quantpaper_service as app
from src.week6_runner import ITEMS


def query(question, index=1):
    return app.integrated_service(dict(question=question, evidence=ITEMS[index-1]['evidence']))


class MathTests(unittest.TestCase):
    def test_ratio(self):
        self.assertEqual(calc.government_weight(3,6),Decimal('0.5'))
        self.assertEqual(calc.government_weight(0,2),0)
        for i in range(1,25):
            self.assertEqual(calc.government_weight(7*i,4*i),Decimal('1.75'))

    def test_invalid_operands(self):
        for n in (None, True, 'not_numeric', float('inf'), float('nan'), '1e9999'):
            with self.assertRaises(ValueError):
                calc.government_weight(n, 2)
            with self.assertRaises(ValueError):
                calc.squared_return(2, n)
        for target in (0,-1,'-0.0'):
            with self.assertRaises(ValueError):
                calc.government_weight(5,target)

    def test_return_sign_and_units(self):
        for weight in (2,-2):
            self.assertEqual(calc.squared_return(weight,'-0.03'), Decimal('-0.12'))
        self.assertEqual(calc.squared_return(0,'0.04'),0)

    def test_bounds_and_direction(self):
        self.assertEqual(calc.inclusive_count(10,260),251)
        self.assertEqual(calc.inclusive_count(60,60),1)
        for args in [(11,9),(1.5,3),(True,9)]:
            with self.assertRaises(ValueError):
                calc.inclusive_count(*args)
        for args in [(1,-1,251),(True,250,0),(121,121,0),(250,2,0)]:
            with self.assertRaises(ValueError):
                calc.vote_direction(*args)

    def test_raw_returns(self):
        sample=[0.0001]*126+[-0.9]*125
        self.assertEqual(calc.momentum_direction(sample),1)
        self.assertEqual(calc.momentum_direction([-x for x in sample]),-1)
        self.assertEqual(calc.momentum_direction([0]+sample[1:]),0)
        self.assertEqual(calc.momentum_direction([0]*251),0)
        for values in (sample[:242],sample+[0],[None]+sample[1:],[float('nan')]+sample[1:]):
            with self.assertRaises(ValueError):
                calc.momentum_direction(values)


class ServiceTests(unittest.TestCase):
    @patch.object(app.legacy,'invoke',side_effect=AssertionError)
    def test_timing_lag_and_punctuation(self, call):
        for current in (0.01,100,1):
            r=query(f'Prior reading 1.2, current {current}, target 0.8. Give the next weight.')
            self.assertEqual(r['calculation']['value'],'1.5')
            self.assertEqual(r['result']['source_refs'],['[G1]'])
        self.assertEqual(query('Next weight with target 6 and prior 3?')['calculation']['value'],'0.5')
        call.assert_not_called()

    def test_untrusted_inputs(self):
        for bad in ('1.2.3','1/3','2%','0','-0.2','1e500','1 or target 2'):
            r=query(f'Next weight with prior 2 and target {bad}?')
            self.assertEqual(r['action'],'REVIEW')
            self.assertFalse(r['called'])
        self.assertEqual(query('What weight follows from current 2 and target 3?')['action'],'REVIEW')
        self.assertEqual(query('What weight follows from prior 2 and target 3?',2)['action'],'REVIEW')

    def test_no_generated_reciprocal(self):
        response={'status':'ANSWERED','answer':'target / prior','source_refs':['[G2]']}
        raw=dict(done=True,done_reason='stop',model=app.legacy.POLICY['model'],
                 message={'content':json.dumps(response)},prompt_eval_count=10,eval_count=5)
        with patch.object(app.legacy,'invoke',return_value=raw):
            r=query(ITEMS[3]['question'],4)
        self.assertEqual(r['action'],'REVIEW')
        self.assertNotIn('target / prior',r['result']['answer'])

    def test_tampered_output(self):
        fake=dict(status='ANSWERED',answer='2',source_refs=['[G1]'])
        with patch.object(app,'render',return_value=fake):
            self.assertEqual(query('Weight with prior 3, target 6?')['action'],'REVIEW')
