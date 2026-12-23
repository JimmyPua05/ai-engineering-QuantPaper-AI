"""QuantPaper AI. Build reviewed method records, then audit the saved files."""
import csv
import hashlib
import json
import pickle
import re
from pathlib import Path

import pypdfium2 as pdf

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'notebooks/week3_project/data'
DOCS = ROOT / 'docs'
SOURCES = {'GOV': '10.3390/risks13030055', 'ATS': '10.3390/economies9020086'}
LICENSE = 'https://creativecommons.org/licenses/by/4.0/'


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def dump(rows):
    return ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows).encode()


def read_pages(source):
    path = DATA / 'raw' / source['pdf']
    if path.parent != DATA / 'raw' or sha(path) != source['pdf_sha256']:
        raise ValueError('Unexpected PDF edition. Review page references before updating hashes.')
    with pdf.PdfDocument(path.read_bytes()) as doc:
        return [' '.join(page.get_textpage().get_text_bounded().split()) for page in doc]


def inputs():
    rows, manifest = [], []
    for sid, doi in SOURCES.items():
        file = DATA / 'raw' / (sid + '.json')
        source = json.loads(file.read_bytes())
        if (source['source_id'], source['doi'], source['license']) != (sid, doi, LICENSE):
            raise ValueError(f'Wrong source or licence for {sid}')
        notes = source.pop('notes')
        pages = read_pages(source)
        if len(pages) != 16:
            raise ValueError(f'Unexpected pagination in {sid}')
        source['pdf_pages'] = len(pages)
        meta = dict(source, source=file.name, source_sha256=sha(file))
        block = []
        for i, (page, locator, text, pdf_page, anchor) in enumerate(notes, 1):
            if page != pdf_page or not 1 <= pdf_page <= len(pages) or anchor not in pages[pdf_page - 1]:
                raise ValueError(f'Check evidence for {sid}-{i:02} at PDF page {pdf_page}')
            entry = dict(meta, page=pdf_page, journal_page=page, locator=locator, record_id=f'{sid}-{i:02}',
                         processing='reviewed-method-summary-v3')
            block.append(dict(chunk_id=len(rows), metadata=entry, text=' '.join(text.split())))
            rows.append(block[-1])
        manifest.append(dict(meta, records=len(block), prepared_output=f'processed/{sid}.jsonl',
                             prepared_sha256=hashlib.sha256(dump(block)).hexdigest()))
    return rows, manifest


def build():
    rows, manifest = inputs()
    (DATA / 'processed').mkdir(exist_ok=True)
    for source in manifest:
        subset = [r for r in rows if r['metadata']['source_id'] == source['source_id']]
        (DATA / source['prepared_output']).write_bytes(dump(subset))
    for suffix in ('', '_clean'):
        (DATA / f'prepared_chunks{suffix}.jsonl').write_bytes(dump(rows))
        (DATA / f'chunks{suffix}.pkl').write_bytes(pickle.dumps(rows, protocol=4))
    info = dict(pipeline_version='ccby-v4', records=manifest, exports={
        name: sha(DATA / name) for name in
        ('chunks.pkl', 'chunks_clean.pkl', 'prepared_chunks.jsonl', 'prepared_chunks_clean.jsonl')
    })
    (DATA / 'week3_manifest.json').write_bytes((json.dumps(info, indent=2, ensure_ascii=False)+'\n').encode('utf8'))
    return len(rows)


def audit():
    rows, manifest = inputs()
    errors, duplicates, seen = [], [], {}
    info = json.loads((DATA / 'week3_manifest.json').read_bytes())
    if info.get('pipeline_version') != 'ccby-v4' or info.get('records') != manifest:
        errors.append(('manifest', 'source mismatch'))
    expected = ['chunks.pkl','chunks_clean.pkl','prepared_chunks.jsonl','prepared_chunks_clean.jsonl']
    if info.get('exports') != {name: sha(DATA / name) for name in expected}:
        errors.append(('manifest', 'export checksum mismatch'))
    for s in manifest:
        if sha(DATA / s['prepared_output']) != s['prepared_sha256']:
            errors.append((s['source_id'], 'derived file mismatch'))
    for suffix in ('', '_clean'):
        if (DATA / f'prepared_chunks{suffix}.jsonl').read_bytes() != dump(rows):
            errors.append(('jsonl'+suffix, 'export mismatch'))
        # Compare deterministic bytes without unpickling repository data.
        if (DATA / f'chunks{suffix}.pkl').read_bytes() != pickle.dumps(rows, protocol=4):
            errors.append(('pickle'+suffix, 'export mismatch'))
    for r in rows:
        m, t = r['metadata'], r['text']
        rid = m['record_id']
        if type(m['page']) is not int or not 1 <= m['journal_page'] <= 16 or not m['locator']:
            errors.append((rid, 'locator'))
        if len(t) < 100 or re.search(r'[\x00-\x1f\ufffd\ue000-\uf8ff]|\[glyph-|@\w', t):
            errors.append((rid, 'text or contact review'))
        if t in seen:
            duplicates.append((rid, seen[t]))
        seen[t] = rid
    for file, header, data in [('validation_failures', ['record_id','rule'],errors),
                                ('duplicate_review',['record_id','duplicate_of'],duplicates)]:
        with (DOCS / f'legacy_notes_{file}.csv').open('w', encoding='utf8', newline='') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(header)
            writer.writerows(data)
    if errors or duplicates or [s['records'] for s in manifest] != [5,5]:
        raise ValueError(f'HOLD. Review CSVs and coverage. {errors} {duplicates}')
    return {s['source_id']: s['records'] for s in manifest}


if __name__ == '__main__':
    print('Records built', build())
    print('Validated', audit())
