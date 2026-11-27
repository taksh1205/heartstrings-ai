"""Optional local extractive QA + NLI check for explicit birth questions.

A QA span must be present verbatim in the passage; NLI must support the
constructed proposition. No model-generated personal facts are returned.
Other relations retain their existing deterministic evidence checks.
"""
import os
import re
from functools import lru_cache
from pathlib import Path

QUESTION = re.compile(r'^(where|when|what year)\s+(?:was|were)\s+([\w .\-]{1,80}?)\s+born\s*\??$', re.I)

@lru_cache(maxsize=2)
def pipelines(qa_path, nli_path):
    from transformers import pipeline, AutoTokenizer, AutoModelForQuestionAnswering, AutoModelForSequenceClassification
    for p in (qa_path,nli_path):
        if not Path(p).is_dir():
            raise ValueError('Local QA and NLI model directories required')
    qa = pipeline('question-answering', model=AutoModelForQuestionAnswering.from_pretrained(qa_path,local_files_only=True), tokenizer=AutoTokenizer.from_pretrained(qa_path,local_files_only=True),device=-1)
    nli = pipeline('text-classification',model=AutoModelForSequenceClassification.from_pretrained(nli_path,local_files_only=True),tokenizer=AutoTokenizer.from_pretrained(nli_path,local_files_only=True),device=-1)
    return qa,nli


def validate(question, evidence):
    match = QUESTION.fullmatch(question.strip())
    qa_path = os.getenv('HEARTSTRINGS_QA_MODEL')
    nli_path = os.getenv('HEARTSTRINGS_NLI_MODEL')
    if not match or not (qa_path or nli_path):
        return evidence, 'not_applied', None
    if not evidence:
        return evidence, 'no_candidates', None
    try:
        if not qa_path or not nli_path:
            raise ValueError('Both model paths required')
        qa,nli = pipelines(qa_path,nli_path)
        accepted=[]
        for e in evidence[:10]:
            quote=e['quote']
            result=qa(question=question,context=quote,handle_impossible_answer=True)
            span=result['answer']; start=result['start']; end=result['end']
            if not span or quote[start:end]!=span or result['score'] < .30:
                continue
            if match[1].lower()!='where' and not re.search(r'\b(?:18|19|20)\d{2}\b',span):
                continue
            hypothesis=f'{match[2]} was born in {span}.'
            scores=nli({'text':quote,'text_pair':hypothesis},top_k=None,truncation=True)
            if any(x['label'].casefold()=='entailment' and x['score']>=.80 for x in scores):
                accepted.append(e)
        return accepted,'qa_nli',None
    except (ImportError, OSError, ValueError, TypeError, KeyError, RuntimeError, IndexError):
        return [],'unavailable','Configured neural evidence check failed; no factual answer returned.'
