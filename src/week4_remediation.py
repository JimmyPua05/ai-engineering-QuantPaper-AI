"""Edition-specific Topic 4 evidence. No model, retrieval or live network calls."""
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
PUBLICATIONS = ROOT / 'docs/week4_publication_checks.json'

# Manual dispositions for difficult passages. No mathematical symbol is inferred
# from letter matching. Unselected math belongs to different computations.
EXCLUDE = {
    'GOV-p07-008': 'Recession regression, outside the exposure rule.',
    'GOV-p07-009': 'Regression coefficients depend on the excluded regression.',
    'GOV-p07-011': 'Stock market beta interpretation, outside the Government calculation.',
    'GOV-p09-007': 'Repeated Figure 2 discussion. See GOV-p09-002.',
    'GOV-p09-008': 'Repeated volatility discussion. See GOV-p09-003.',
    'GOV-p09-009': 'Repeated loser-stock comparison. See GOV-p09-004.',
    'GOV-p09-010': 'GOV-p09-005 already covers this claim. Caption is incomplete.',
    'GOV-p09-011': 'Interleaved partial Figure 2 caption.',
    'GOV-p09-012': 'Truncated start of Figure 2 caption. Chart returns outside scope.',
    'GOV-p10-009': 'Recession beta regression does not define the squared weight.',
    'GOV-p10-010': 'Uses coefficients of excluded recession regression.',
    'GOV-p12-001': 'Partial repeated explanation already in GOV-p10-012.',
    'GOV-p12-002': 'Truncated Figure 3 caption. Squaring evidence is GOV-p10-008.',
    'GOV-p12-003': 'Interleaved caption and Table 4 narrative, see GOV-p12-006.',
    'GOV-p12-005': 'Repeated caption continuation mixed with Table 4.',
    'GOV-p12-010': 'Split rolling alpha discussion. Neither target nor lag depends on it.',
    'GOV-p13-001': 'Interleaved rolling-window discussion. Independent reading order mismatch.',
    'GOV-p13-002': 'Partial repeated rolling alpha text runs into Figure 4.',
    'GOV-p13-004': 'Orphan Figure 4 caption, not an input to GOV.',
    'GOV-p13-005': 'Stock-market uncertainty rationale outside the Government rule.',
    'GOV-p13-006': 'Different SMU ratio. Readers disagree on linearized math.',
    'GOV-p13-008': 'Incomplete dynamic SMU premise, unrelated to GOV target.',
    'GOV-p14-001': 'Dynamic SMU fraction is outside scope. Readers disagree.',
    'GOV-p14-003': 'Result for the excluded stock-market strategies.',
    'GOV-p14-006': 'Senate control regression, not the lagged weight.',
    'ATS-p03-001': 'Roadmap continuation, no method information.',
    'ATS-p05-005': 'Equation (3) is the comparator, not Equation (1). Readers disagree.',
    'ATS-p07-015': 'Incomplete reversal discussion overlaps ATS-p08-002.',
    'ATS-p08-001': 'Interleaved reversal text. Readers disagree. See ATS-p08-002.',
    'ATS-p08-004': 'Figure 2 fragment mixed with Figure 3. See ATS-p08-006.',
    'ATS-p09-001': 'Flattened Table 1 is unsafe for column attribution.',
    'ATS-p09-005': 'Repeated correlation already present in ATS-p09-007.',
    'ATS-p12-001': 'Interleaved results. Readers disagree. Design is in ATS-p12-003.',
    'ATS-p12-008': 'After line repair, 78.79% overlap with the fuller ATS-p13-011. Exclude the repeated conclusion.',
    'ATS-p12-006': 'Incomplete allocation result outside the direction calculation.',
}

