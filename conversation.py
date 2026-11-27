"""Bounded follow-up resolution. Previous questions are context, never evidence."""
import re

FOLLOWUP = re.compile(r'^(?:and\s+)?(?:what\s+about\s+)?(where|when|what year)\s*[?!.]*$', re.I)
EVENT = re.compile(r'^(?:where|when|what year|in what year)\s+did\s+(.{1,80}?)\s+(marry|graduate|move overseas)\s*[?!.]*$', re.I)
BIRTH = re.compile(r'^(?:where|when|what year|in what year)\s+(?:was|were)\s+(.{1,80}?)\s+born\s*[?!.]*$', re.I)


def resolve(question, previous=None):
    """Resolve only a narrow, auditable class of elliptical follow-ups.

    Unsupported ellipses request clarification rather than searching random words.
    The current archive is always retrieved and authorized anew by the API.
    """
    match = FOLLOWUP.fullmatch(question.strip())
    if not match:
        return question.strip(), None
    prior = BIRTH.fullmatch((previous or '').strip())
    if not prior:
        event=EVENT.fullmatch((previous or '').strip())
        if event:
            interrogative='Where' if match.group(1).casefold()=='where' else 'When'
            return f'{interrogative} did {event.group(1)} {event.group(2)}?', None
        return None, 'Please include the person and event you are asking about.'
    interrogative = 'Where' if match.group(1).casefold() == 'where' else 'When'
    return f'{interrogative} was {prior.group(1)} born?', None
