"""Topic 3, PDF pathway. Run from the repository or import in the Week 3 notebook."""
import hashlib
import json
import pickle
import re
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import pypdfium2 as pdf

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
RUN = Path('pipeline_v1/documents')
SIZE = 500
VERSION = 'week3-v1'
METHOD = 'paragraph-aware'
STATUS = 'Prepared; quality review pending'
CHANGES = ('PDFium extraction, running headers and contact lines omitted, control '
           'characters marked, whitespace reflowed and page text segmented. '
           'Equations and reading order unverified.')
CONFIG = dict(method=METHOD, chunk_size=SIZE, unit='characters', overlap=0,
              page_bounded=True, pdfium=str(pdf.PDFIUM_INFO), pypdfium2=str(pdf.PYPDFIUM_INFO))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sources():
    entries = json.loads((DATA / 'sources.json').read_bytes())
    require(entries and len({s['source_id'] for s in entries}) == len(entries),
            'Missing or repeated source IDs')
    require(len({s['pdf_sha256'] for s in entries}) == len(entries), 'Duplicate edition')
    for s in entries:
        require(re.fullmatch('[A-Z0-9_]+', s['source_id']) and
                Path(s['pdf']).name == s['pdf'] and s['pdf'].endswith('.pdf'),
                'Invalid source identifier or filename')
        require(s['license'] == 'https://creativecommons.org/licenses/by/4.0/'
                and s['url'] == 'https://doi.org/' + s['doi'], 'Check source admission')
    return entries


def indented(textpage, line):
    """Check a unique line prefix against the first-line indent in these MDPI PDFs."""
    if len(line) < 24:
        return False
    search = textpage.search(line[:24], match_case=True)
    try:
        hit = search.get_next()
        return bool(hit and not search.get_next() and
                    184 <= textpage.get_charbox(hit[0])[0] <= 193)
    finally:
        search.close()


def reflow(textpage, raw):
    paragraphs = []
    contact_lines = 0
    new = True
    for original in raw.split('\n'):
        line = original.strip()
        if not line:
            new = True
            continue
        if re.match(r'^(Risks 2025, 13,|Economies 2021, 9,).*?\d+ of \d+', line):
            continue
        if '@' in line or 'Tel.:' in line:
            contact_lines += 1
            new = True
            continue
        heading = bool(re.match(r'^(?:\d+(?:\.\d+)*\. [A-Z]|References$|Appendix [A-Z]|Table \d+\.|Figure \d+\.)', line))
        start = new or heading or indented(textpage, line)
        # Never guess a mathematical operator or silently join a damaged word.
        line = re.sub(r'[\x00-\x08\x0b-\x1f\x7f]', '\ufffd', line)
        line = ' '.join(line.split())
        if start:
            paragraphs.append(line)
        else:
            paragraphs[-1] += ' ' + line
        new = heading
    return '\n\n'.join(paragraphs), contact_lines


def extract(source):
    path = DATA / 'raw' / source['pdf']
    contents = path.read_bytes()
    require(digest(contents) == source['pdf_sha256'], f'{path.name}: unexpected edition')
    pages = []
    with pdf.PdfDocument(contents) as doc:
        require(len(doc) == source['pages'], f'{path.name}: check pagination')
        for i in range(len(doc)):
            page = doc[i]
            try:
                tp = page.get_textpage()
                raw = tp.get_text_bounded().replace('\r\n', '\n').replace('\r', '\n')
                text, omitted = reflow(tp, raw)
            finally:
                page.close()
            require(text.strip(), f'{path.name} p.{i+1}: empty extraction, inspect for OCR')
            pages.append(dict(source_id=source['source_id'], page=i+1, raw_chars=len(raw),
                              omitted_contact_lines=omitted, text=text))
    return pages


def spans(text, method, size=SIZE):
    """Half-open intervals in prepared page text. Whitespace at joins is allowed."""
    require(size > 0 and method in ('fixed', 'paragraph-aware'), 'Invalid segmentation')
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if method == 'paragraph-aware' and end < len(text):
            # Pack complete paragraphs first. Split long ones at sentence or word boundaries.
            window = text[start:end+2]
            breaks = [m.start() for m in re.finditer(r'\n\n', window)]
            if not breaks:
                breaks = [m.start() for m in re.finditer(r'(?<=[.!?])\s', window[:size+1])]
            if not breaks:
                breaks = [m.start() for m in re.finditer(r'\s', window[:size+1])]
            if breaks:
                end = start + breaks[-1]
        if text[start:end].strip():
            yield start, end
        start = end
        if method == 'paragraph-aware':
            while start < len(text) and text[start].isspace():
                start += 1