# The replacement is allowed only when the second reader finds the actual line wrap.
WORDS = {
    'Interme�diation':'Intermediation', 'bank�or':'bank- or', 'com�parable':'comparable',
    'uncer�tainty':'uncertainty', 'policy�related':'policy-related', 'im�portant':'important',
    'infor�mation':'information', 'regres�sion':'regression', 'Sur�prisingly':'Surprisingly',
    'volatility�scaled':'volatility-scaled', 'risk�adjusted':'risk-adjusted',
    'uncertainty�managed':'uncertainty-managed', 'ex�pected':'expected',
    'con�cerns':'concerns', 'ex�planations':'explanations', 'COVID�19':'COVID-19',
    'academi�cally':'academically', 'in�vestors':'investors', 'con�struction':'construction',
    'momen�tum':'momentum', 'partici�pants':'participants', 'ex�traction':'extraction',
    'informa�tion':'information', 'Ral�lis':'Rallis', 'short�term':'short-term',
    'pa�per':'paper', 'insti�tutional':'institutional', 'tradi�tional':'traditional',
    'long�term':'long-term', 'man�aged':'managed', 'mo�mentum':'momentum',
    'overreac�tion':'overreaction', 'institu�tional':'institutional', 'strate�gies':'strategies',
}
# Connected components are served in original order, including cross-page joins.
JOINS = [
    ['GOV-p09-013','GOV-p10-001'], ['GOV-p14-011','GOV-p15-001'],
    ['ATS-p05-010','ATS-p06-001'], ['ATS-p12-011','ATS-p13-001'],
]
# Review the four high-containment pairs that originally survived. Keep separate
# benchmark and policy target claims even where calibration language is shared.
RESOLVED = {
    ('GOV-p01-006','GOV-p03-001'): 'Prefer the fuller introduction. Remove repeated abstract claim.',
    ('GOV-p09-001','GOV-p10-007'): 'Keep both. Volatility benchmark and Government target calibrations differ.',
    ('GOV-p10-007','GOV-p13-007'): 'Keep Government calibration. Withhold similar SMU transition to prevent strategy mixing.',
    ('ATS-p11-007','ATS-p13-009'): 'Keep the fuller results discussion. Suppress conclusion restatement.',
}
REDUNDANT = {
    'GOV-p01-006': RESOLVED['GOV-p01-006','GOV-p03-001'],
    'GOV-p13-007': RESOLVED['GOV-p10-007','GOV-p13-007'],
    'ATS-p13-009': RESOLVED['ATS-p11-007','ATS-p13-009'],
    'ATS-p02-013': 'Unfinished roadmap. Its continuation on page 3 is excluded.',
    'ATS-p11-010': 'Unfinished allocation example. Intact design in ATS-p12-003.',
}


def letters(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text).casefold() if c.isalnum())


@lru_cache(maxsize=2)
def read_pdf(filename, fingerprint):
    # Cache by verified edition, not by path alone. Week 3 verifies the raw bytes.
    return [p.extract_text() for p in PdfReader(ROOT/'data/raw'/filename).pages]


def inspect(row):
    rid, t = row['record_id'], row['text']
    page = read_pdf(row['source'], row['source_sha256'])[row['page']-1]
    match = letters(t) in letters(page)
    evidence = dict(record_id=rid, source=row['source'], page=row['page'],
                    alphanumeric_match=match, line_repairs='')
    if rid in EXCLUDE:
        return 'exclude', EXCLUDE[rid], '', evidence
    if not match:
        raise ValueError('HOLD: independent page mismatch ' + rid)
    edits = []
    for word in re.findall(r'\w+�\w+', t):
        if word not in WORDS or word.replace('�','-\n') not in page:
            raise ValueError('HOLD: unconfirmed line wrap ' + rid)
        t = t.replace(word, WORDS[word])
        edits.append(word + ' → ' + WORDS[word])
    if rid == 'GOV-p12-009':
        # GOV squared, Figure 4 discussion on the printed page.
        t = t.replace('GOV2strategy', 'GOV² strategy')
        edits.append('GOV2strategy → GOV² strategy (printed p.12)')
    if rid == 'ATS-p13-001':
        # Omit the garbled sentence after the conclusion about correlation.
        t = t.split(' Ther economic reasoning')[0]
        edits.append('Trim sentence beginning Ther economic reasoning')
    if '�' in t or letters(t) not in letters(page):
        raise ValueError('HOLD: check repair ' + rid)
    evidence['line_repairs'] = ' | '.join(edits)
    if edits:
        return 'repair', evidence['line_repairs'], t, evidence
    if not any(rid in group for group in JOINS):
        raise ValueError('HOLD: unreviewed case ' + rid)
    return 'link', 'Restored the companion across the page break.', t, evidence


def complete_groups(groups):
    graph = {}
    for group in groups:
        members = set(group)
        for item in group:
            members.update(graph.get(item, ()))
        for item in members:
            graph[item] = members
    return {k: sorted(v - {k}) for k,v in graph.items()}


