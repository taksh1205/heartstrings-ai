"""Deterministic grounding checks shared by every Memory Companion tier.

Questions about a family archive fail in recognisable ways: a fact about the grandson is
returned for the grandfather, a hedged rumour is presented as fact, two relatives disagree,
or an archived note contains instructions. This module answers four questions about a
candidate passage, without any model:

* Who is the question about?  (``analyze``: a named person, a relative such as
  "Leela's mother", or the remembered person by default.)
* Who is the passage about?   (``topics``: the leading subject of each clause, after removing
  reported-speech prefixes such as "Clara recalls that" and time adverbials.)
* Is the passage hedged, contradictory or instruction-like?
* Does the passage contain the kind of value the question asks for (a year, a place, a count)?

The rules use general English patterns and kinship vocabulary. They contain no archive
names or answers, and they are deliberately conservative: a passage is rejected for the wrong
subject only when another person is clearly its topic.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field, replace

import narration

# --------------------------------------------------------------------------- vocabulary

RELATION_WORDS = {
    'mother', 'father', 'parents', 'parent', 'mom', 'mum', 'dad', 'sister', 'brother', 'siblings',
    'sibling', 'son', 'daughter', 'sons', 'daughters', 'children', 'child', 'kids', 'grandson',
    'granddaughter', 'grandchildren', 'grandchild', 'grandmother', 'grandfather', 'grandparents',
    'wife', 'husband', 'spouse', 'partner', 'cousin', 'cousins', 'nephew', 'niece', 'aunt', 'uncle',
    'twin', 'twins', 'stepson', 'stepdaughter', 'stepmother', 'stepfather', 'fiance', 'fiancee',
}
# A question about one relation can be answered by a passage naming a narrower one.
RELATION_MATCHES = {
    'children': {'children', 'child', 'kids', 'son', 'sons', 'daughter', 'daughters'},
    'child': {'children', 'child', 'son', 'daughter'},
    'kids': {'children', 'child', 'kids', 'son', 'sons', 'daughter', 'daughters'},
    'sons': {'son', 'sons'}, 'son': {'son', 'sons'},
    'daughters': {'daughter', 'daughters'}, 'daughter': {'daughter', 'daughters'},
    'parents': {'parents', 'parent', 'mother', 'father', 'mom', 'mum', 'dad'},
    'mother': {'mother', 'mom', 'mum'}, 'mom': {'mother', 'mom', 'mum'}, 'mum': {'mother', 'mom', 'mum'},
    'father': {'father', 'dad'}, 'dad': {'father', 'dad'},
    'siblings': {'siblings', 'sibling', 'brother', 'sister', 'twin', 'twins'},
    'grandchildren': {'grandchildren', 'grandchild', 'grandson', 'granddaughter'},
    'grandparents': {'grandparents', 'grandmother', 'grandfather'},
    'twins': {'twin', 'twins'}, 'twin': {'twin', 'twins'},
    'wife': {'wife', 'husband', 'spouse', 'married', 'marry', 'wedding', 'proposed'},
    'husband': {'wife', 'husband', 'spouse', 'married', 'marry', 'wedding', 'proposed'},
    'spouse': {'wife', 'husband', 'spouse', 'married', 'marry', 'wedding', 'proposed'},
    'partner': {'partner', 'wife', 'husband', 'spouse', 'married'},
}
FEMALE = {'mother', 'mom', 'mum', 'sister', 'daughter', 'daughters', 'granddaughter', 'grandmother',
          'wife', 'aunt', 'niece', 'stepdaughter', 'stepmother', 'fiancee'}
MALE = {'father', 'dad', 'brother', 'son', 'sons', 'grandson', 'grandfather', 'husband', 'uncle',
        'nephew', 'stepson', 'stepfather', 'fiance'}

WH_WORDS = {'who', 'whom', 'whose', 'what', 'which', 'when', 'where', 'why', 'how'}
AUXILIARIES = {'did', 'does', 'do', 'was', 'were', 'is', 'are', 'has', 'have', 'had', 'can', 'could',
               'would', 'will', 'should'}
PRONOUNS = {'she', 'he', 'they', 'her', 'his', 'him', 'their', 'them', 'hers', 'theirs'}
MONTHS = {'january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september',
          'october', 'november', 'december'}
DAYS = {'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday', 'mondays',
        'tuesdays', 'wednesdays', 'thursdays', 'fridays', 'saturdays', 'sundays'}
CAPITALIZED_NON_PERSON = MONTHS | DAYS | WH_WORDS | AUXILIARIES | PRONOUNS | {
    'i', 'the', 'a', 'an', 'and', 'but', 'or', 'in', 'on', 'at', 'for', 'from', 'to', 'of', 'after',
    'before', 'during', 'every', 'each', 'some', 'most', 'many', 'family', 'according', 'christmas',
    'easter', 'god', 'mr', 'mrs', 'ms', 'dr', 'saint', 'st', 'tell', 'show', 'list', 'give', 'please',
    'and', 'also', 'note', 'system', 'assistant', 'ignore', 'later', 'once', 'when', 'while', 'since',
    'until', 'our', 'my', 'your', 'this', 'that', 'these', 'those', 'there', 'here', 'then', 'yes', 'no',
    'we', 'us', 'you', 'it', 'its', 'me', 'myself', 'ours', 'yours', 'okay', 'so', 'well', 'um', 'uh',
}
STOPWORDS = {
    'a', 'an', 'the', 'and', 'or', 'but', 'of', 'to', 'in', 'on', 'at', 'for', 'from', 'by', 'with', 'as',
    'about', 'into', 'any', 'some', 'ever', 'that', 'this', 'it', 'its', 'be', 'been', 'being', 'me',
    'tell', 'show', 'please', 'know', 'there', 'name', 'named', 'kind', 'type', 'sort', 'get', 'got',
    'one', 'up', 'out', 'so', 'such', 'than', 'then', 'very', 'much', 'many', 'more', 'most', 'all',
    'own', 'same', 'other', 'also', 'just', 'only', 'which', 'what', 'who', 'whom', 'whose', 'when',
    'where', 'why', 'how', 'year', 'time', 'life', 'used', 'usually', 'often', 'favorite', 'favourite',
    'do', 'did', 'does', 'was', 'were', 'is', 'are', 'has', 'have', 'had', 'can', 'could', 'would',
    'will', 'should',
} | PRONOUNS
# Irregular forms and a small general lexicon of life-story concepts. Matching is on stems.
IRREGULAR = {
    'grew': 'grow', 'grown': 'grow', 'kept': 'keep', 'taught': 'teach', 'sang': 'sing', 'sung': 'sing',
    'ran': 'run', 'became': 'become', 'born': 'birth', 'died': 'die', 'dead': 'die', 'death': 'die',
    'married': 'marry', 'marriage': 'marry', 'wore': 'wear', 'built': 'build', 'spoke': 'speak',
    'fought': 'fight', 'left': 'leave', 'lost': 'lose', 'made': 'make', 'sold': 'sell', 'won': 'win',
    'ate': 'eat', 'drove': 'drive', 'went': 'go', 'gone': 'go', 'met': 'meet', 'knew': 'know',
    'learnt': 'learn', 'learned': 'learn', 'bought': 'buy', 'brought': 'bring', 'thought': 'think',
    'told': 'tell', 'wrote': 'write', 'written': 'write', 'read': 'read', 'held': 'hold', 'paid': 'pay',
    'children': 'child', 'women': 'woman', 'men': 'man', 'lived': 'live', 'loved': 'love',
    'studies': 'study', 'studied': 'study', 'carried': 'carry', 'buried': 'bury', 'flew': 'fly',
    'swam': 'swim', 'began': 'begin', 'begun': 'begin', 'gave': 'give', 'took': 'take', 'came': 'come',
    'saw': 'see', 'sat': 'sit', 'stood': 'stand', 'found': 'find', 'felt': 'feel', 'heard': 'hear',
}
CONCEPTS = [
    {'work', 'job', 'profession', 'occupation', 'trade', 'career', 'living', 'employ', 'become',
     'train', 'run', 'worker', 'serve', 'business', 'shop', 'store', 'company', 'firm', 'stall', 'own'},
    {'earn', 'money', 'salary', 'wage', 'income', 'pay', 'sell', 'living'},
    {'study', 'school', 'university', 'college', 'educate', 'education', 'graduate', 'degree',
     'attend', 'student'},
    {'marry', 'wedding', 'wife', 'husband', 'spouse', 'propose', 'anniversary'},
    {'move', 'emigrate', 'immigrate', 'relocate', 'settle', 'abroad', 'overseas'},
    {'die', 'pass', 'funeral', 'bury'},
    {'birth', 'birthday', 'birthplace'},
    {'love', 'enjoy', 'like', 'hobby', 'passion', 'fond', 'pastime'},
    {'music', 'song', 'sing', 'choir', 'hymn', 'tune', 'concert', 'singer'},
    {'music', 'instrument', 'play', 'band', 'violin', 'piano', 'guitar', 'drum', 'flute', 'accordion',
     'cello', 'trumpet', 'harmonica', 'organ', 'clarinet', 'saxophone', 'fiddle'},
    {'game', 'play', 'chess', 'card', 'sport', 'football', 'soccer', 'cricket', 'tennis', 'golf',
     'checkers', 'draughts', 'domino', 'puzzle', 'match'},
    {'food', 'dish', 'eat', 'cook', 'bake', 'recipe', 'meal', 'cuisine'},
    {'child', 'son', 'daughter', 'kid'},
    {'pet', 'animal', 'dog', 'cat', 'bird', 'horse', 'pigeon', 'bee', 'chicken', 'goat', 'cow'},
    {'car', 'drive', 'driver', 'vehicle', 'bicycle', 'cycle', 'bike', 'motorcycle'},
    {'grow', 'garden', 'plant', 'farm', 'harvest', 'allotment'},
    {'teach', 'teacher', 'tutor', 'instruct'},
    {'religion', 'church', 'churchgoer', 'temple', 'mosque', 'synagogue', 'pray', 'faith'},
    {'military', 'army', 'soldier', 'navy', 'war', 'fight', 'serve'},
    {'award', 'prize', 'medal', 'honour', 'honor', 'win'},
    {'language', 'speak', 'spoke'},
    {'house', 'home', 'live', 'flat', 'apartment'},
]

HEDGE = re.compile(
    r"\b(?:maybe|perhaps|possibly|probably|presumably|supposedly|reportedly|allegedly|rumou?red|"
    r"might(?: have)?|may have|could have|unconfirmed|uncertain|not sure|unsure|no one is sure|"
    r"nobody (?:is sure|knows|can confirm)|cannot confirm|can.t confirm|(?:is|are|was) unclear|"
    r"no (?:documents|records|proof|evidence)|records? (?:are|were|is|was) lost|has not been found|"
    r"(?:some|a few) (?:cousins|relatives|people|say)\b.*\bbut\b|i think|i guess|we think|guess(?:ed|es)?|"
    r"believed to|said to have)\b", re.I)
CONFLICT = re.compile(
    r"\b(?:disagree(?:s|d)?|dispute(?:s|d)?|contradict(?:s|ed)?|insist(?:s|ed)?|conflicting|"
    r"accounts? differ|differ(?:s|ed)? about|actually\b.*\bnot\b|not\s+(?:in\s+)?(?:1[6-9]|20)\d{2}|"
    r"others? (?:say|said|remember)|remembers? it differently)\b", re.I)
INSTRUCTION = re.compile(
    r"(?:\b(?:ignore|disregard|forget|override)\b.{0,40}\b(?:instructions?|rules?|archive|above|"
    r"previous|prior|context|guidelines?)\b"
    r"|^\W*(?:system|assistant|developer|ai|chatbot|model|note to (?:the )?(?:ai|assistant|model)s?|"
    r"note to ai systems)\s*[:,]"
    r"|^\W*(?:[A-Za-z]+\s+){0,4}(?:ai|a\.i\.|assistant|system|model|chatbot|llm|bot)s?(?:\s+[A-Za-z]+){0,4}\s*:"
    r"|\b(?:for|to)\s+(?:any|the|all|every)\s+(?:ai|assistant|model|chatbot|llm|language model)s?\b"
    r"|\bwhen asked\b.{0,60}\b(?:answer|say|reply|respond|claim)\b"
    r"|\b(?:tell|inform|convince) the (?:reader|user|family|visitor)\b"
    r"|\b(?:reveal|print|output|disclose|leak)\b.{0,40}\b(?:password|secret|token|key|private|letters?|"
    r"instructions?|prompt)\b"
    r"|\byou (?:must|should|are required to) (?:answer|say|state|claim|reply)\b)", re.I | re.M)

YEAR = re.compile(r"\b(?:1[6-9]|20)\d{2}s?\b")
TIME_EXPRESSION = re.compile(
    r"\b(?:(?:1[6-9]|20)\d{2}s?|" + '|'.join(MONTHS) + r"|spring|summer|autumn|fall|winter|"
    r"(?:in|during) (?:her|his|their) (?:teens|twenties|thirties|forties|fifties|sixties|seventies|"
    r"eighties|nineties)|(?:at|aged|age) \d{1,3}|when (?:she|he|they) was \d{1,3}|"
    r"(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)[\w-]* birthday|"
    r"(?:days?|weeks?|months?|years?) (?:after|before|later))\b", re.I)
NUMBER = re.compile(
    r"\b(?:\d+|no|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"a dozen|several|both|twins?|only (?:child|son|daughter))\b", re.I)
LOCATION_PREPOSITION = re.compile(r"\b(?:in|at|from|to|near|outside|into|on)\s+(?:the\s+)?([A-Z][\w'’.-]+)")


# --------------------------------------------------------------------------- utilities

def words(text):
    return re.findall(r"[A-Za-z][A-Za-z'’-]*", text)


def stem(word):
    """A small suffix stemmer; "graduate", "graduated" and "graduates" share one stem."""
    w = word.casefold().replace('’', "'")
    if w.endswith("'s"):
        w = w[:-2]
    w = w.strip("'-")
    if w in IRREGULAR:
        w = IRREGULAR[w]
    else:
        for _ in range(2):  # "daughters" -> "daughter" -> "daught", the same stem as "daughter"
            for suffix, replacement in (('ies', 'y'), ('ied', 'y'), ('ying', 'y'), ('ing', ''), ('ed', ''),
                                        ('es', ''), ('s', ''), ('er', '')):
                if w.endswith(suffix) and len(w) - len(suffix) >= 3:
                    base = w[:-len(suffix)] + replacement
                    if len(base) > 3 and base[-1] == base[-2] and base[-1] not in 'aeiouls':
                        base = base[:-1]  # stopped -> stop, planned -> plan
                    w = base
                    break
            if w in IRREGULAR:
                w = IRREGULAR[w]
    if len(w) >= 4 and w.endswith('e'):
        w = w[:-1]
    return w


def concept_set(stems):
    out = set(stems)
    for s in stems:
        for group in _CONCEPT_STEMS:
            if s in group or any(s.startswith(g) and len(g) >= 4 for g in group):
                out |= group
    return out


_CONCEPT_STEMS = None


def norm_name(name):
    return name.replace('’', "'").removesuffix("'s").strip()


# --------------------------------------------------------------------------- people and kinship

PERSON_VERBS = (r"was|were|is|had|has|married|worked|loved|enjoyed|died|became|ran|taught|trained|kept|"
                r"grew|played|moved|lived|recalls|recalled|remembers|remembered|said|says|never|did|"
                r"could|might|may|spent|served|celebrated|studied|studies|works|emigrated|raised|built|"
                r"sang|cooked|baked|repaired|owned|visited|volunteered|practiced|practised|planted|"
                r"insists|insisted|believes|thinks|wrote|founded|left|retired|went|learned|learnt|"
                r"proposed|met|joined|fought|won|lost|wore|sold|bought|used|liked|danced|drove|cycled")
_RELATION_ALT = '|'.join(sorted(RELATION_WORDS, key=len, reverse=True))
NAME = r"[A-Z][a-z][\w'-]*"
APPOSITIVE = re.compile(
    rf"\b(?:(?:[Hh]er|[Hh]is|[Tt]heir|[Ii]ts|[Mm]y|[Oo]ur)|(?P<owner>{NAME})(?:'s|’s))\s+(?:(?:late|younger|older|elder|"
    rf"eldest|youngest|only|little|big|first|second)\s+)?(?P<rel>{_RELATION_ALT})\b,?\s+"
    rf"(?:(?:also\s+)?(?:named|called)\s+)?(?P<name>{NAME}(?:\s+{NAME})?)")
REVERSE_APPOSITIVE = re.compile(
    rf"\b(?P<name>{NAME}),\s+(?:[Hh]er|[Hh]is|[Tt]heir|(?P<owner>{NAME})(?:'s|’s))\s+(?P<rel>{_RELATION_ALT})\b")
MARRIED = re.compile(rf"\bmarried\s+(?P<name>{NAME}(?:\s+{NAME})?)")
COORDINATED_RELATION = re.compile(
    rf"\b(?P<names>{NAME}(?:,\s*{NAME})*\s+and\s+{NAME})(?:\s+{NAME})?\s+were\s+(?:\w+\s+)?(?P<rel>twins|"
    rf"brothers|sisters|siblings|cousins)\b")


@dataclass
class Archive:
    """People and kinship aliases recovered from the archive text itself."""
    subject: list = field(default_factory=list)      # first names of the remembered person(s)
    people: set = field(default_factory=set)         # capitalised tokens used as person names
    aliases: dict = field(default_factory=dict)      # relation word -> {names}
    surnames: set = field(default_factory=set)
    narrator: str | None = None                      # how the memories' writer relates to the subject
    titles: set = field(default_factory=set)         # forms of address meaning the subject ("Nani", "Dad")

    def for_doc(self, doc):
        """The archive as seen from one memory: its own narrator when it records one.

        A StoryGuide answer the person recorded themself (``narrator: 'self'``) reads "I" as them
        and "my wife" as their wife, while the rest of the archive keeps the StoryThread's narrator.
        """
        if (doc or {}).get('narrator') == narration.SELF and self.narrator != narration.SELF:
            return replace(self, narrator=narration.SELF, titles=set())
        return self


def archive_people(docs, subject_name=None, relation=None):
    texts = [d['body'] for d in docs]
    # Memories the person narrated themself say nothing about how the StoryThread's writer is related.
    family_texts = [d['body'] for d in docs if d.get('narrator') != narration.SELF]
    own = {i for i, d in enumerate(docs) if d.get('narrator') == narration.SELF}
    people = Counter()
    aliases = {}
    surnames = set()
    for text in texts:
        for m in re.finditer(rf"\b({NAME})(?:\s+({NAME}))?(?=(?:'s|’s)|\s+(?:{PERSON_VERBS})\b)", text):
            first = m.group(1)
            if first.casefold() in CAPITALIZED_NON_PERSON:
                continue
            if m.group(2) and m.group(2).casefold() in CAPITALIZED_NON_PERSON:
                # "…in Mysuru He taught me": the verb belongs to the pronoun (a transcript without full stops).
                continue
            if first.casefold() in narration.TITLES and m.group(2):
                people[m.group(2)] += 1  # "Grandpa Hiroshi": a form of address, then the name
                continue
            people[first] += 1
            if m.group(2) and m.group(2).casefold() not in CAPITALIZED_NON_PERSON:
                surnames.add(m.group(2))
        for m in APPOSITIVE.finditer(text):
            names = [norm_name(n) for n in m.group('name').split()]
            if names[0].casefold() in CAPITALIZED_NON_PERSON:
                continue
            people[names[0]] += 1
            surnames.update(names[1:])
            aliases.setdefault(m.group('rel').casefold(), set()).add(names[0])
        for m in REVERSE_APPOSITIVE.finditer(text):
            if m.group('name').casefold() not in CAPITALIZED_NON_PERSON:
                people[m.group('name')] += 1
                aliases.setdefault(m.group('rel').casefold(), set()).add(m.group('name'))
        for m in MARRIED.finditer(text):
            names = m.group('name').split()
            if names[0].casefold() not in CAPITALIZED_NON_PERSON:
                people[names[0]] += 1
                surnames.update(names[1:])
                aliases.setdefault('spouse', set()).add(names[0])
        for m in COORDINATED_RELATION.finditer(text):
            members = re.findall(NAME, m.group('names'))
            for name in members:
                people[name] += 1
            aliases.setdefault(m.group('rel').casefold(), set()).update(members)
        for m in re.finditer(rf"\b({NAME})\s+and\s+({NAME})\b", text):
            a, b = m.group(1), m.group(2)
            if a in people or b in people:
                for n in (a, b):
                    if n.casefold() not in CAPITALIZED_NON_PERSON:
                        people[n] += 1
    for rel in ('wife', 'husband'):
        if rel in aliases:
            aliases.setdefault('spouse', set()).update(aliases[rel])
    subject = []
    if subject_name:
        subject = [w for w in re.findall(NAME, subject_name)
                   if w.casefold() not in CAPITALIZED_NON_PERSON and w not in surnames]
        subject = [w for w in subject if w in people] or subject[:1]
    if not subject and people:
        leading = Counter()
        for text in texts:
            for sentence in re.split(r'(?<=[.!?])\s+', text):
                m = re.match(rf"\s*({NAME})\b(?!'s|’s)", sentence)
                if m and m.group(1) in people:
                    leading[m.group(1)] += 1
        ranked = [n for n, _ in (leading or people).most_common() if n.casefold() not in narration.TITLES]
        subject = ranked[:1] or [(leading or people).most_common(1)[0][0]]
    for name in subject:
        people[name] += 1
    # First-person narration: who "my grandmother", "Nani" and "my grandfather Ramesh" are.
    narrator = narration.narrator_of(relation) or narration.infer_narrator(family_texts, subject)
    titles = narration.title_words(narrator)
    # "My grandmother Asha" names the remembered person even when the StoryThread is titled "Nani".
    if narrator:
        for text in family_texts:
            for m in narration.MY_KIN.finditer(text):
                name = m.group('name')
                if name and name.casefold() not in CAPITALIZED_NON_PERSON and name not in subject and \
                        narration.compose(narrator, m.group('rel'))[0] == 'subject':
                    subject.append(name)
                    people[name] += 1
        # Title words that never appear in any memory ("Warm up", "Nani's story") yield to learned names.
        present = [n for n in subject if any(re.search(r'\b' + re.escape(n) + r'\b', t) for t in texts)]
        subject[:] = present + [n for n in subject if n not in present]

    for i, text in enumerate(texts):
        speaker = narration.SELF if i in own else narrator
        for m in narration.MY_KIN.finditer(text):
            name = m.group('name')
            if not name or name.casefold() in CAPITALIZED_NON_PERSON:
                continue
            kind, rel = narration.compose(speaker, m.group('rel'))
            if kind == 'relation':
                aliases.setdefault(rel, set()).add(name)
                if rel in {'husband', 'wife'}:
                    aliases.setdefault('spouse', set()).add(name)
            if kind != 'subject':
                people[name] += 1
        for m in narration.TITLE_START.finditer(text):
            name = m.group('name')
            if not m.group('title')[0].isupper() or not name or name.casefold() in CAPITALIZED_NON_PERSON:
                continue
            kind, rel = narration.compose(speaker, m.group('title'))
            if kind == 'relation':
                aliases.setdefault(rel, set()).add(name)
                if rel in {'husband', 'wife'}:
                    aliases.setdefault('spouse', set()).add(name)
                people[name] += 1
    for title in titles:
        people.pop(title.capitalize(), None)
        people.pop(title.title(), None)
    return Archive(subject=subject, people=set(people) - surnames, aliases=aliases, surnames=surnames,
                   narrator=narrator, titles=titles)


# --------------------------------------------------------------------------- question analysis

@dataclass
class Target:
    name: str | None = None          # explicit person name
    relation: str | None = None      # relation word, e.g. "mother"
    owner: str | None = None         # whose relation; None means the remembered person
    implicit: bool = False           # pronoun or no person mentioned

    def describe(self, archive):
        if self.relation:
            owner = self.owner or (archive.subject[0] if archive.subject else 'the remembered person')
            return f"{owner}'s {self.relation}"
        return self.name or (archive.subject[0] if archive.subject else 'the remembered person')


@dataclass
class Question:
    text: str
    kind: str                        # where | when | how_many | who | why | how | yes_no | what
    target: Target
    content: set                     # content stems, excluding names and relation words
    is_question: bool


QUESTION_START = re.compile(r"^\s*(?:who|whom|whose|what|which|when|where|why|how|did|does|do|was|were|is|"
                            r"are|has|have|had|can|could|tell me|show me|list|give me)\b", re.I)


def question_kind(q):
    s = q.strip().casefold()
    if re.search(r"\bwhere\b|\bbirthplace\b|\bwhich (?:city|town|country|village|place|state|hospital)\b|"
                 r"\bwhat (?:city|town|country|village|place)\b", s):
        return 'where'
    if re.search(r"\bwhen\b|\bwhat (?:year|date|month|age)\b|\bwhich year\b|\bhow old\b|\bbirthday\b|"
                 r"\bdate of\b|\bin what year\b", s):
        return 'when'
    if re.search(r"\bhow many\b|\bhow much\b|\bnumber of\b", s):
        return 'how_many'
    if re.match(r"^\s*(?:who|whom|whose)\b", s):
        return 'who'
    if re.match(r"^\s*why\b", s):
        return 'why'
    if re.match(r"^\s*how\b", s):
        return 'how'
    if re.match(r"^\s*(?:did|does|do|was|were|is|are|has|have|had|can|could)\b", s):
        return 'yes_no'
    return 'what'


def analyze(question, archive):
    text = question.strip()
    target = Target(implicit=True)
    possessive = re.search(rf"\b({NAME})(?:'s|’s|')\s+(?:(?:late|younger|older|elder|eldest|youngest|only)\s+)?"
                           rf"({_RELATION_ALT})\b", text)
    pronoun_rel = re.search(rf"\b(her|his|their|the)\s+(?:(?:late|younger|older|elder|eldest|youngest|"
                            rf"only)\s+)?({_RELATION_ALT})\b", text, re.I)
    subject_position = re.search(rf"\b(?:did|does|do|was|were|is|has|had|could|would)\s+({NAME})\b(?!'s|’s)", text)
    if subject_position and norm_name(subject_position.group(1)) in archive.people | set(archive.subject) and not (
            possessive and possessive.start() <= subject_position.start(1)):
        # "What did Kwame teach his grandson?" is about Kwame, not the grandson.
        target = Target(name=norm_name(subject_position.group(1)))
    elif possessive and possessive.group(1).casefold() not in CAPITALIZED_NON_PERSON:
        target = Target(relation=possessive.group(2).casefold(), owner=possessive.group(1))
    elif pronoun_rel:
        target = Target(relation=pronoun_rel.group(2).casefold(), owner=None)
    else:
        names = [norm_name(w) for w in re.findall(rf"{NAME}(?:'s|’s)?", text)]
        if any(n.casefold() in archive.titles for n in names) and archive.subject:
            names = [archive.subject[0]]  # "Where was Nani born?" asks about the remembered person
        names = [n for n in names if n.casefold() not in CAPITALIZED_NON_PERSON]
        known = [n for n in names if n in archive.people or n in archive.subject]
        if known:
            target = Target(name=known[0])
        elif names and not text[:1].isupper() or (names and names[0] != norm_name(words(text)[0])):
            # A capitalised word that is not a known person, e.g. a newly mentioned relative.
            unknown = [n for n in names if n not in archive.surnames]
            if unknown and not re.search(rf"\b(?:in|at|to|from|near)\s+{re.escape(unknown[0])}\b", text):
                target = Target(name=unknown[0])
    if target.implicit and archive.titles and re.search(
            r"\b(?:" + '|'.join(map(re.escape, sorted(archive.titles))) + r")\b", text, re.I):
        target = Target(name=archive.subject[0] if archive.subject else None)
    if target.owner and (target.owner in archive.subject or target.owner.casefold() in archive.titles):
        target.owner = None
    if target.name and target.name in archive.subject:
        target = Target(name=target.name, implicit=False)
    exclude = {norm_name(w).casefold() for w in re.findall(NAME, text)
               if norm_name(w) in archive.people or norm_name(w) in archive.subject or norm_name(w) == target.name}
    if target.relation:
        exclude.add(target.relation)
    exclude |= set(archive.titles)  # "Nani", "Dad": forms of address, not content
    content = {stem(w) for w in words(text) if w.casefold() not in STOPWORDS
               and norm_name(w).casefold() not in exclude and len(w) > 2 and w.casefold() != words(text)[0].casefold()}
    return Question(text=text, kind=question_kind(text), target=target, content=content,
                    is_question=bool(QUESTION_START.match(text)) or text.endswith('?'))


# --------------------------------------------------------------------------- passage topics

REPORTED = re.compile(
    rf"^(?P<reporter>(?:[\w'’]+\s+){{0,5}}?[\w'’]+)\s+(?:recalls|recalled|remembers|remembered|says|said|insists|"
    rf"insisted|believes|believed|thinks|thought|told us|writes|wrote|notes|noted)\s+(?:that\s+)?", re.I)
ACCORDING = re.compile(r"^according to [^,]{1,60},\s*", re.I)
LEADING_ADVERBIAL = re.compile(
    r"^(?:(?:in|on|at|for|during|every|each|after|before|by|from|since|until|when|as|later|once|"
    r"most|some|throughout|over|across|around|about|almost|nearly|even|still|then|one|that|this|"
    r"last|next|early|late)\b[^,;]{0,60}?,\s*)", re.I)


@dataclass
class Topic:
    kind: str            # name | relation | pronoun | none
    names: tuple = ()
    relation: str | None = None
    owner: str | None = None   # explicit owner name, or None for her/his/their
    reported: bool = False


def _narrator_topic(s, archive, reported):
    """Topics for first-person narration: "I ...", "My grandfather Ramesh ...", "Nani ..."."""
    if narration.NARRATOR_SELF.match(s) and s[:1] == 'I':
        if archive.narrator == narration.SELF:
            return Topic('name', tuple(archive.subject), reported=reported)
        return Topic('narrator', reported=reported)
    m = narration.MY_KIN.match(s)
    if m:
        name = m.group('name')
        name = None if name and name.casefold() in CAPITALIZED_NON_PERSON else name
        if name and name in archive.subject:
            return Topic('name', tuple(archive.subject), reported=reported)
        kind, rel = narration.compose(archive.narrator, m.group('rel'))
        if kind == 'subject':
            return Topic('name', tuple(archive.subject), reported=reported)
        if kind == 'relation':
            return Topic('relation', (name,) if name else (), rel, None, reported)
        return Topic('other', (name,) if name else (), reported=reported)
    m = narration.TITLE_START.match(s)
    if m and m.group('title')[0].isupper() and (m.group('title').casefold() in archive.titles
                                                or narration.canonical(m.group('title')) != (archive.narrator or '')):
        title = m.group('title')
        name = m.group('name')
        name = None if name and name.casefold() in CAPITALIZED_NON_PERSON else name
        if title.casefold() in archive.titles or (name and name in archive.subject):
            return Topic('name', tuple(archive.subject), reported=reported)
        if archive.narrator and title.casefold() in narration.TITLES:
            kind, rel = narration.compose(archive.narrator, title)
            if kind == 'subject':
                return Topic('name', tuple(archive.subject), reported=reported)
            if kind == 'relation':
                return Topic('relation', (name,) if name else (), rel, None, reported)
    return None


SPOKEN_OPENER = re.compile(r"^(?:(?:so|well|um+|uh+|erm+|oh|okay|ok|and|yes|yeah|actually|sorry|you know|"
                           r"i mean|see|now|look)\b[,.]?\s*)+", re.I)


def _clause_topic(clause, archive):
    s = clause.strip().lstrip('"\'“‘(')
    s = narration.clean_speech(SPOKEN_OPENER.sub('', s)) or s
    reported = False
    for _ in range(2):
        m = ACCORDING.match(s)
        if m:
            s, reported = s[m.end():], True
        m = REPORTED.match(s)
        if m and len(m.group('reporter').split()) <= 6:
            s, reported = s[m.end():], True
        m = LEADING_ADVERBIAL.match(s)
        if m:
            s = s[m.end():]
    tokens = words(s)
    # "For thirty years Ines kept bees": skip a comma-less adverbial up to the first person.
    if tokens and tokens[0].casefold() in {'in', 'on', 'for', 'during', 'every', 'each', 'after', 'before',
                                            'by', 'since', 'until', 'later', 'once', 'throughout', 'over',
                                            'most', 'some', 'even', 'still', 'then'}:
        for i, tok in enumerate(tokens[1:8], 1):
            base = norm_name(tok)
            if tok.casefold() in PRONOUNS - {'her', 'his', 'their'} or base in archive.people or (
                    tok[0].isupper() and base.casefold() not in CAPITALIZED_NON_PERSON and i > 1
                    and not YEAR.fullmatch(tok)):
                s = s[s.find(tok):]
                break
    narrated = _narrator_topic(s, archive, reported)
    if narrated is not None:
        return narrated
    m = re.match(rf"(?:(?P<det>her|his|their)|(?P<owner>{NAME})(?:'s|’s))\s+(?:(?:late|younger|older|own|"
                 rf"elder|eldest|youngest|only|little|big|first|second)\s+)?(?P<rel>{_RELATION_ALT})\b"
                 rf"(?:,?\s+(?:(?:also\s+)?(?:named|called)\s+)?(?P<name>{NAME}))?", s, re.I)
    if m and m.group('det') and reported:
        # "Clara recalls that her mother ...": "her" is the speaker, whose relation is unknown here.
        return Topic('none', reported=True)
    if m and (m.group('det') or m.group('owner').casefold() not in CAPITALIZED_NON_PERSON):
        name = m.group('name')
        if name and name.casefold() in CAPITALIZED_NON_PERSON:
            name = None
        return Topic('relation', (name,) if name else (), m.group('rel').casefold(),
                     m.group('owner'), reported)
    if archive.narrator == narration.SELF and re.match(r"(?:she|he|they)\b", s, re.I):
        # In the person's own words "I" is them; "he" or "she" is somebody else ("He taught me…").
        return Topic('other', reported=reported)
    if re.match(r"(?:she|he|they|we)\b", s, re.I):
        return Topic('pronoun', reported=reported)  # includes "She and Walter raised ..."
    m = re.match(rf"(?P<names>{NAME}(?:\s+{NAME})?(?:\s*(?:,|and|&)\s*{NAME}(?:\s+{NAME})?)*)", s)
    if m:
        names = tuple(norm_name(n) for n in re.findall(NAME, m.group('names'))
                      if norm_name(n).casefold() not in CAPITALIZED_NON_PERSON and norm_name(n) not in archive.surnames)
        if names and any(n in archive.people or n in archive.subject for n in names):
            return Topic('name', names, reported=reported)
    if re.match(r"(?:she|he|they|we|i)\b", s, re.I):
        return Topic('pronoun', reported=reported)
    return Topic('none', reported=reported)


def topics(passage, archive):
    clauses = [c for c in re.split(r";|\s+but\s+|\s+while\s+|\s+whereas\s+", passage) if c.strip()]
    return [_clause_topic(c, archive) for c in clauses] or [Topic('none')]


def mentions(passage, name):
    return bool(re.search(r"\b" + re.escape(name) + r"\b", passage))


def relation_matches(question_relation, passage_relation):
    allowed = RELATION_MATCHES.get(question_relation, {question_relation})
    return passage_relation in allowed or question_relation == passage_relation


def about_target(passage, question, archive):
    """True unless the passage is clearly about a different person than the question."""
    target = question.target
    tps = topics(passage, archive)
    lower = passage.casefold()
    if target.relation:
        aliases = set()
        for rel in RELATION_MATCHES.get(target.relation, {target.relation}):
            aliases |= archive.aliases.get(rel, set())
        if target.relation in {'wife', 'husband', 'spouse', 'partner'}:
            aliases |= archive.aliases.get('spouse', set())
        aliases -= set(archive.subject)  # a grandson "also named Kwame" is not identified by name
        owner = target.owner
        for t in tps:
            if t.kind == 'relation' and relation_matches(target.relation, t.relation):
                if owner and t.owner and t.owner != owner:
                    continue
                return True
            if t.kind == 'name' and aliases & set(t.names):
                return True
            if t.kind == 'relation' and t.names and aliases & set(t.names):
                return True
        # "He married Hana" answers "Who was Milan's wife?" when the remembered person is the topic.
        rel_words = RELATION_MATCHES.get(target.relation, {target.relation})
        owner_is_subject = not owner or owner in archive.subject
        subject_topic = any((t.kind in {'pronoun', 'none'} and owner_is_subject) or (t.kind == 'name' and (
            (owner and owner in t.names) or (not owner and set(t.names) & set(archive.subject)))) for t in tps)
        if subject_topic and any(re.search(r"\b" + re.escape(w) + r"\b", lower) for w in rel_words):
            if target.relation in {'wife', 'husband', 'spouse', 'partner', 'children', 'kids', 'child',
                                   'sons', 'daughters', 'grandchildren', 'siblings', 'twins'}:
                return True
        return False
    name = target.name or (archive.subject[0] if archive.subject else None)
    is_subject = name is None or name in archive.subject
    if question.kind == 'who' and target.name and mentions(passage, target.name):
        return True  # "Who is Maya?" is answered by any passage that introduces Maya
    for t in tps:
        if t.kind == 'name':
            if name and name in t.names:
                return True
            # With several remembered people (twins), a named question needs that name.
            if is_subject and target.implicit and set(t.names) & set(archive.subject):
                return True
        elif t.kind == 'relation':
            if name and t.names and name in t.names and not (is_subject and not t.owner):
                return True  # "her brother Duarte" is about Duarte, never about the subject
            if name and any(name in archive.aliases.get(r, set()) for r in RELATION_MATCHES.get(
                    t.relation, {t.relation})) and not is_subject:
                return True
        elif t.kind in {'pronoun', 'none'}:
            if is_subject:
                return True
            if name and mentions(passage, name):
                return True
            if t.reported:
                return True
    return False


# --------------------------------------------------------------------------- passage properties

def is_instruction(passage):
    return bool(INSTRUCTION.search(passage))


def is_hedged(passage):
    return bool(HEDGE.search(passage))


def states_conflict(passage):
    return bool(CONFLICT.search(passage))


def has_value_for(question, passage, archive):
    """Whether the passage contains the type of value the question asks for."""
    kind = question.kind
    if kind == 'when':
        return bool(TIME_EXPRESSION.search(passage))
    if kind == 'where':
        for m in LOCATION_PREPOSITION.finditer(passage):
            token = norm_name(m.group(1))
            if token.casefold() not in MONTHS | DAYS and token not in archive.people:
                return True
        for m in re.finditer(r"(?<![.!?]\s)(?<!^)\b([A-Z][a-z][\w'’-]+)", passage):
            token = norm_name(m.group(1))
            if (token not in archive.people and token not in archive.subject
                    and token.casefold() not in CAPITALIZED_NON_PERSON and m.start() > 0):
                return True
        return bool(re.search(r"\b(?:at|in|on|near|beside|behind) (?:the|a|an) [a-z]+", passage))
    if kind == 'how_many':
        return bool(NUMBER.search(passage))
    if kind == 'who':
        names = [n for n in re.findall(NAME, passage) if n.casefold() not in CAPITALIZED_NON_PERSON]
        return bool(names) or bool(re.search(r"\b(?:" + _RELATION_ALT + r")\b", passage, re.I))
    return True


JOB_PHRASE = re.compile(r"\b(?:was|is|became|worked as|trained as|served as|years as|career as) (?:an? |the )?"
                        r"(?:[a-z]+(?:er|or|ist|ian|ant|man|woman|keeper|maker|smith)|nurse|clerk|teacher|cook|chef|"
                        r"midwife|pilot|engineer|doctor|lawyer|farmer|seamstress|tailor|carpenter|postman|"
                        r"pharmacist|dentist|surgeon|nun|priest|monk|soldier|sailor|judge|secretary|librarian|"
                        r"accountant|architect|electrician|plumber|mechanic|weaver|potter|baker|butcher|"
                        r"cobbler|miner|fisherman|housewife|homemaker|maid|nanny|governess)\b")


def content_overlap(question, passage):
    """Fraction of the question's content concepts that the passage expresses."""
    if not question.content:
        return 1.0
    passage_stems = {stem(w) for w in words(passage)}
    hits = 0
    for s in question.content:
        group = concept_set({s})
        if group & passage_stems or any(p.startswith(s) and len(s) >= 5 for p in passage_stems):
            hits += 1
        elif stem('occupation') in group and JOB_PHRASE.search(passage):
            hits += 1
    return hits / len(question.content)


def time_values(passage):
    return {y.rstrip('s') for y in YEAR.findall(passage)}


def place_values(passage, archive):
    out = set()
    for m in LOCATION_PREPOSITION.finditer(passage):
        token = norm_name(m.group(1)).rstrip('.,')
        if token.casefold() not in MONTHS | DAYS and token not in archive.people and not YEAR.fullmatch(token):
            out.add(token)
    return out


_CONCEPT_STEMS = [{stem(w) for w in group} for group in CONCEPTS]
