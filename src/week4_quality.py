"""Topic 4. Screen the frozen Topic 3 corpus. Never rebuild the inputs in place."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations, groupby
import io
import json
import pickle
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import pandas as pd
import pandera.pandas as pa

if __package__:
    from . import week3_pipeline as w3, week4_remediation as rem
else:
    import week3_pipeline as w3
    import week4_remediation as rem

ROOT = w3.ROOT
DATA = ROOT / 'data'
NOTES = ROOT / 'notebooks/week3_project/data/prepared_chunks.jsonl'
# Edition-specific review decisions must never migrate silently to different text.
INPUT_HASH = 'dbc47475e8140440ec853629c84b42b2324059651679db83311ba5bb9628127d'
NOTES_HASH = '2ec4a1c2d6f5c9de009b92012ac4d8fd628d5d2867a6c3045b3888da878df193'
DAMAGE = re.compile(r'[\x00-\x09\x0b-\x1f\ufffd\ue000-\uf8ff]')
MATH = re.compile(r'[=∑σ]|β\d|\bGOV2strategy')
CONTACT = re.compile(r'@|\b(?:Tel\.|Correspondence):', re.I)

# Published page checks and exceptions are documented in docs/week4_repair_review.md.
LINKS = {
    'GOV-01': ['GOV-p08-010'],
    'GOV-02': ['GOV-p09-001'],
    'GOV-03': ['GOV-p10-005', 'GOV-p10-006', 'GOV-p10-007'],
    'GOV-04': ['GOV-p10-008'],
    'GOV-05': ['GOV-p12-007', 'GOV-p12-008'],
    'ATS-01': ['ATS-p05-002'],
    'ATS-02': ['ATS-p05-002'],
    'ATS-03': ['ATS-p05-007'],
    'ATS-04': ['ATS-p05-002', 'ATS-p05-003'],
    'ATS-05': ['ATS-p07-011'],
}
# Explicit replacements are marked as paraphrases and retain original offsets separately.
REPLACE = {
    'GOV-p08-010': ['GOV-01'],
    'GOV-p09-001': ['GOV-02'],
    'GOV-p10-006': ['GOV-03'],
    'GOV-p10-008': ['GOV-04'],
    'ATS-p05-002': ['ATS-01', 'ATS-02'],
    'ATS-p05-003': ['ATS-04'],
    'ATS-p05-007': ['ATS-03'],
    'ATS-p07-011': ['ATS-05'],
}
HORIZON = ['ATS-p05-002', 'ATS-p05-003', 'ATS-p05-006', 'ATS-p05-007']
CONTEXT = [
    ['GOV-p08-010', 'GOV-p09-001'],
    ['GOV-p10-005', 'GOV-p10-006', 'GOV-p10-007', 'GOV-p10-008', 'GOV-p12-007'],
    ['GOV-p12-007', 'GOV-p12-008'],
    ['ATS-p03-012', 'ATS-p04-001'],
    ['ATS-p08-002', 'ATS-p08-003'],
    ['ATS-p08-006', 'ATS-p08-007'],
    ['ATS-p09-007', 'ATS-p09-008'],
    ['ATS-p09-009', 'ATS-p10-001'],
    ['ATS-p06-011', 'ATS-p07-001'],
    *rem.JOINS,
    HORIZON,
]
# The cut text below was inspected in its original page context. No invented joins.
FRAGMENTS = {
    'GOV-p09-011': 'Repeated and truncated Figure 2 caption',
    'GOV-p12-010': 'Ends mid-word at policy-, damaged continuation on page 13',
    'GOV-p13-004': 'Caption continuation without the Figure 4 title',
    'GOV-p13-008': 'Strategy condition continues into an unresolved page 14 equation',
    'GOV-p14-011': 'Conclusion interrupted before a damaged page 15 continuation',
    'ATS-p03-001': 'Document roadmap fragment and heading',
    'ATS-p06-001': 'Opening clause lost with damaged end of page 5',
    'ATS-p08-001': 'Interleaved text around mean effect',
    'ATS-p08-004': 'Interleaved Figure 2 and Figure 3 fragments',
    'ATS-p09-001': 'Prose mixed with flattened Table 1',
    'ATS-p12-001': 'Interleaved table discussion and dangling clause',
    'ATS-p12-006': 'Partial allocation discussion without intact predecessor',
    'ATS-p13-001': 'Starts mid-list after damaged page 12 text',
}
SHORT = {
    'GOV-p06-001': 'Section heading only. Following method text is independently repaired.',
    'GOV-p08-001': 'Partial Table 3 caption. Table structure unavailable.',
    'GOV-p11-007': 'Five isolated parenthesized values lack column labels.',
    'GOV-p12-008': 'Keep only with preceding full-sample limitation.',
    'ATS-p03-012': 'Sentence continues on p.4. Require both page citations.',
    'ATS-p13-014': 'Author contribution fragment outside the method scope.',
    'ATS-p15-001': 'Appendix heading precedes excluded Table A3.',
    'ATS-p15-012': 'Bibliography continuation, not a method statement.',
}
# Repeated PDF layers, incomplete copies and caption overlaps. These are manual
# exclusions, separate from the normalized exact-hash algorithm.
OVERLAP = {
    'GOV-p09-006':'GOV-p09-001', 'GOV-p12-004':'GOV-p12-006',
    'GOV-p13-003':'GOV-p13-004', 'ATS-p07-006':'ATS-p07-001',
    'ATS-p07-007':'ATS-p07-002', 'ATS-p07-010':'ATS-p07-005',
    'ATS-p07-013':'ATS-p07-011', 'ATS-p07-012':'ATS-p07-014',
    'ATS-p08-005':'ATS-p08-003', 'ATS-p08-009':'ATS-p08-006',
    'ATS-p08-011':'ATS-p08-008', 'ATS-p10-008':'ATS-p10-006',
    'ATS-p10-009':'ATS-p11-001', 'ATS-p12-004':'ATS-p12-001',
    'ATS-p12-005':'ATS-p12-006',
}


def require(ok, reason):
    if not ok:
        raise ValueError('HOLD: ' + reason)


def read_rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


class DocumentReader(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) == ('types', 'SimpleNamespace'):
            return SimpleNamespace
        raise pickle.UnpicklingError('Unexpected object in document export')


def check_pair(json_path, pickle_path, expected, expected_pickle):
    payload = json_path.read_bytes()
    require(w3.digest(payload) == expected, 'unexpected JSONL fingerprint')
    rows = read_rows(json_path)
    docs = [SimpleNamespace(page_content=r['text'], metadata=r['metadata']) for r in rows]
    raw = pickle_path.read_bytes()
    require(w3.digest(raw) == expected_pickle, 'pickle diverges from JSONL')
    require(DocumentReader(io.BytesIO(raw)).load() == docs and len(rows) > 0, 'incomplete hand-off')
    return rows


def load():
    w3.verify()
    rows = check_pair(DATA/'prepared_chunks.jsonl', DATA/'chunks.pkl', INPUT_HASH,
                      '908a9fcb3f5f2ba8a216466a1c9320c534ac51b1a6472367588021ab042c6b11')
    require(w3.digest(NOTES.read_bytes()) == NOTES_HASH, 'reviewed notes changed')
    notes = {r['metadata']['record_id']: r for r in read_rows(NOTES)}
    require(notes.keys() == LINKS.keys(), 'missing review annotation')
    by_id = {r['record_id']: r for r in rows}
    for key, ids in LINKS.items():
        for rid in ids:
            for field in ('source_id', 'page', 'doi', 'pdf_sha256'):
                require(notes[key]['metadata'][field] == by_id[rid]['metadata'][field], key)
    return rows, notes


def out_of_scope(row):
    m = row['metadata']
    sid, page = m['source_id'], row['page']
    n = int(row['record_id'].split('-')[-1])
    if sid == 'GOV':
        return ((page == 1 and n <= 2) or (page == 4 and n <= 7)
                or (page == 6 and n >= 5) or (page == 8 and n <= 8)
                or page == 11 or (page == 15 and n >= 3) or page == 16)
    return ((page == 1 and n <= 3) or (page == 11 and n == 3)
            or (page == 13 and n >= 13) or page >= 14)


def profile(rows):
    entries = []
    for r in rows:
        m, t = r['metadata'], r['text']
        entries.append(dict(chunk_id=r['chunk_id'], record_id=r['record_id'],
                            source=r['source'], page=r['page'], char_count=len(t.strip()),
                            missing_text=not t.strip(), missing_source=not r['source'].strip(),
                            invalid_locator=not (r['page'] == m['journal_page'] == m['page']
                                                 and 1 <= r['page'] <= m['pages']
                                                 and r['record_id'] == m['record_id']
                                                 and m['source'] == r['source']),
                            corrupted=bool(DAMAGE.search(t)), noisy=bool(re.search(r'\n{4,}| {4,}', t)),
                            contact=bool(CONTACT.search(t)), short=len(t.strip()) < 100,
                            math_layout=bool(MATH.search(t)), excluded_section=out_of_scope(r),
                            footer='https://doi.org/' in t and r['page'] == 1,
                            fragment=r['record_id'] in FRAGMENTS,
                            conflict=r['record_id'] in ('ATS-p05-002','ATS-p05-006','ATS-p05-007')))
    df = pd.DataFrame(entries)
    schema = pa.DataFrameSchema({
        'chunk_id': pa.Column(int, pa.Check.ge(0), unique=True),
        'record_id': pa.Column(str, pa.Check.str_matches(r'^(GOV|ATS)-p\d{2}-\d{3}$'), unique=True),
        'source': pa.Column(str, pa.Check.str_length(min_value=1)),
        'page': pa.Column(int, pa.Check.ge(1)),
        'char_count': pa.Column(int, pa.Check.in_range(1, 500)),
        **{name: pa.Column(bool, pa.Check.eq(False)) for name in
           ('missing_text', 'missing_source', 'invalid_locator', 'contact')}
    })
    schema.validate(df, lazy=True)
    return df


def fingerprint(text):
    return w3.digest(' '.join(text.split()).encode())


def duplicates(rows):
    first, exact, grams, pairs = {}, {}, {}, []
    for r in rows:
        rid = r['record_id']
        h = fingerprint(r['text'])
        if h in first:
            exact[rid] = first[h]
        first.setdefault(h, rid)
        words = re.findall(r'\w+', r['text'].lower())
        grams[rid] = set(zip(*(words[i:] for i in range(5))))
    for a, b in combinations(grams, 2):
        size = min(len(grams[a]), len(grams[b]))
        score = len(grams[a] & grams[b]) / size if size else 0
        same = exact.get(b) == a
        if same or (size >= 12 and score >= .65):
            pairs.append(dict(first_id=a, second_id=b, match='exact' if same else 'overlap',
                              containment=round(score, 4)))
    return exact, pairs


def decide(r, flags, notes):
    rid, text = r['record_id'], r['text']
    if 'exact' in flags:
        return 'deduplicate', 'Normalized copy of ' + flags['exact'], ''
    if rid in FRAGMENTS:
        return 'quarantine', FRAGMENTS[rid], ''
    if rid in OVERLAP:
        return 'exclude', 'Overlapping extraction. See disposition of ' + OVERLAP[rid], ''
    if rid in REPLACE:
        keys = REPLACE[rid]
        return 'repair', 'Reviewed paraphrase from ' + ', '.join(keys), ' '.join(notes[k]['text'] for k in keys)
    if rid in SHORT:
        return ('link', SHORT[rid], text) if rid in ('GOV-p12-008','ATS-p03-012') else ('exclude', SHORT[rid], '')
    if 'excluded_section' in flags:
        return 'exclude', 'Front/back matter or table region outside prose scope', ''
    if 'corrupted' in flags or 'math_layout' in flags or 'noisy' in flags:
        return 'quarantine', 'Unresolved glyph, formula layout or whitespace. Check PDF.', ''
    if rid == 'GOV-p10-007':
        return 'repair', 'Separate superscript footnote 3 from the market factor.', text.replace('factor3.', 'factor [note 3].')
    if 'footer' in flags:
        return 'repair', 'Remove journal and DOI footer', re.split(r' (?:Risks 2025|Economies 2021),', text)[0]
    if 'short' in flags:
        return 'quarantine', 'Unreviewed short passage', ''
    if rid == 'ATS-p05-006':
        return 'retain', 'Signal strength and signed direction differ. Clarify convention.', text
    return 'retain', 'Screened prose. Require listed context where present.', text


def review(rows, notes):
    rem.publication_checks(w3.sources())
    contexts = rem.complete_groups(CONTEXT)
    ledger = []
    df = profile(rows)
    exact, pairs = duplicates(rows)
    original = {r['record_id']: r for r in rows}
    overlaps = defaultdict(list)
    for pair in pairs:
        a, b = pair['first_id'], pair['second_id']
        if pair['match'] == 'overlap':
            overlaps[a].append(b)
            overlaps[b].append(a)
    require(all(b in overlaps[a] for a,b in OVERLAP.items()), 'review overlap links')
    copies = defaultdict(list)
    for duplicate, first in exact.items():
        copies[first].append(duplicate)
    decisions, issues, clean, reasons = {}, [], [], []
    for r, item in zip(rows, df.to_dict('records')):
        rid = r['record_id']
        flags = {key: True for key, val in item.items() if val is True}
        if rid in exact:
            flags['exact'] = exact[rid]
        if rid in overlaps:
            flags['overlap'] = ' '.join(overlaps[rid])
        action, reason, text = decide(r, flags, notes)
        if action == 'quarantine':
            action, reason, text, evidence = rem.inspect(r)
            ledger.append(dict(evidence, decision=action, reason=reason))
            flags['reassessed'] = evidence['alphanumeric_match']
        elif rid in rem.REDUNDANT:
            action, reason, text = 'exclude', rem.REDUNDANT[rid], ''
        if rid in rem.REDUNDANT or rid in ('GOV-p08-010','GOV-p10-007'):
            flags['context_review'] = reason
        reasons.append(reason)
        decisions[rid] = action
        for rule, detail in flags.items():
            issues.append(dict(record_id=rid, source=r['source'], page=r['page'],
                               rule=rule, detail=detail, action=action, reason=reason))
        if not text:
            continue
        meta = r['metadata'].copy()
        offsets = [meta.pop('start_char'), meta.pop('end_char')]
        note_ids = [k for k, ids in LINKS.items() if rid in ids]
        meta.update(original_offsets=offsets, original_chunk_id=r['chunk_id'],
                    original_text_sha256=w3.digest(r['text'].encode()), duplicate_ids=copies[rid],
                    reviewed_note_ids=note_ids, replacement_notes=REPLACE.get(rid, []),
                    review_status='Screened for local study', retrieval_eligible=True,
                    use_scope='local educational context only', code_generation_eligible=False,
                    text_kind='reviewed paraphrase' if rid in REPLACE else 'screened passage',
                    quality_action=action, quality_reason=reason,
                    changes=meta['changes'] + ' Week 4: ' + reason,
                    required_context_ids=contexts.get(rid, []),
                    requires_horizon_clarification=rid in HORIZON)
        clean.append(dict(r, text=text, metadata=meta, chunk_id=len(clean)))
    # Retain original neighbours only when they survived, never jump a blocked passage.
    kept = {r['record_id']: r['metadata'] for r in clean}
    for _, group in groupby(rows, key=lambda r: r['metadata']['source_id']):
        group = list(group)
        for j,r in enumerate(group):
            if r['record_id'] in kept:
                info = kept[r['record_id']]
                for direction, k in [('previous', j-1), ('next', j+1)]:
                    other = group[k]['record_id'] if 0 <= k < len(group) else None
                    info[direction + '_chunk_id'] = other if other in kept else None
    # One additional overlap emerges after the hyphen is repaired. Keep the
    # more complete conclusion, retain both source IDs in the pair ledger.
    extra = dict(original['ATS-p12-008'])
    page = rem.read_pdf(extra['source'], extra['source_sha256'])[extra['page']-1]
    require('man-\naged' in page, 'expected line wrap missing')
    extra['text'] = extra['text'].replace('man�aged', 'managed')
    _, repairs = duplicates(clean + [extra])
    require(len(repairs) == 1 and repairs[0]['first_id'] == 'ATS-p13-011'
            and repairs[0]['second_id'] == extra['record_id'], 'unexpected residual overlap')
    pairs.append(dict(repairs[0], match='after_repair'))
    for pair in pairs:
        a, b = pair['first_id'], pair['second_id']
        if pair['match'] == 'exact':
            pair['decision'] = 'Suppress second copy. First occurrence also screened independently.'
        elif a in kept and b in kept:
            pair['decision'] = 'Keep distinct page contexts. Do not count repeated evidence twice.'
        else:
            pair['decision'] = 'One or both withheld. See record decisions and validation log.'
        if pair['match'] == 'after_repair':
            pair['decision'] = rem.EXCLUDE[b]
        if (a,b) in rem.RESOLVED:
            pair['decision'] = rem.RESOLVED[a,b]
        for side in ('first','second'):
            rid = pair[side+'_id']
            pair[side+'_action'] = decisions[rid]
            pair[side+'_source'] = original[rid]['source']
            pair[side+'_page'] = original[rid]['page']
            pair[side+'_sha256'] = fingerprint(original[rid]['text'])
    df['action'] = df.record_id.map(decisions)
    df['reason'] = reasons
    df['exact_copy'] = df.record_id.isin(exact)
    df['overlap_candidate'] = df.record_id.isin(overlaps)
    df['in_clean'] = df.record_id.isin(kept)
    df.attrs['reassessment'] = ledger
    require(len(ledger) == 71 and set(rem.EXCLUDE) <= {e['record_id'] for e in ledger}, 'remediation coverage')
    validate_clean(clean)
    return clean, df, pd.DataFrame(issues), pd.DataFrame(pairs)


def validate_clean(rows):
    by_id = {r['record_id']: r for r in rows}
    require(len(rows) == len(by_id) == len({fingerprint(r['text']) for r in rows}) > 0,
            'duplicate or empty clean corpus')
    for i,r in enumerate(rows):
        m = r['metadata']
        require(m['retrieval_eligible'] and m['source'] == r['source'] and
                m['page'] == r['page'] and m['record_id'] == r['record_id']
                and m['requires_horizon_clarification'] == (r['record_id'] in HORIZON),
                'metadata mismatch')
        require(bool(r['text'].strip()), 'empty passage')
        require(not MATH.search(r['text']) or m['replacement_notes'], 'unverified formula')
        if r['text'][0].islower() or r['text'].endswith((',', ' of', ' the', ' or')):
            require(m['required_context_ids'], 'orphan fragment')
        require(r['chunk_id'] == i and r['text'].strip() and not DAMAGE.search(r['text'])
                and not CONTACT.search(r['text']) and not m['code_generation_eligible'], r['record_id'])
        for other in m['required_context_ids'] + [m['previous_chunk_id'], m['next_chunk_id']]:
            if other is not None:
                require(other in by_id and by_id[other]['source'] == r['source'], 'broken context')
    contexts = rem.complete_groups(CONTEXT)
    for rid, r in by_id.items():
        require(r['metadata']['required_context_ids'] == contexts.get(rid, []), 'missing required context')
    for key, ids in LINKS.items():
        for rid in ids:
            require(rid in by_id and key in by_id[rid]['metadata']['reviewed_note_ids'], key)



def chart(df, target):
    from matplotlib.figure import Figure
    fig = Figure(figsize=(8.8, 3.9), dpi=160)
    ax = fig.add_axes([.13, .24, .81, .53])
    fig.text(.035, .89, 'QuantPaper AI   /   Week 4     •     Passage coverage', fontsize=16,
             color='#163550', weight='bold')
    totals = df.groupby(df.record_id.str[:3], sort=False).in_clean.agg(['size','sum'])
    for j,(name,row) in enumerate(totals.iterrows()):
        y = 1-j
        ax.barh(y,row['size'],height=.52,color='#e3e9ee')
        ax.barh(y,row['sum'],height=.52,color='#08685e')
        ax.text(3,y,f"{row['sum']} retained",color='white',va='center',weight='bold')
        ax.text(row['size']+2,y,str(row['size']),va='center',color='#163550')
    ax.set_yticks([1,0],totals.index)
    ax.set_xlim(0,totals['size'].max()*1.1)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.text(.035,.07,'Green shows retained passages. Full bars show Week 3 totals. Counts do not measure accuracy.',
             color='#304960',fontsize=10)
    fig.savefig(target)


def write(stage, clean, df, issues, pairs):
    docs = stage/'docs'
    data = stage/'data'
    docs.mkdir()
    data.mkdir()
    for frame, name in [(df,'profile'),(issues,'validation_failures'),(pairs,'duplicate_review')]:
        frame.to_csv(docs/f'week4_{name}.csv', index=False)
    pd.DataFrame(df.attrs['reassessment']).to_csv(docs/'week4_quarantine_review.csv', index=False)
    validate_clean(clean)
    require(not duplicates(clean)[1], 'unresolved overlap after repairs')
    require(not df.action.eq('quarantine').any(), 'unresolved quarantine')
    snapshot = rem.publication_checks(w3.sources())
    methods = rem.method_evidence(clean)
    ledger = df.attrs['reassessment']
    require(len(df) == 324 and list(df.loc[df.in_clean, 'record_id']) ==
            [r['record_id'] for r in clean] and
            df.in_clean.equals(df.action.isin(['retain', 'repair', 'link'])),
            'release disagrees with profile')
    require(len(ledger) == 71 and {e['record_id'] for e in ledger} ==
            set(issues.loc[issues.rule == 'reassessed', 'record_id']) and
            all(e['alphanumeric_match'] or e['decision'] == 'exclude' for e in ledger),
            'incomplete quarantine review')
    require({s:len(m['checks']) for s,m in methods.items()} == {'GOV':7,'ATS':5}
            and {c['note'] for m in methods.values() for c in m['checks']} == set(LINKS),
            'incomplete method coverage')
    w3.save_manifest(data/'week4_method_evidence.json', methods)
    chart(df, docs/'week4_coverage_by_source.png')
    output = data/'prepared_chunks_clean.jsonl'
    w3.save_jsonl(output, clean)
    pk = data/'chunks_clean.pkl'
    pk.write_bytes(pickle.dumps([SimpleNamespace(page_content=r['text'], metadata=r['metadata'])
                                 for r in clean], protocol=4))
    hashes = {f.relative_to(stage).as_posix(): w3.digest(f.read_bytes())
              for f in sorted(stage.glob('*/*'))}
    loaded = check_pair(output, pk, hashes['data/'+output.name], hashes['data/'+pk.name])
    validate_clean(loaded)
    report = dict(week3_sha256=INPUT_HASH, reviewed_notes_sha256=NOTES_HASH,
                  gate='GO', scope='Local educational data hand-off for GOV weight and explicit ATS Equation (1) direction only.',
                  publication_check_date=snapshot['checked_utc'],
                  publication_check_sha256=w3.digest(rem.PUBLICATIONS.read_bytes()),
                  method_checks={sid:len(item['checks']) for sid,item in methods.items()},
                  original=len(df), retained=len(clean), actions=dict(Counter(df.action)),
                  rules=dict(Counter(issues.rule)), links=LINKS, files=hashes)
    w3.save_manifest(data/'week4_manifest.json', report)
    return report


def run(verify=False):
    rows, notes = load()
    result = review(rows, notes)
    with TemporaryDirectory(dir=ROOT) as temp:
        stage = Path(temp)
        report = write(stage, *result)
        for f in sorted(stage.glob('*/*')):
            saved = ROOT/f.relative_to(stage)
            if verify:
                require(saved.read_bytes() == f.read_bytes(), 'changed output ' + saved.name)
            else:
                f.replace(saved)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    print(json.dumps(run(parser.parse_args().verify), indent=2))
