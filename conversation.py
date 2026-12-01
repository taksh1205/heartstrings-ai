"""Follow-up resolution for the Memory Companion. Previous questions are context, never evidence.

Handles three general forms, using only the previous question:

* Ellipsis of the question word: "And when?" after "Where was Ines born?"
  -> "When was Ines born?"
* A new person for the same question: "What about her mother?" after "Where was Leela born?"
  -> "Where was Leela's mother born?"; "And Marta's?" after "What was Rosa's hobby?"
  -> "What was Marta's hobby?"
* Pronouns: "What did she do?" after "Who was Kwame's wife?" -> "What did Kwame's wife do?"
  Gender is checked for relatives (a "he" after a question about someone's sister refers to the
  owner, not the sister).

If the previous question does not name a person, the follow-up is not guessed: the user is asked
to say who they mean. The resolved question is always re-answered from the current archive.
"""
import re

from grounding import CAPITALIZED_NON_PERSON, FEMALE, MALE, NAME, RELATION_WORDS

_REL = '|'.join(sorted(RELATION_WORDS, key=len, reverse=True))
WH_ONLY = re.compile(r"^(?:and|but|so)?\s*(?:what\s+about\s+|how\s+about\s+)?(where|when|what year|which year|"
                     r"in what year|why|how)\s*(?:then)?\s*[?!.]*$", re.I)
PERSON_FOLLOWUP = re.compile(rf"^(?:and|but|so)?\s*(?:what|how)?\s*(?:about|of)?\s*(?P<who>(?:(?:her|his|their)\s+"
                             rf"(?:{_REL}))|(?:{NAME}(?:'s|’s)?(?:\s+(?:{_REL}))?)|(?:the\s+(?:{_REL})))\s*[?!.]*$", re.I)
LEADING_WH = re.compile(r"^(where|when|what year|which year|in what year|why|how)\b", re.I)
CLARIFY = 'Please include the person you are asking about.'


def _person_phrase(question):
    """The explicit person the question is about, as it appears in the text."""
    m = re.search(rf"\b({NAME})(?:'s|’s)\s+(?:{_REL})\b", question)
    if m and m.group(1).casefold() not in CAPITALIZED_NON_PERSON:
        span = re.search(rf"\b{re.escape(m.group(1))}(?:'s|’s)\s+(?:{_REL})\b", question)
        return span.group(0), m.group(1), re.search(rf"(?:{_REL})\b", span.group(0)).group(0).casefold()
    for m in re.finditer(rf"\b({NAME})(?:'s|’s)?", question):
        if m.start() == 0:
            continue
        name = m.group(1)
        if name.casefold() not in CAPITALIZED_NON_PERSON:
            return m.group(0), name, None
    m = re.search(rf"\bthe\s+({_REL})\b", question, re.I)
    if m:
        return m.group(0), None, m.group(1).casefold()
    return None


def _possessive(phrase):
    return phrase if phrase.endswith(("'s", "’s")) else phrase + "'s"


def _bare(phrase):
    return re.sub(r"(?:'s|’s)$", '', phrase)


def resolve(question, previous=None):
    """Return (resolved_question, clarification_message)."""
    q = question.strip()
    prev = (previous or '').strip()
    wh = WH_ONLY.fullmatch(q)
    if wh:
        found = _person_phrase(prev) if prev else None
        lead = LEADING_WH.match(prev) if prev else None
        if not found or not lead:
            return None, CLARIFY
        word = wh.group(1).casefold()
        word = {'which year': 'what year', 'in what year': 'what year'}.get(word, word)
        new = word[0].upper() + word[1:] + prev[lead.end():]
        return new, None
    person = PERSON_FOLLOWUP.fullmatch(q)
    if person and prev:
        who = person.group('who').strip()
        found = _person_phrase(prev)
        if not found:
            return None, CLARIFY
        phrase, name, _ = found
        if re.match(r"(?:her|his|their)\s", who, re.I):
            who = _possessive(_bare(phrase)) + ' ' + who.split(None, 1)[1]
        # Keep the grammatical role of the replaced phrase.
        replacement = _possessive(who) if phrase.endswith(("'s", "’s")) and not who.endswith(("'s", "’s")) \
            and not re.search(rf"\b(?:{_REL})$", who) else (_bare(who) if not phrase.endswith(("'s", "’s")) else who)
        return prev.replace(phrase, replacement, 1), None
    if person and not prev:
        return None, CLARIFY
    # Pronoun follow-up: a full question whose only person reference is a pronoun.
    names = [n for n in re.findall(NAME, q)[1:] if n.casefold() not in CAPITALIZED_NON_PERSON]
    pronoun = re.search(r"\b(she|he|her|his|him|they|their|them)\b", q, re.I)
    q = re.sub(r"^(?:and|but|so)\s+", '', q, flags=re.I)
    q = q[:1].upper() + q[1:]
    if names or not pronoun or not prev:
        return q, None
    married = re.match(rf"^\s*who\s+did\s+({NAME})\s+marry\b", prev, re.I)
    p_word = pronoun.group(1).casefold()
    if married and p_word in {'he', 'him', 'his', 'she', 'her'}:
        # After "Who did Ines marry?", "he" is the person she married.
        spouse = 'husband' if p_word in {'he', 'him', 'his'} else 'wife'
        found = (f"{married.group(1)}'s {spouse}", married.group(1), spouse)
    else:
        found = _person_phrase(prev)
    if not found:
        return q, None
    phrase, owner, relation = found
    phrase = _bare(phrase)
    gender = 'f' if relation in FEMALE else 'm' if relation in MALE else None
    p = pronoun.group(1).casefold()
    pronoun_gender = 'f' if p in {'she', 'her'} else 'm' if p in {'he', 'his', 'him'} else None
    if gender and pronoun_gender and gender != pronoun_gender:
        if not owner:
            return q, None
        phrase = owner  # "he" after "Where was Milan's sister born?" refers to Milan
    def substitute(m):
        word = m.group(1).casefold()
        following = q[m.end():].lstrip()
        if word in {'his', 'their'} or (word == 'her' and following[:1].isalpha() and not re.match(
                r"(?:do|did|go|work|live|move|become|in|at|to|on|for|with|from|when|where|after|before)\b",
                following, re.I) and q[:m.start()].rstrip().split()[-1:] not in (['did'], ['does'])):
            return _possessive(phrase)
        return phrase
    resolved = re.sub(r"\b(" + re.escape(pronoun.group(1)) + r")\b", substitute, q, count=1)
    return resolved, None
