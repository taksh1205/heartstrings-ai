"""First-person family narration: who "I", "my grandfather" and "Dad" refer to.

Family memories are usually written by a relative: "My grandmother Kamala was born in Jaipur",
"Dad spent thirty years as an engineer", "I was born in 1991". The StoryThread records how the
narrator relates to the remembered person (the ``relation`` field, e.g. "Grandmother"). From that,
kinship composition maps every narrator-relative phrase onto the remembered person:

    subject = narrator's grandmother
      "my grandmother" / "Nani" / "Grandma Kamala"   -> the remembered person
      "my grandfather Ramesh"                          -> her spouse
      "my mother"                                      -> her daughter
      "I"                                              -> her grandchild (never the subject)

Without a relation field, the narrator's relation is inferred from phrases such as
"my grandmother Kamala" or "Grandpa Hiroshi" that put a kinship title next to the subject's name.
"""
from __future__ import annotations

import re

# Informal and multilingual forms of address, mapped to a canonical relation.
TITLES = {
    'dad': 'father', 'daddy': 'father', 'papa': 'father', 'pa': 'father', 'pop': 'father', 'pops': 'father',
    'father': 'father', 'appa': 'father', 'abba': 'father', 'baba': 'father', 'pitaji': 'father',
    'mom': 'mother', 'mum': 'mother', 'mommy': 'mother', 'mummy': 'mother', 'mama': 'mother', 'ma': 'mother',
    'mother': 'mother', 'amma': 'mother', 'ammi': 'mother', 'maa': 'mother', 'mamma': 'mother',
    'grandpa': 'grandfather', 'grandad': 'grandfather', 'granddad': 'grandfather', 'gramps': 'grandfather',
    'grandfather': 'grandfather', 'opa': 'grandfather', 'abuelo': 'grandfather', 'nonno': 'grandfather',
    'nanaji': 'grandfather', 'dadaji': 'grandfather', 'dada': 'grandfather', 'lolo': 'grandfather',
    'jiji': 'grandfather', 'grandpapa': 'grandfather', 'pepe': 'grandfather',
    'grandma': 'grandmother', 'granny': 'grandmother', 'gran': 'grandmother', 'nan': 'grandmother',
    'nanna': 'grandmother', 'grandmother': 'grandmother', 'oma': 'grandmother', 'abuela': 'grandmother',
    'nonna': 'grandmother', 'nani': 'grandmother', 'dadi': 'grandmother', 'lola': 'grandmother',
    'babcia': 'grandmother', 'babushka': 'grandmother', 'bubbe': 'grandmother',
    'grandmama': 'grandmother', 'obaachan': 'grandmother', 'ojiichan': 'grandfather',
    'husband': 'husband', 'wife': 'wife', 'brother': 'brother', 'sister': 'sister',
    'son': 'son', 'daughter': 'daughter', 'uncle': 'uncle', 'aunt': 'aunt', 'auntie': 'aunt',
}
FEMALE_SUBJECT = {'mother', 'grandmother', 'wife', 'sister', 'daughter', 'aunt'}
_TITLE_ALT = '|'.join(sorted(TITLES, key=len, reverse=True))
_KIN = ('mother|father|parents|grandmother|grandfather|grandparents|brother|sister|siblings|son|daughter|'
        'children|kids|uncle|aunt|auntie|cousin|husband|wife|grandson|granddaughter|grandchildren|'
        'nephew|niece|stepmother|stepfather|in-laws|mom|mum|dad|grandma|grandpa|nani|dadi|nana|nanaji|dadaji')


def canonical(word):
    """Canonical relation for a kinship word or form of address ("Nani" -> "grandmother")."""
    if not word:
        return None
    w = word.casefold().strip().rstrip('s') if word.casefold() not in {'parents', 'siblings', 'children'} else word.casefold()
    return TITLES.get(w) or TITLES.get(word.casefold()) or (w if w else None)


def compose(narrator_relation, phrase_relation):
    """How "my <phrase_relation>" relates to the remembered person.

    Returns ``('subject', None)`` when the phrase names the remembered person,
    ``('relation', <relation word from the subject's point of view>)`` for their relatives, and
    ``('other', None)`` when the relationship cannot be determined safely.
    """
    n = canonical(narrator_relation)
    p = canonical(phrase_relation)
    if not n or not p:
        return ('other', None)
    if p == n:
        return ('subject', None)
    female = n in FEMALE_SUBJECT
    spouse = 'husband' if female else 'wife'
    if n in {'mother', 'father'}:
        table = {'mother': ('relation', spouse), 'father': ('relation', spouse),
                 'brother': ('relation', 'son'), 'sister': ('relation', 'daughter'),
                 'siblings': ('relation', 'children'), 'son': ('relation', 'grandson'),
                 'daughter': ('relation', 'granddaughter'), 'children': ('relation', 'grandchildren'),
                 'grandmother': ('relation', 'mother'), 'grandfather': ('relation', 'father')}
        # "my grandmother" is only the subject's mother if she is on the subject's side; unknown.
        table.pop('grandmother'); table.pop('grandfather')
        return table.get(p, ('other', None))
    if n in {'grandmother', 'grandfather'}:
        table = {'grandmother': ('relation', spouse), 'grandfather': ('relation', spouse),
                 'mother': ('relation', 'daughter'), 'father': ('relation', 'son'),
                 'aunt': ('relation', 'daughter'), 'uncle': ('relation', 'son'),
                 'brother': ('relation', 'grandson'), 'sister': ('relation', 'granddaughter'),
                 'cousin': ('relation', 'grandchildren')}
        return table.get(p, ('other', None))
    if n in {'husband', 'wife'}:
        table = {'son': ('relation', 'son'), 'daughter': ('relation', 'daughter'),
                 'children': ('relation', 'children')}
        return table.get(p, ('other', None))
    if n in {'brother', 'sister'}:
        table = {'mother': ('relation', 'mother'), 'father': ('relation', 'father'),
                 'parents': ('relation', 'parents')}
        return table.get(p, ('other', None))
    if n in {'son', 'daughter'}:
        table = {'son': ('relation', 'grandson'), 'daughter': ('relation', 'granddaughter'),
                 'children': ('relation', 'grandchildren')}
        return table.get(p, ('other', None))
    return ('other', None)


