"""Local pretrained models used to judge evidence. Nothing is downloaded at request time.

* Cross-encoder reranker (``HEARTSTRINGS_RERANK_MODEL``), e.g. cross-encoder/ms-marco-MiniLM-L-6-v2:
  scores how well a passage answers the question.
* Extractive QA with a no-answer option (``HEARTSTRINGS_QA_MODEL``), e.g. deepset/roberta-base-squad2:
  returns the best answer span *inside* the passage and its margin over the "no answer" score.
  A negative margin means the model prefers "this passage does not answer the question".
* Natural-language inference (``HEARTSTRINGS_NLI_MODEL``), e.g. cross-encoder/nli-deberta-v3-small:
  detects contradictions between two passages and answers yes/no questions as
  supported / contradicted / not stated.

Each variable accepts a local directory or a Hugging Face model ID already in the local cache
(``local_files_only``). Models only score or locate text that is already in the archive: none of
them writes an answer.
"""
from __future__ import annotations

import os
import re
from functools import lru_cache

from grounding import IRREGULAR


class ModelUnavailable(RuntimeError):
    """A configured local model could not be loaded or run."""


def configured():
    return {k: os.getenv(v) for k, v in (('rerank', 'HEARTSTRINGS_RERANK_MODEL'), ('qa', 'HEARTSTRINGS_QA_MODEL'),
                                         ('nli', 'HEARTSTRINGS_NLI_MODEL')) if os.getenv(v)}


@lru_cache(maxsize=2)
def _cross_encoder(path):
    from sentence_transformers import CrossEncoder
    return CrossEncoder(path, device='cpu', local_files_only=True)


@lru_cache(maxsize=2)
def _qa(path):
    from transformers import AutoModelForQuestionAnswering, AutoTokenizer
    return (AutoTokenizer.from_pretrained(path, local_files_only=True),
            AutoModelForQuestionAnswering.from_pretrained(path, local_files_only=True).eval())


@lru_cache(maxsize=2)
def _nli(path):
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    model = AutoModelForSequenceClassification.from_pretrained(path, local_files_only=True).eval()
    labels = {i: label.casefold() for i, label in model.config.id2label.items()}
    return AutoTokenizer.from_pretrained(path, local_files_only=True), model, labels


def rerank(question, texts):
    """One relevance logit per passage (higher is more relevant)."""
    try:
        import numpy as np
        scores = np.asarray(_cross_encoder(os.environ['HEARTSTRINGS_RERANK_MODEL']).predict(
            [(question, t) for t in texts], show_progress_bar=False), dtype=float)
        if scores.shape != (len(texts),) or not np.isfinite(scores).all():
            raise ValueError('Expected one finite score per passage')
        return scores.tolist()
    except Exception as exc:  # noqa: BLE001 - any failure means the configured model is unusable
        raise ModelUnavailable('Cross-encoder reranker unavailable') from exc


def answer_span(question, context, max_answer_tokens=30):
    """Best extractive span and its margin over the no-answer score (SQuAD 2.0 convention)."""
    try:
        import torch
        tokenizer, model = _qa(os.environ['HEARTSTRINGS_QA_MODEL'])
        enc = tokenizer(question, context, return_tensors='pt', return_offsets_mapping=True,
                        truncation='only_second', max_length=384)
        offsets = enc.pop('offset_mapping')[0].tolist()
        sequence = enc.sequence_ids(0)
        with torch.no_grad():
            out = model(**enc)
        start, end = out.start_logits[0], out.end_logits[0]
        null = float(start[0] + end[0])
        positions = [i for i, s in enumerate(sequence) if s == 1]
        best, best_i, best_j = float('-inf'), None, None
        top_starts = sorted(positions, key=lambda i: -float(start[i]))[:20]
        top_ends = sorted(positions, key=lambda i: -float(end[i]))[:20]
        for i in top_starts:
            for j in top_ends:
                if i <= j <= i + max_answer_tokens:
                    score = float(start[i] + end[j])
                    if score > best:
                        best, best_i, best_j = score, i, j
        if best_i is None:
            return {'text': '', 'start': 0, 'end': 0, 'margin': float('-inf')}
        s, e = offsets[best_i][0], offsets[best_j][1]
        return {'text': context[s:e], 'start': s, 'end': e, 'margin': round(best - null, 4)}
    except Exception as exc:  # noqa: BLE001
        raise ModelUnavailable('Extractive QA model unavailable') from exc


def nli(premise, hypothesis):
    """Probabilities for entailment / neutral / contradiction."""
    try:
        import torch
        tokenizer, model, labels = _nli(os.environ['HEARTSTRINGS_NLI_MODEL'])
        enc = tokenizer(premise, hypothesis, return_tensors='pt', truncation=True, max_length=256)
        with torch.no_grad():
            probs = torch.softmax(model(**enc).logits[0], dim=-1).tolist()
        out = {labels[i]: round(p, 4) for i, p in enumerate(probs)}
        return {'entailment': out.get('entailment', 0.0), 'neutral': out.get('neutral', 0.0),
                'contradiction': out.get('contradiction', 0.0)}
    except Exception as exc:  # noqa: BLE001
        raise ModelUnavailable('NLI model unavailable') from exc


def contradicts(a, b, threshold=0.5):
    """Whether two passages contradict each other in either direction."""
    return max(nli(a, b)['contradiction'], nli(b, a)['contradiction']) >= threshold


_AUX = re.compile(r"^\s*(did|does|do|was|were|is|are|has|have|had)\s+(.+?)\s*\??\s*$", re.I)


def declarative(question):
    """Turn a simple yes/no question into a statement for NLI ("Did X go?" -> "X went")."""
    m = _AUX.match(question)
    if not m:
        return None
    aux, rest = m.group(1).casefold(), m.group(2)
    if aux in {'was', 'were', 'is', 'are', 'has', 'have', 'had'}:
        parts = rest.split(' ', 1)
        if len(parts) != 2:
            return None
        return f'{parts[0]} {aux} {parts[1]}.'
    tokens = rest.split()
    # Subject: a name (possibly possessive phrase) or pronoun followed by the verb.
    for i in range(1, min(len(tokens), 5)):
        verb = tokens[i].casefold()
        if verb.isalpha() and verb not in {'the', 'a', 'an', "'s"} and not tokens[i][0].isupper():
            past = {v: k for k, v in IRREGULAR.items() if not k.endswith('s')}.get(verb)
            if verb == 'go':
                past = 'went'
            elif verb == 'have':
                past = 'had'
            elif verb == 'do':
                past = 'did'
            if not past:
                past = verb + ('d' if verb.endswith('e') else 'ed')
            if aux == 'does':
                past = verb + 's'
            return ' '.join(tokens[:i] + [past] + tokens[i + 1:]) + '.'
    return None
