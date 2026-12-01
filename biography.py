"""Deterministic, auditable biography planning. No invented narrative or facts."""
from collections import defaultdict

from intelligence import TOPICS

FIELDS = {field: spec[0] for field, spec in TOPICS.items()}
SECTIONS = {field: spec[1] for field, spec in TOPICS.items()}


def build_biography(docs, reviewed):
    """Use only confirmed facts; preserve candidate uncertainty and original accounts.

    All displayed fact values have citations to exact original source spans.
    Unresolved conflicting fields are withheld even if one candidate is confirmed.
    """
    sources = {d['id']: d for d in docs}
    grouped = defaultdict(list)
    blocked = {c['field'] for c in reviewed['conflicts']}
    for fact in reviewed['facts']:
        if fact['status'] != 'confirmed' or fact['field'] in blocked:
            continue
        doc = sources.get(fact['source_id'])
        if not doc:
            continue
        start = doc['body'].find(fact['quote'])
        if start < 0:
            continue
        citation = {'source_id': doc['id'], 'quote': fact['quote'], 'start': start,
                    'end': start + len(fact['quote']), 'media_id': doc.get('media_id'), 'locator': doc.get('locator')}
        items = grouped[fact['field']]
        existing = next((x for x in items if x['value'].casefold() == fact['value'].casefold()), None)
        if existing:
            if citation not in existing['citations']:
                existing['citations'].append(citation)
        else:
            items.append({'value': fact['value'], 'citations': [citation]})
    chapters = [{'field': key, 'title': title, 'section': SECTIONS[key], 'facts': grouped[key]}
                for key, title in FIELDS.items() if grouped[key]]
    draft = '\n\n'.join(ch['title'] + ': ' + '; '.join(f['value'] for f in ch['facts']) for ch in chapters)
    return {'draft': draft or 'No confirmed, non-conflicting facts yet. Review candidate facts to build the biography.',
            'chapters': chapters, 'sources': docs, 'unresolved_fields': sorted(blocked),
            'missing_confirmed_fields': [k for k in FIELDS if not grouped[k]],
            'sections': list(dict.fromkeys(SECTIONS[k] for k in FIELDS if grouped[k])),
            'mode': 'verified fact biography', 'notice': 'Only family-confirmed facts are included. Original accounts remain separately available.'}