def publication_checks(sources):
    snapshot = json.loads(PUBLICATIONS.read_bytes())
    for s in sources:
        entry = snapshot['sources'][s['source_id']]
        if (entry['doi'] != s['doi'] or entry['pdf_sha256'] != s['pdf_sha256']
                or entry['is_retracted'] is not False or entry['update_count'] != 0):
            raise ValueError('HOLD: review publication change')
    return snapshot

# Review against the printed editions, not predictions. The matching assertion
# protects the adjudicated language when re-exporting.
CHECKS = [
    ('GOV-01', 'Benchmark window', 'GOV-p08-010', 'preceding 21 days'),
    ('GOV-02', 'Benchmark ratio', 'GOV-p09-001', 'target_vol / realized_vol[t]'),
    ('GOV-03', 'Timing', 'GOV-p10-005', 'in period t-1'),
    ('GOV-03', 'Policy ratio', 'GOV-p10-006', 'w[t+1] = GOV[t-1] / GOV_target'),
    ('GOV-03', 'Calibration', 'GOV-p10-007', 'same ex-post volatility'),
    ('GOV-04', 'Square weight', 'GOV-p10-008', 'squares the policy weight'),
    ('GOV-05', 'Full-sample warning', 'GOV-p12-007', 'look-ahead bias'),
    ('ATS-01', 'Inclusive endpoints', 'ATS-p05-002', '10 through 260 inclusive'),
    ('ATS-02', 'Inner and outer signs', 'ATS-p05-002', 'sign(sum(sign(r[T-k,T-1]) for k in 10..260) / 251)'),
    ('ATS-03', 'Narrative conflict', 'ATS-p05-007', '242 integer indices'),
    ('ATS-04', 'Separate volatility window', 'ATS-p05-003', '60-day'),
    ('ATS-05', 'Separate monthly groups', 'ATS-p07-011', '1–3, 3–6, 6–9 and 9–12'),
]


def method_evidence(rows):
    """Deliver one self-contained, cited set per supported teaching task."""
    by_id = {r['record_id']: r for r in rows}
    bundles = {
        'GOV': dict(task='Government exposure for month t+1',
                    convention='Supply GOV[t-1] and a positive target. Withhold for missing or invalid inputs.',
                    calculation='w[t+1] = GOV[t-1] / GOV_target',
                    variant='GOV squared scales the supplied factor return by w[t+1] ** 2.',
                    limit='Full-sample construction and ex-post calibration prevent a prospective claim.'),
        'ATS': dict(task='Equation (1) directional component for one asset',
                    convention='Require explicit Equation (1). If ambiguous, ask which bounds were intended.',
                    inputs='Supply one return ending T-1 for each integer k from 10 to 260 inclusive.',
                    calculation='direction = sign(sum(sign(r[T-k,T-1]) for k in 10..260) / 251)',
                    project_rule='Sign of zero is zero. Reject incomplete or nonfinite inputs.',
                    limit='Narrative 10..251 gives 242 inclusive. Strength before the outer sign differs from direction. Exclude portfolio sizing.'),
    }
    for sid, bundle in bundles.items():
        checks = []
        evidence_ids = set()
        for note, topic, rid, anchor in CHECKS:
            if not note.startswith(sid):
                continue
            row = by_id[rid]
            m = row['metadata']
            if note not in m['reviewed_note_ids'] or anchor not in row['text']:
                raise ValueError('HOLD: lost method support ' + topic)
            evidence_ids.update([rid, *m['required_context_ids']])
            checks.append(dict(note=note, topic=topic, record_id=rid, page=row['page'], checked_text=anchor))
        bundle['checks'] = checks
        bundle['evidence'] = []
        for rid in sorted(evidence_ids):
            r = by_id[rid]
            m = r['metadata']
            if not set(m['required_context_ids']) <= evidence_ids or m['source_id'] != sid:
                raise ValueError('HOLD: incomplete method evidence')
            bundle['evidence'].append(dict(record_id=rid, page=r['page'], text=r['text'],
                                           kind=m['text_kind'], source=m['source'], doi=m['doi'],
                                           authors=m['authors'], license=m['license'], changes=m['changes']))
    return bundles