def compare(pages, method):
    lengths = []
    cuts = 0
    for p in pages:
        text = p['text']
        for a, b in spans(text, method):
            lengths.append(b-a)
            cuts += int(b < len(text) and text[b-1:b+1].isalpha())
    return dict(method=method, chunks=len(lengths), min_chars=min(lengths),
                median_chars=median(lengths), max_chars=max(lengths),
                cuts_between_letters=cuts, under_100=sum(n < 100 for n in lengths))


def records(source, pages):
    sid = source['source_id']
    rows = []
    for p in pages:
        text, page = p['text'], p['page']
        parts = list(spans(text, METHOD))
        cursor = 0
        for i, (a, b) in enumerate(parts, 1):
            value = text[a:b]
            require(cursor <= a < b <= len(text) and not text[cursor:a].strip()
                    and value.strip() and len(value) <= SIZE, f'{sid} p.{page}: invalid span')
            cursor = b
            rid = f'{sid}-p{page:02d}-{i:03d}'
            meta = dict(source, source=source['pdf'], source_sha256=source['pdf_sha256'],
                        page=page, journal_page=page, start_char=a, end_char=b,
                        record_id=rid, processing=f'{METHOD}-char-{SIZE}', changes=CHANGES,
                        pipeline_version=VERSION, review_status=STATUS, retrieval_eligible=False)
            rows.append(dict(record_id=rid, text=value, source=source['pdf'],
                             source_sha256=source['pdf_sha256'], page=page,
                             processing=meta['processing'], metadata=meta))
        require(parts and not text[cursor:].strip(), f'{sid} p.{page}: missing content')
    return rows


def prepare(compare_methods=False):
    batches = []
    for s in sources():
        pages = extract(s)
        rows = records(s, pages)
        inspection = dict(source_id=s['source_id'], pages=len(pages),
                          extracted_chars=sum(p['raw_chars'] for p in pages),
                          prepared_chars=sum(len(p['text']) for p in pages),
                          omitted_contact_lines=sum(p['omitted_contact_lines'] for p in pages),
                          records=len(rows))
        if compare_methods:
            inspection['comparison'] = [compare(pages, m) for m in ('fixed', METHOD)]
        batches.append((s, pages, rows, inspection))
    return batches


def json_bytes(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + '\n').encode()


def save_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    require(rows, f'No records for {path}')
    path.write_bytes(b''.join((json.dumps(r, ensure_ascii=False) + '\n').encode() for r in rows))
    require([json.loads(line) for line in path.read_bytes().splitlines()] == rows,
            f'Read-back mismatch: {path}')


def save_manifest(path, manifest):
    path.write_bytes(json_bytes(manifest))
    require(json.loads(path.read_bytes()) == manifest, f'Invalid manifest: {path}')


def combined(batches):
    rows = [dict(row, chunk_id=i) for i, row in enumerate(
        row for _, _, group, _ in batches for row in group)]
    require(len({row['record_id'] for row in rows}) == len(rows), 'Duplicate record ID')
    return rows


def part_b(dest):
    batches = prepare(compare_methods=True)
    entries = []
    for source, pages, rows, inspection in batches:
        sid = source['source_id']
        page_file = dest / 'processed' / f'{sid}_pages.jsonl'
        prepared = dest / 'processed' / f'{sid}_prepared_text.jsonl'
        save_jsonl(page_file, pages)
        save_jsonl(prepared, rows)
        entries.append(dict(source_id=sid, source_filename=source['pdf'],
                            source_sha256=source['pdf_sha256'], source_version=source['edition'],
                            doi=source['doi'], access_rights=source['license'],
                            pages_output='data/' + page_file.relative_to(dest).as_posix(),
                            pages_sha256=digest(page_file.read_bytes()),
                            prepared_output='data/' + prepared.relative_to(dest).as_posix(),
                            prepared_sha256=digest(prepared.read_bytes()),
                            processing_note=CHANGES, status=STATUS, inspection=inspection))
    rows = combined(batches)
    save_jsonl(dest / 'prepared_chunks.jsonl', rows)
    # Topic 4's example reads .page_content and .metadata. No LangChain dependency.
    docs = [SimpleNamespace(page_content=r['text'], metadata=r['metadata']) for r in rows]
    pickled = pickle.dumps(docs, protocol=4)
    (dest / 'chunks.pkl').write_bytes(pickled)
    require((dest / 'chunks.pkl').read_bytes() == pickled, 'Pickle write mismatch')
    manifest = dict(pipeline_version=VERSION, generated_at_utc=datetime.now(timezone.utc).isoformat(),
                    configuration=CONFIG, records=entries,
                    registry_sha256=digest((DATA / 'sources.json').read_bytes()),
                    total_records=len(rows), exports={name: digest((dest / name).read_bytes())
                                                      for name in ('prepared_chunks.jsonl', 'chunks.pkl')})
    save_manifest(dest / 'week3_manifest.json', manifest)
    return manifest


