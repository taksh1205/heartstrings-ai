"""Evidence-linked graph and timeline; no inferred identities or invented dates."""
import hashlib
import re


def build_graph(story_id, name, facts, docs):
    nodes = [{'id': story_id, 'label': name, 'type': 'person'}]
    edges = []
    seen = set()
    for fact in facts:
        if fact['status'] == 'rejected':
            continue
        key = fact['field'] + ':' + fact['value'].casefold()
        target = hashlib.sha256(key.encode()).hexdigest()[:24]
        if target not in seen:
            nodes.append({'id': target, 'label': fact['value'], 'type': fact['field']})
            seen.add(target)
        edges.append({'source': story_id, 'target': target, 'relation': fact['field'],
                      'evidence': fact['source_id'], 'status': fact['status']})
    timeline = []
    for doc in docs:
        for match in re.finditer(r'\b(?:18|19|20)\d{2}\b', doc['body']):
            item = {'year': int(match.group()), 'source_id': doc['id'], 'quote': doc['body']}
            if item not in timeline:
                timeline.append(item)
    return {'nodes': nodes, 'edges': edges, 'timeline': sorted(timeline, key=lambda x: x['year'])}
