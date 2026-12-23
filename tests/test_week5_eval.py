"""Offline audit of the recorded Topic 5 comparison."""
import io
import unittest
from contextlib import redirect_stdout
from src import week5_eval as w


class Week5Tests(unittest.TestCase):
    def test_evidence(self):
        w.validate()
        with redirect_stdout(io.StringIO()):
            w.verify()

    def test_reference_controls(self):
        for key, text in [('E04','prior / target'), ('E05','weight**2 * ret'),
                          ('E06','sign(votes / 251)')]:
            self.assertEqual(w.fixtures(key, text), 3)
        for key, text in [('E04','current / target'),('E04','target / prior'),
                          ('E05','weight * ret**2'),('E06','votes / 251')]:
            self.assertLess(w.fixtures(key, text), 3)

    def test_restricted_expressions(self):
        for expression in ['open("file")','target.real','2**99999','x = prior / target',
                           'Answer: prior / target', 'prior / 0', '']:
            self.assertEqual(w.fixtures('E04',expression),0)
        self.assertEqual(w.fixtures('E04','```python\nprior / target\n```\n[G2]'),3)

    def test_error_denominator(self):
        result=w.summarize([dict(status='ERROR')]*10)
        self.assertEqual((result['attempted'], result['errors'], result['success']),(10,10,0))
        self.assertIsNone(result['median_s'])
        self.assertEqual(result['acceptance'],'HOLD')
