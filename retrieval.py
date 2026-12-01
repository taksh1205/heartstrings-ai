"""Reproducible lexical and optional local transformer retrieval.

The default hybrid preserves exact lexical matches. Neural inference is optional,
explicitly labeled, and never downloads model weights at request time.
"""
import os
import re
from collections import Counter
from functools import lru_cache
from math import log


class NeuralUnavailable(RuntimeError):
    """The requested local model could not be loaded or executed."""


def tokens(text):
    """Lower-cased word stems, so that "repairs", "repaired" and "repairing" match."""
    from grounding import stem
    return [stem(w) for w in re.findall(r"\w+", text.casefold())]


@lru_cache(maxsize=2)
def encoder(model_path):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(model_path, local_files_only=True)


@lru_cache(maxsize=2)
def reranker(model_path):
    from sentence_transformers import CrossEncoder
    return CrossEncoder(model_path, local_files_only=True, device='cpu')


def retrieve(question, docs, limit=5, mode='auto', archive=None):
    if mode == 'auto':
        mode = os.getenv('HEARTSTRINGS_RETRIEVAL_MODE') or ('hybrid-neural' if os.getenv('HEARTSTRINGS_EMBEDDING_MODEL') else 'hybrid')
    if mode not in {'bm25','char','hybrid','hybrid-neural','neural-rerank','rrf'}:
        raise ValueError('Unknown retrieval mode')
    if not docs or limit <= 0:
        return []
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    terms = set(tokens(question)) - ENGLISH_STOP_WORDS
    if not terms:
        return []
    texts = [d.get('_search_text', d['body']) for d in docs]
    counts = [Counter(tokens(text)) for text in texts]
    lengths = [sum(c.values()) for c in counts]
    avg = sum(lengths) / len(counts) or 1
    idf = {t: log(1 + (len(counts)-df+.5)/(df+.5)) for t in terms
           if (df := sum(t in x for x in counts)) > 0}
    lexical = [sum(w*c[t]*2.2/(c[t]+1.2*(.25+.75*n/avg)) for t,w in idf.items())
               for c,n in zip(counts,lengths)]
    chars = [0]*len(docs)
    if mode != 'bm25':
        try:
            matrix = TfidfVectorizer(analyzer='char_wb', ngram_range=(3,5)).fit_transform([question]+texts)
            chars = cosine_similarity(matrix[0],matrix[1:])[0]
        except ValueError:
            pass
    neural = None
    if mode in {'hybrid-neural', 'neural-rerank'}:
        try:
            import numpy as np
            model_path = os.environ['HEARTSTRINGS_EMBEDDING_MODEL']
            if os.getenv('HEARTSTRINGS_PERSIST_VECTORS') == '1' and archive is not None:
                from vector_store import scores
                neural = scores(question, texts, docs, encoder(model_path), model_path, archive)
            else:
                vectors = np.asarray(encoder(model_path).encode([question]+texts, normalize_embeddings=True))
                if vectors.ndim != 2 or vectors.shape[0] != len(docs)+1 or not np.isfinite(vectors).all():
                    raise ValueError('Invalid embedding matrix')
                neural = vectors[1:] @ vectors[0]
        except Exception as exc:
            raise NeuralUnavailable('Local embedding inference unavailable') from exc
    # Reciprocal rank fusion uses rank position rather than combining incompatible
    # score scales. Reuse the existing independent lexical/character gates.
    rrf = {}
    if mode == 'rrf':
        for scores, threshold in ((lexical, 0), (chars, .12)):
            indices = sorted((i for i,score in enumerate(scores) if score > 0 and score >= threshold),
                             key=lambda i: (-scores[i],docs[i]['id']))
            for rank, i in enumerate(indices,1):
                rrf[i] = rrf.get(i,0) + 1/(60+rank)
    peak = max(lexical) or 1
    ranked = []
    for i,d in enumerate(docs):
        lex, char = lexical[i]/peak, float(chars[i])
        if mode == 'rrf':
            if i not in rrf:
                continue
            score = rrf[i] * 30.5  # normalized maximum 1, not a probability
        elif mode == 'char':
            if char < .12:
                continue
            score = char
        elif mode == 'bm25':
            if not lexical[i]:
                continue
            score = lex
        else:
            if not lexical[i] and (neural is None or neural[i] < .55):
                continue
            score = .7*lex + .3*char
            if neural is not None:
                score = .45*score + .55*max(0,float(neural[i]))
        ranked.append(dict(d,score=round(score,4),retrieval_backend=mode))
    ranked = sorted(ranked,key=lambda d:(-d['score'],d['id']))
    if mode == 'neural-rerank' and ranked:
        try:
            import numpy as np
            pool = ranked[:max(20, limit)]
            scores = np.asarray(reranker(os.environ['HEARTSTRINGS_RERANK_MODEL']).predict(
                [(question, d.get('_search_text', d['body'])) for d in pool]))
            if scores.shape != (len(pool),) or not np.isfinite(scores).all():
                raise ValueError('Expected one finite reranking score per passage')
            for d, score in zip(pool, scores):
                d['first_stage_score'] = d['score']
                d['score'] = float(score)
            ranked = sorted(pool, key=lambda d: (-d['score'], d['id']))
        except Exception as exc:
            raise NeuralUnavailable('Local cross-encoder inference unavailable') from exc
    return ranked[:limit]
