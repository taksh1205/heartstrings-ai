"""Life-story topics and conservative, source-linked fact extraction.

One table defines the 15 StoryGuide topics: the question asked, the label shown, the biography
chapter, and the extraction patterns. Extracted values are verbatim spans of a memory; uncertain or
negated sentences never become facts; sentences about someone else (the narrator, a sibling, a
spouse) never become facts about the remembered person.
"""
import re

from evidence_gate import NEGATION, UNCERTAINTY

# field: (label, chapter, interview question, patterns). Order is the interview order.
TOPICS = {
    'birth_year': ('Birth year', 'Early life', 'What year were they born?',
                   [r'\bborn\b[^.!?\n]{0,100}?\b((?:18|19|20)\d{2})\b']),
    'birthplace': ('Birthplace', 'Early life', 'Where were they born?',
                   [r'\bborn(?: in (?:18|19|20)\d{2})? in ([A-Za-z][A-Za-z ,\-]{1,60}?)(?=\s+(?:in|and|on)\b|,|[.!?\n]|$)']),
    'career': ('Work', 'Work and learning', 'What did they do for work or study?',
               [r'\b(?:worked as|was a|was an|trained as|spent (?:\w+[- ])?\w+ years as) (?:an? )?([A-Za-z][A-Za-z \-]{1,60}?)(?=\s+(?:for|in|and|at|on|until)\b|[.!?,\n]|$)',
                r'\b(ran a [^.!?\n]{3,80}?)(?=\s+(?:for|in|near|with)\b|[.!?,\n]|$)']),
    'interest': ('Loved doing', 'Joys and favourites', 'What did they enjoy doing?',
                 [r'\b(?:loved|enjoyed) ([^.!?\n;,]{2,100})']),
    'family': ('Family', 'Family', 'Who did they share their life with: a partner, children, close family?',
               [r'\b(married [A-Z][a-z]+(?: [A-Z][a-z]+)?(?: in (?:18|19|20)\d{2})?)',
                r'\b((?:had|raised) (?:\w+ ){0,2}(?:children|sons|daughters|kids)[^.!?\n]{0,60})']),
    'education': ('Education', 'Work and learning', 'Where did they go to school, and what did they learn?',
                  [r'\b((?:graduated from|studied|went to school (?:at|in)) [^.!?\n]{3,80})',
                   r'\b(taught (?:herself|himself) [^.!?\n]{3,80})']),
    'places': ('Places', 'Places and journeys', 'Where did they live over the years? Which place felt most like home?',
               [r'\b((?:moved|emigrated|relocated) to [A-Z][A-Za-z ,\-]{2,60}?(?: in (?:18|19|20)\d{2})?)(?=\s+(?:to|after|when|for|with)\b|[.!?,\n]|$)',
                r'\b(?:lived in|grew up in|was raised in) ([A-Z][A-Za-z ,\-]{2,60}?)(?=\s+(?:for|until|in|with|and)\b|[.!?,\n]|$)']),
    'personality': ('Personality', 'Who they were', 'How would you describe them to someone who never met them?',
                    [r'\b(?:was|were) ((?:(?:very|so|always|endlessly|quietly|fiercely|deeply|incredibly) )?'
                     r'(?:kind|gentle|stubborn|generous|patient|shy|funny|strict|quiet|loud|warm|brave|curious|honest|'
                     r'caring|proud|playful|calm|cheerful|serious|thoughtful|loving|tough|fearless|witty)[^.!?;\n]{0,60})']),
    'saying': ('Saying', 'Who they were', 'Was there something they always used to say?',
               [r'(?:would say|always said|often said|used to say|always told us|favou?rite (?:line|saying) was),?\s*'
                r'[\'"“‘]([^\'"”’]{3,140})[\'"”’]']),
    'tradition': ('Tradition', 'Traditions', 'Was there a tradition or ritual they kept every week, season or year?',
                  [r'\b((?:every|each) (?:sunday|monday|tuesday|wednesday|thursday|friday|saturday|diwali|christmas|'
                   r'eid|easter|new year|year|summer|winter|spring|autumn|morning|evening|holiday|birthday|weekend)'
                   r'[^.!?\n]{3,120})']),
    'values': ('Values', 'Who they were', 'What did they believe in most? What mattered to them?',
               [r'\b(?:believed|valued|insisted) (?:that )?([^.!?\n]{5,120})']),
    'favorites': ('Favourites', 'Joys and favourites', 'What were their favourite foods, songs or places?',
                  [r'\bfavou?rite (?:dish|food|song|meal|place|book|film|movie|flower|singer|team) was ([^.!?\n,]{2,80})']),
    'milestone': ('Proudest moments', 'Milestones', 'What moments in their life were they proudest of?',
                  [r'\b(?:proudest (?:moment|achievement) was|was proudest of) ([^.!?\n]{3,120})']),
    'challenges': ('Hard times', 'Milestones', 'Were there hard times they lived through? How did they face them?',
                   [r'\b((?:survived|lived through|overcame|fought) [^.!?\n]{3,100})']),
    'legacy': ('Legacy', 'Legacy', 'What did they teach you that you hope future generations remember?',
               [r'\b(?:taught (?:me|us|everyone)|hope (?:we|you|they) remember) (?:that |to |how )?([^.!?\n]{4,120})']),
}
CORE = ('birth_year', 'birthplace', 'career', 'interest')
PATTERNS = {field: spec[3] for field, spec in TOPICS.items()}
LABELS = {field: spec[0] for field, spec in TOPICS.items()}
EMPTY = {'unknown', 'not sure', 'no idea', "i don't know", "don't know", 'none', 'n/a', 'skip', 'yes', 'no'}


