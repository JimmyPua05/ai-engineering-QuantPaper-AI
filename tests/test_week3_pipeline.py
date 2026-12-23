"""Topic 3 contracts. All test builds and corruptions stay in temporary folders."""
import json
import pickle
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src import week3_pipeline as w


class Week3Tests(unittest.TestCase):
    def test_paragraph_and_fallback(self):
        text = 'One two\n\nThree four five six'
        chunks = [text[a:b] for a, b in w.spans(text, w.METHOD, 12)]
        self.assertEqual(chunks, ['One two', 'Three four', 'five six'])
        for method in ('fixed', w.METHOD):
            self.assertEqual(list(w.spans('abcdefgh', method, 3)), [(0, 3), (3, 6), (6, 8)])
            with self.assertRaises(ValueError):
                list(w.spans(text, method, 0))

    def test_edition_and_page_checks(self):
        source = w.sources()[0]
        with self.assertRaisesRegex(ValueError, 'unexpected edition'):
            w.extract(dict(source, pdf_sha256='bad'))
        with self.assertRaisesRegex(ValueError, 'pagination'):
            w.extract(dict(source, pages=999))
        with patch.object(w, 'reflow', return_value=('', 0)):
            with self.assertRaisesRegex(ValueError, 'empty extraction'):
                w.extract(source)

    def test_fresh_build_and_tampering(self):
        with TemporaryDirectory() as tmp:
            data = Path(tmp)
            shutil.copytree(w.DATA / 'raw', data / 'raw')
            shutil.copy(w.DATA / 'sources.json', data)
            with patch.object(w, 'DATA', data):
                lineage, report = w.build()
                handoff = (data / 'prepared_chunks.jsonl').read_bytes()
                self.assertEqual(handoff, (data / w.RUN / 'prepared_text.jsonl').read_bytes())
                rows = [json.loads(line) for line in handoff.splitlines()]
                # Only load the pickle just generated here, never a supplied file.
                docs = pickle.loads((data / 'chunks.pkl').read_bytes())
                self.assertEqual(len(rows), len(docs))
                self.assertEqual(len(rows), lineage['total_records'])
                self.assertEqual(len(rows), report['validation']['record_count'])
                self.assertEqual([r['chunk_id'] for r in rows], list(range(len(rows))))
                self.assertEqual({(s['source_id'], n) for s in w.sources()
                                  for n in range(1, s['pages'] + 1)},
                                 {(r['metadata']['source_id'], r['page']) for r in rows})
                for row, doc in zip(rows, docs):
                    self.assertEqual(doc.page_content, row['text'])
                    self.assertEqual(doc.metadata, row['metadata'])
                    self.assertFalse(doc.metadata['retrieval_eligible'])
                    self.assertNotIn('@', doc.page_content)
                self.assertFalse(list(data.rglob('*_clean.*')))
                (data / 'prepared_chunks.jsonl').write_bytes(b'bad')
                with self.assertRaisesRegex(ValueError, 'Changed export'):
                    w.verify()
