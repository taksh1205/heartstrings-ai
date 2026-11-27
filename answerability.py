"""Conservative, inspectable evidence gates for selected factual question types.

These rules are not an entailment model. Untyped searches remain candidate
retrieval; typed questions require a matching attribute in the same passage.
"""
import re

# General attribute categories; no archive-specific names or values.
RULES = {
    'birth_year': (r'\b(?:birth year|year .*born|when .*born|date of birth)\b', r'\b(?:born|birth)\b.*\b(?:18|19|20)\d{2}\b'),
    'death_year': (r'\b(?:death year|year .*die|when .*die|date of death|when .*pass away)\b', r'\b(?:died|death|passed away)\b.*\b(?:18|19|20)\d{2}\b'),
    'compensation': (r'\b(?:salary|wages|income|how much .*earn)\b', r'\b(?:salary|wages|earned|income|paid)\b.*(?:\d|\$|€|£)'),
    'graduation_date': (r'\b(?:graduation date|year .*graduate|when .*graduate)\b', r'\b(?:graduated|graduation)\b.*\b(?:18|19|20)\d{2}\b'),
    'brand': (r'\b(?:which|what) brand\b', r'\b(?:brand|manufactured by|made by)\b'),
}


def classify(question):
    for field, (pattern, _) in RULES.items():
        if re.search(pattern, question, re.I):
            return field
    return None


def filter_evidence(question, evidence):
    field = classify(question)
    if field is None:
        return evidence, 'candidate_retrieval'
    pattern = RULES[field][1]
    selected = [e for e in evidence if e.get('interview_field') == field or re.search(pattern, e['quote'], re.I)]
    return selected, 'attribute_evidence' if selected else 'insufficient_attribute_evidence'