def uncertain(text):
    return bool(UNCERTAINTY.search(text) or NEGATION.search(text) or re.search(
        r'\b(?:unsure|do not know|don.t remember|cannot remember|can.t remember|i think|i guess)\b', text, re.I))


def _sentence(body, start, end):
    left = max(body.rfind(mark, 0, start) for mark in '.!?\n') + 1
    rights = [body.find(mark, end) for mark in '.!?\n']
    right = min((i for i in rights if i >= 0), default=len(body))
    return body[left:right]


def _about_subject(sentence, field, archive):
    """The sentence is about the remembered person, not the narrator or another relative."""
    if archive is None:
        return True
    import grounding as g
    from memory_assistant import event_subject_ok
    name = archive.subject[0] if archive.subject else 'them'
    probe = {'birth_year': f'When was {name} born?', 'birthplace': f'Where was {name} born?',
             'family': f'Who did {name} marry?'}.get(field, f'What about {name}?')
    q = g.analyze(probe, archive)
    return g.about_target(sentence, q, archive) and event_subject_ok(sentence, q, archive)


def extract(docs, extra_facts=(), subject=None, relation=None):
    """Rule-based candidates plus validated model extractions (``extra_facts``), then conflicts.

    ``subject`` (the StoryThread name) and ``relation`` let the extractor ignore sentences about
    the narrator or other relatives ("I was born in 1991", "My brother Marc was born in 1980").
    """
    from grounding import archive_people, is_instruction
    archive = archive_people(docs, subject, relation) if (subject or relation) else None
    facts = []
    for d in docs:
        body = d['body']
        if is_instruction(body):
            continue  # instructions embedded in a memory never become facts
        for field, patterns in PATTERNS.items():
            for pattern in patterns:
                for match in re.finditer(pattern, body, re.I):
                    sentence = _sentence(body, match.start(), match.end())
                    if uncertain(sentence) or not _about_subject(sentence, field, archive.for_doc(d) if archive else None):
                        continue
                    value = match.group(1).strip().rstrip(',;')
                    if not any(f['source_id'] == d['id'] and f['field'] == field and f['value'] == value for f in facts):
                        facts.append({'field': field, 'value': value, 'source_id': d['id'],
                                      'quote': match.group(0), 'status': 'candidate'})
        # The original answer is unchanged; the interview question gives context to short replies.
        field = d.get('interview_field')
        text = body.strip()
        if field in PATTERNS and not any(f['source_id'] == d['id'] and f['field'] == field for f in facts):
            value = text.rstrip('.').strip()
            if field == 'birth_year':
                valid = bool(re.fullmatch(r'(?:18|19|20)\d{2}', value))
            elif field in CORE:
                # Only short replies ("Pune", "Physics teacher") take the question as context.
                valid = (1 <= len(value) <= 100 and len(value.split()) <= 6 and not re.search(r'[.!?\n,;]', value)
                         and bool(re.search(r'[^\W\d_]', value, re.UNICODE)))
            else:
                # Oral-history answers are sentences; the first sentence is kept verbatim.
                value = re.split(r'(?<=[.!?])\s', text, maxsplit=1)[0].rstrip('.').strip()
                valid = 3 <= len(value) <= 200 and bool(re.search(r'[^\W\d_]', value, re.UNICODE))
                # The question gives context, not a subject: "My father was a headmaster" answering
                # the education question is about the father.
                if valid and archive is not None:
                    valid = _about_subject(value, field, archive.for_doc(d))
            if uncertain(text) or value.casefold() in EMPTY:
                valid = False
            if valid:
                facts.append({'field': field, 'value': value, 'source_id': d['id'], 'quote': text,
                              'status': 'candidate'})
    for fact in extra_facts:
        if not any(f['source_id'] == fact['source_id'] and f['field'] == fact['field'] and
                   f['value'].casefold() == fact['value'].casefold() for f in facts):
            facts.append(dict(fact, status='candidate'))
    conflicts = []
    for field in ('birth_year', 'birthplace'):
        items = [f for f in facts if f['field'] == field]
        if len({f['value'].casefold() for f in items}) > 1:
            conflicts.append({'field': field, 'candidates': items})
    mode = 'rule-based extraction' + (' + local LLM span extraction' if extra_facts else '')
    return {'facts': facts, 'conflicts': conflicts, 'mode': mode}