def narrator_of(relation_field):
    """Canonical narrator relation from the StoryThread's free-text relation field."""
    if not relation_field:
        return None
    for token in re.findall(r"[A-Za-z-]+", relation_field.casefold()):
        if token in TITLES and TITLES[token] in {'mother', 'father', 'grandmother', 'grandfather', 'husband',
                                                 'wife', 'brother', 'sister', 'son', 'daughter', 'uncle', 'aunt'}:
            return TITLES[token]
    return None


def infer_narrator(texts, subject_names):
    """Infer the narrator relation from 'my grandmother Kamala' or 'Grandpa Hiroshi' patterns."""
    if not subject_names:
        return None
    names = '|'.join(map(re.escape, subject_names))
    votes = {}
    for text in texts:
        for m in re.finditer(rf"\b(?:[Mm]y|[Oo]ur)\s+(?:late\s+|beloved\s+|dear\s+)?({_TITLE_ALT})\s*,?\s+(?:{names})\b",
                             text):
            rel = TITLES[m.group(1).casefold()]
            votes[rel] = votes.get(rel, 0) + 2
        for m in re.finditer(rf"\b({_TITLE_ALT})\s+(?:{names})\b", text, re.I):
            if m.group(1)[0].isupper():
                rel = TITLES[m.group(1).casefold()]
                votes[rel] = votes.get(rel, 0) + 1
    votes = {k: v for k, v in votes.items() if k in {'mother', 'father', 'grandmother', 'grandfather',
                                                      'husband', 'wife', 'brother', 'sister', 'son', 'daughter',
                                                      'uncle', 'aunt'}}
    return max(votes, key=votes.get) if votes else None


def title_words(narrator_relation):
    """Bare forms of address that name the remembered person ("Nani", "Dad", "Grandpa")."""
    if not narrator_relation:
        return set()
    plain = {'father', 'mother', 'grandmother', 'grandfather', 'husband', 'wife', 'brother', 'sister',
             'son', 'daughter', 'uncle', 'aunt'}
    return {t for t, rel in TITLES.items() if rel == narrator_relation and t not in plain}


MY_KIN = re.compile(rf"\b(?P<det>[Mm]y|[Oo]ur)\s+(?:(?:late|beloved|dear|own|younger|older|elder|eldest|youngest|"
                    rf"only|little|big|maternal|paternal)\s+)*(?P<rel>{_KIN})\b(?:\s*,?\s+(?P<name>[A-Z][a-z][\w'-]*))?")
TITLE_START = re.compile(rf"(?P<title>{_TITLE_ALT})(?:'s|’s)?\b(?:\s+(?P<name>[A-Z][a-z][\w'-]*))?", re.I)
NARRATOR_SELF = re.compile(r"(?:I|we|We)\b(?!')")


def resolve_for_models(text, archive):
    """A copy of ``text`` with narrator references replaced by who they are, for model input only.

    "Nani ran a sweet shop" -> "Kamala ran a sweet shop"; "My grandfather Ramesh worked ..." ->
    "Kamala's husband Ramesh worked ...". Displayed quotations always use the original text.
    """
    subject = archive.subject[0] if archive.subject else None
    if not subject or not archive.narrator:
        return text
    names = '|'.join(map(re.escape, archive.subject))

    def my_kin(m):
        kind, rel = compose(archive.narrator, m.group('rel'))
        name = m.group('name')
        tail = m.group(0)[len(m.group(0).rstrip()):]
        if kind == 'subject' or (name and name in archive.subject):
            return subject + (' ' if name and name not in archive.subject else '') + (
                name if name and name not in archive.subject else '')
        if kind == 'relation':
            return f"{subject}'s {rel}" + (f" {name}" if name else '')
        return m.group(0)
    out = MY_KIN.sub(my_kin, text)
    if archive.titles:
        titles = '|'.join(map(re.escape, sorted(archive.titles, key=len, reverse=True)))
        out = re.sub(rf"\b(?:{titles})(?=(?:'s|’s)?\b)(?:\s+(?:{names})\b)?",
                     lambda m: subject if m.group(0)[0].isupper() else m.group(0), out, flags=re.I)

    def other_title(m):
        if not m.group('title')[0].isupper():
            return m.group(0)
        kind, rel = compose(archive.narrator, m.group('title'))
        if kind == 'relation' and m.group('name'):
            return f"{subject}'s {rel} {m.group('name')}"
        return m.group(0)
    out = re.sub(rf"\b(?P<title>{_TITLE_ALT})\s+(?P<name>[A-Z][a-z][\w'-]*)", other_title, out)
    # A sentence that opens with the subject's pronoun is about the subject in a first-person archive.
    pronoun = 'She' if archive.narrator in FEMALE_SUBJECT else 'He'
    out = re.sub(rf"(^|(?<=[.!?]\s)){pronoun}\b", subject, out)
    return out
