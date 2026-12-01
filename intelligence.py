"""Conservative, source-linked extraction. Unknown details remain unknown."""
import re
from evidence_gate import UNCERTAINTY, NEGATION

def uncertain(text):
    return bool(UNCERTAINTY.search(text) or NEGATION.search(text) or re.search(r'\b(?:unsure|do not know|don.t remember|cannot remember|can.t remember|i think|i guess)\b', text, re.I))
PATTERNS = {
 'birth_year': r'\bborn\b[^.!?\n]{0,100}?\b((?:18|19|20)\d{2})\b',
 'birthplace': r'\bborn(?: in (?:18|19|20)\d{2})? in ([A-Za-z][A-Za-z ,\-]{1,60}?)(?=\s+(?:in|and|on)\b|,|[.!?\n]|$)',
 'career': r'\b(?:worked as|was a|was an) ([A-Za-z][A-Za-z \-]{1,60}?)(?=\s+(?:for|in|and|at)\b|[.!?\n]|$)',
 'interest': r'\b(?:loved|enjoyed) ([^.!?\n]{2,100})',
}
def extract(docs, extra_facts=()):
    """Rule-based candidates plus validated model extractions (``extra_facts``), then conflicts."""
    from grounding import is_instruction
    facts=[]
    for d in docs:
        if is_instruction(d['body']):
            continue  # instructions embedded in a memory never become facts
        for field,pattern in PATTERNS.items():
            for match in re.finditer(pattern,d['body'],re.I):
                start = max(d['body'].rfind(mark, 0, match.start()) for mark in '.!?\n') + 1
                ends = [d['body'].find(mark, match.end()) for mark in '.!?\n']
                end = min((i for i in ends if i >= 0), default=len(d['body']))
                if uncertain(d['body'][start:end]):
                    continue
                facts.append({'field':field,'value':match.group(1).strip(),'source_id':d['id'],'quote':match.group(0),'status':'candidate'})
        # The original answer remains unchanged; the persisted interview question
        # provides context for short, otherwise ambiguous replies.
        field = d.get('interview_field')
        body = d['body'].strip()
        if field in PATTERNS and not any(f['source_id']==d['id'] and f['field']==field for f in facts):
            value = body.rstrip('.').strip()
            valid = (bool(re.fullmatch(r'(?:18|19|20)\d{2}', value)) if field=='birth_year'
                     # Only short replies ("Pune", "Physics teacher") take the question as context.
                     else 1 <= len(value) <= 100 and len(value.split()) <= 6 and not re.search(r'[.!?\n,;]', value)
                     and bool(re.search(r'[^\W\d_]', value, re.UNICODE)))
            if uncertain(body) or value.casefold() in {'unknown','not sure','no idea',"i don't know","don't know",'none','n/a','skip','yes','no'}:
                valid = False
            if valid:
                facts.append({'field':field,'value':value,'source_id':d['id'],'quote':body,'status':'candidate'})
    for fact in extra_facts:
        if not any(f['source_id']==fact['source_id'] and f['field']==fact['field'] and
                   f['value'].casefold()==fact['value'].casefold() for f in facts):
            facts.append(dict(fact, status='candidate'))
    conflicts=[]
    for field in ('birth_year','birthplace'):
        items=[f for f in facts if f['field']==field]
        if len({f['value'].casefold() for f in items})>1: conflicts.append({'field':field,'candidates':items})
    mode = 'rule-based extraction' + (' + local LLM span extraction' if extra_facts else '')
    return {'facts':facts,'conflicts':conflicts,'mode':mode}