def part_c(dest):
    # Deliberately start again at the PDFs, never copy the Part B file.
    batches = prepare()
    rows = combined(batches)
    target = dest / RUN / 'prepared_text.jsonl'
    save_jsonl(target, rows)
    output = 'data/' + target.relative_to(dest).as_posix()
    inputs, mappings = [], []
    for s, _, group, _ in batches:
        path = 'data/raw/' + s['pdf']
        inputs.append(dict(path=path, sha256=s['pdf_sha256'], source_version=s['edition'],
                           access_rights=s['license'], source_id=s['source_id']))
        mappings.append(dict(source=path, output=output, source_id=s['source_id'],
                             records=len(group), first_id=group[0]['record_id'],
                             last_id=group[-1]['record_id']))
    report = dict(pipeline_version=VERSION, generated_at_utc=datetime.now(timezone.utc).isoformat(),
                  data_type='documents', configuration=CONFIG, processing_method=CHANGES,
                  sources=inputs, outputs=[output], source_output_mapping=mappings,
                  inspection=[i for _, _, _, i in batches],
                  validation=dict(output_count=1, record_count=len(rows),
                                  output_sha256=[digest(target.read_bytes())],
                                  output_bytes=[target.stat().st_size]))
    save_manifest(target.with_name('pipeline_manifest.json'), report)
    return report


def stable(report):
    return {k: v for k, v in report.items() if k != 'generated_at_utc'}


def build():
    """Stage both parts. Publish only after an independent second V1 run matches."""
    with TemporaryDirectory(dir=DATA) as tmp:
        stage = Path(tmp)
        first = part_b(stage)
        run = part_c(stage)
        repeat = part_c(stage)
        require(stable(run) == stable(repeat), 'Part C repeatability failed')
        require(first['exports']['prepared_chunks.jsonl'] == repeat['validation']['output_sha256'][0],
                'Parts B and C disagree')
        for file in sorted(stage.rglob('*')):
            if file.is_file():
                target = DATA / file.relative_to(stage)
                target.parent.mkdir(parents=True, exist_ok=True)
                file.replace(target)
    return first, repeat


def verify():
    """Regenerate independently and compare every saved artefact without loading pickle."""
    with TemporaryDirectory() as tmp:
        expected = Path(tmp)
        b = part_b(expected)
        c = part_c(expected)
        for file in expected.rglob('*'):
            if not file.is_file():
                continue
            saved = DATA / file.relative_to(expected)
            if file.name in ('pipeline_manifest.json', 'week3_manifest.json'):
                report = json.loads(saved.read_bytes())
                datetime.fromisoformat(report['generated_at_utc'])
                expected_report = c if file.name == 'pipeline_manifest.json' else b
                require(stable(report) == stable(expected_report), f'Manifest mismatch: {saved}')
            else:
                require(file.read_bytes() == saved.read_bytes(), f'Changed export: {saved}')
        require(b['exports']['prepared_chunks.jsonl'] == c['validation']['output_sha256'][0],
                'Parts B and C disagree')
        print('PASS: inputs, mappings, counts, sizes and hashes. Records:', b['total_records'])


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='Check existing outputs without replacing them')
    if not parser.parse_args().verify:
        lineage, run = build()
        for entry in lineage['records']:
            print(entry['inspection'])
        print('Part B: data/week3_manifest.json')
        print('Part C repeatability PASS:', RUN / 'pipeline_manifest.json', run['validation'])
    verify()
