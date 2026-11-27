"""Conservative relation checks; not a general entailment model."""
import re
from answerability import filter_evidence as legacy, classify

# Require explicit evidence for narrowly defined relations. Unknown intents
# remain candidate search, never certified factual answers.
RULES = [
    (r'\bbirthday\b', r'\b(?:birthday|born|birth date)\b.*\b(?:\d{1,2}|(?:18|19|20)\d{2})\b', 'birthday'),
    (r'\bwhere\b.*\bborn\b|\bbirthplace\b', r'\bborn\s+(?:in|at)\s+\w|\bbirthplace\s*(?:was|:)\s*\w', 'birthplace'),
    (r'\bwhat year\b.*\b(?:move|moved)\b.*\b(?:overseas|abroad)\b', r'(?=.*\b(?:18|19|20)\d{2}\b)(?=.*\b(?:moved|emigrated)\b)(?=.*\b(?:overseas|abroad)\b)', 'migration'),
    (r'\b(?:which|what)\s+brand\b.*\b(car|radio|shoes|fridge|freezer)\b', r'\b(?:brand|manufactured by|made by)\b', 'object_brand'),
    (r'\b(?:what|which)\b.*\buniversity\b.*\bgraduate', r'(?=.*\b(?:university|college)\b)(?=.*\bgraduated\b)', 'graduation_institution'),
    (r'\b(?:what was|what is)\b.*\b(?:name of the|called)\b|\bwhat was\b.*\bnamed\b', r'\b(?:named|called|known as)\s+[^\s.,]+', 'name'),
    (r'\b(?:what|which)\b.*\bfactory\b.*\bown', r'(?=.*\bfactory\b)(?=.*\bowned\b)', 'ownership'),
    (r'\b(?:what|which)\b.*\bfault\b.*\bfreezer\b', r'(?=.*\bfreezer\b)(?=.*\b(?:fault|broken|failed|defective)\b)', 'fault'),
    (r'\bhow many\b.*\bchildren\b', r'\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|no)\s+children\b', 'children_count'),
    (r'\b(?:when|what year)\b.*\bmarry\b', r'(?=.*\b(?:married|wedding)\b)(?=.*\b(?:18|19|20)\d{2}\b)', 'marriage_year'),
]

# Conservative sentence-level checks: ambiguity is preferable to false attribution.
# Do not reject affirmative zero counts such as "she had no children".
UNCERTAINTY = re.compile(r"\b(?:maybe|perhaps|possibly|probably|might|rumou?r|unconfirmed|uncertain|unknown|not sure|no evidence|could have|cannot confirm|can.t confirm)\b", re.I)
NEGATION = re.compile(r"\b(?:never|not|didn.t|wasn.t|weren.t|hasn.t|hadn.t|doesn.t|couldn.t|isn.t|don.t)\b", re.I)


def explicit_evidence(entry):
    quote = entry['quote']
    return not (UNCERTAINTY.search(quote) or NEGATION.search(quote))


def subject_matches(question, entry):
    """Conservative explicit-name check, not coreference resolution."""
    match = re.search(r"(?i:\b(?:did|was|is|does)\s+)([A-Z][a-z]+)\b", question)
    if not match:
        return True
    name = match.group(1)
    if name.casefold() in {'she','he','they','her','his','the','it','you','their'}:
        return True
    quote = entry['quote']
    if re.search(r'\bborn\b|\bbirthplace\b', question, re.I):
        return bool(re.search(r'\b' + re.escape(name) + r'\s+(?:(?:was|were)\s+)?born\b', quote, re.I))
    if re.search(r'\bdie\b|\bdeath\b|\bpass away\b', question, re.I):
        return bool(re.search(r'\b' + re.escape(name) + r'\s+(?:died|passed away)\b', quote, re.I))
    if re.search(r'\bgraduat', question, re.I):
        return bool(re.search(r'\b' + re.escape(name) + r'\s+(?:has\s+|had\s+|successfully\s+)?graduated\b', quote, re.I))
    return bool(re.search(r'\b' + re.escape(name) + r'\b(?![’\']s)', quote, re.I))


def filter_evidence(question, evidence):
    for pattern, required, relation in RULES:
        match = re.search(pattern, question, re.I)
        if not match:
            continue
        selected = []
        for entry in evidence:
            quote = entry['quote']
            if not explicit_evidence(entry) or not subject_matches(question, entry):
                continue
            if relation == 'birthplace' and entry.get('interview_field') == 'birthplace':
                selected.append(entry)
                continue
            if not re.search(required, quote, re.I | re.S):
                continue
            if relation == 'birthday':
                relatives = re.findall(r'\b(?:brother|sister|mother|father|son|daughter|grandson|granddaughter)\b', question, re.I)
                if relatives and not all(re.search(r'\b' + re.escape(relative) + r'\b', quote, re.I) for relative in relatives):
                    continue
            if relation == 'object_brand' and not re.search(r'\b' + re.escape(match.group(1)) + r'\b', quote, re.I):
                continue
            # A name marker must appear with the requested kind of entity,
            # not merely any named person or object in the archive.
            if relation == 'name':
                nouns = re.findall(r'\b(?:ferry|club|grandson|granddaughter|boat|school|dog|cat|ship)\b', question, re.I)
                if nouns and not all(re.search(r'\b'+re.escape(n)+r'\b', quote, re.I) for n in nouns):
                    continue
            selected.append(entry)
        return selected, 'attribute_evidence' if selected else 'insufficient_attribute_evidence'
    if classify(question) is not None:
        evidence = [entry for entry in evidence if explicit_evidence(entry) and subject_matches(question, entry)]
    return legacy(question, evidence)
