"""Exercise the real frozen inputs and the Topic 4 decision boundaries."""
import copy
import json
from unittest.mock import patch
from pathlib import Path
import tempfile
import unittest

import pandera.pandas as pa
from src import week4_quality as q


class Week4Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.notes = q.load()
        cls.clean, cls.df, cls.issues, cls.pairs = q.review(cls.rows, cls.notes)
        cls.by_id = {r['record_id']: r for r in cls.clean}

    def test_handoff_and_schema_fail_closed(self):
        bad = copy.deepcopy(self.rows[:2])
        bad[0]['text'] = ''
        bad[1]['source'] = ''
        with self.assertRaises(pa.errors.SchemaErrors):
            q.profile(bad)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'altered.pkl'
            path.write_bytes(b'invalid')
            with self.assertRaisesRegex(ValueError, 'pickle diverges'):
                q.check_pair(q.DATA/'prepared_chunks.jsonl', path, q.INPUT_HASH, 'unexpected')

    def test_exact_dedup_and_provenance(self):
        self.assertEqual((self.pairs.match == 'exact').sum(), 6)
        self.assertEqual(q.fingerprint('A  B'), q.fingerprint(' A\nB '))
        self.assertIn('ATS-p07-008', self.by_id['ATS-p07-003']['metadata']['duplicate_ids'])
        self.assertIn('policy-related', self.by_id['GOV-p05-001']['text'])
        self.assertIn('GOV-p05-002', self.by_id['GOV-p05-001']['metadata']['duplicate_ids'])
        self.assertNotIn('GOV-p05-002', self.by_id)
        self.assertEqual(len(self.df), 324)
        self.assertEqual(len(self.clean), 188)
        self.assertEqual(set(self.df[self.df.in_clean].record_id), set(self.by_id))

    def test_source_offsets_and_context(self):
        for row in self.clean:
            m = row['metadata']
            old = self.rows[m['original_chunk_id']]
            self.assertEqual(old['record_id'], row['record_id'])
            self.assertEqual(q.w3.digest(old['text'].encode()), m['original_text_sha256'])
            self.assertEqual(m['original_offsets'], [old['metadata'][k] for k in ('start_char','end_char')])
            self.assertEqual(m['quality_action']=='repair', row['text']!=old['text'])
        self.assertIn('ATS-p04-001', self.by_id['ATS-p03-012']['metadata']['required_context_ids'])
        self.assertNotIn('GOV-p11-007', self.by_id)
        self.assertNotIn('ATS-p15-001', self.by_id)
        self.assertIn('GOV-p12-007', self.by_id['GOV-p12-008']['metadata']['required_context_ids'])
        bad = copy.deepcopy(self.clean)
        next(r for r in bad if r['record_id']=='ATS-p05-002')['metadata']['required_context_ids'] = []
        with self.assertRaisesRegex(ValueError, 'missing required context'):
            q.validate_clean(bad)

    def test_math_and_ambiguity(self):
        self.assertIn('GOV[t-1] / GOV_target', self.by_id['GOV-p10-006']['text'])
        self.assertIn('target_vol / realized_vol[t]', self.by_id['GOV-p09-001']['text'])
        self.assertIn('10 through 260', self.by_id['ATS-p05-002']['text'])
        self.assertIn('242', self.by_id['ATS-p05-007']['text'])
        self.assertIn('60-day', self.by_id['ATS-p05-003']['text'])
        for rid in q.HORIZON:
            self.assertTrue(self.by_id[rid]['metadata']['requires_horizon_clarification'])
        self.assertFalse(any(q.DAMAGE.search(r['text']) for r in self.clean))
        self.assertFalse(any(r['metadata']['code_generation_eligible'] for r in self.clean))

    def test_fresh_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = q.write(Path(tmp), self.clean, self.df, self.issues, self.pairs)
            self.assertEqual(sum(report['actions'].values()), 324)
            self.assertEqual(report['retained'], 188)
            for name, sha in report['files'].items():
                self.assertEqual(sha, q.w3.digest((Path(tmp)/name).read_bytes()))

    def test_quarantine_review(self):
        ledger = self.df.attrs['reassessment']
        self.assertEqual(len({r['record_id'] for r in ledger}), 71)
        self.assertEqual(q.Counter(r['decision'] for r in ledger),
                         {'repair':34, 'exclude':35, 'link':2})
        mismatches = [r for r in ledger if not r['alphanumeric_match']]
        self.assertEqual(len(mismatches), 6)
        self.assertTrue(all(r['record_id'] not in self.by_id for r in mismatches))
        bad = dict(next(r for r in self.rows if r['record_id']=='GOV-p05-001'))
        bad['text'] = bad['text'].replace('policy�related', 'pol�icyrelated')
        with self.assertRaisesRegex(ValueError, 'unconfirmed line wrap'):
            q.rem.inspect(bad)

    def test_repeat_review(self):
        self.assertEqual(q.duplicates(self.clean), ({}, []))
        self.assertEqual(len(q.rem.RESOLVED), 4)
        for a,b in q.rem.RESOLVED:
            self.assertTrue(a in self.by_id or b in self.by_id)
        extra = self.pairs[self.pairs.match=='after_repair']
        self.assertEqual(list(extra.second_id), ['ATS-p12-008'])
        self.assertNotIn('ATS-p12-008', self.by_id)

    def test_method_support(self):
        groups = q.rem.method_evidence(self.clean)
        self.assertEqual({k:len(v['checks']) for k,v in groups.items()}, {'GOV':7,'ATS':5})
        self.assertEqual({c['note'] for g in groups.values() for c in g['checks']}, set(q.LINKS))
        for group in groups.values():
            ids = {r['record_id'] for r in group['evidence']}
            for rid in ids:
                self.assertTrue(set(self.by_id[rid]['metadata']['required_context_ids']) <= ids)
        altered = copy.deepcopy(self.by_id)
        altered['GOV-p10-006']['text'] = 'w[t+1] = GOV_target / GOV[t-1]'
        with self.assertRaisesRegex(ValueError, 'lost method support'):
            q.rem.method_evidence(altered.values())

    def test_publication_alert(self):
        snapshot = json.loads(q.rem.PUBLICATIONS.read_bytes())
        snapshot['sources']['GOV']['is_retracted'] = True
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'snapshot.json'
            path.write_text(json.dumps(snapshot))
            with patch.object(q.rem, 'PUBLICATIONS', path):
                with self.assertRaisesRegex(ValueError, 'publication change'):
                    q.rem.publication_checks(q.w3.sources())
