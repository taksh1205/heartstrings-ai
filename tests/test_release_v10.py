import numpy as np
import pytest
import retrieval

DOCS = [{'id':'a','body':'garden roses'}, {'id':'b','body':'garden fence'}]

@pytest.fixture
def models(monkeypatch):
    class Encoder:
        def encode(self, texts, **kwargs):
            return np.array([[1.,0.], [.8,.6], [.9,.43589]])
    monkeypatch.setenv('HEARTSTRINGS_EMBEDDING_MODEL','fixture')
    monkeypatch.setenv('HEARTSTRINGS_RERANK_MODEL','fixture')
    monkeypatch.setattr(retrieval,'encoder',lambda _: Encoder())

def test_reranker_reorders_and_preserves_source(models, monkeypatch):
    class Ranker:
        def predict(self, pairs):
            return np.array([2. if 'roses' in p[1] else -1. for p in pairs])
    monkeypatch.setattr(retrieval,'reranker',lambda _: Ranker())
    result = retrieval.retrieve('garden',DOCS,mode='neural-rerank')
    assert result[0]['id'] == 'a'
    assert result[0]['body'] == DOCS[0]['body']
    assert 'first_stage_score' in result[0]
    assert result[0]['retrieval_backend'] == 'neural-rerank'

@pytest.mark.parametrize('scores', [[float('nan'),1.], [1.], [[1.,2.],[3.,4.]]])
def test_reranker_rejects_invalid_output(models, monkeypatch, scores):
    class Ranker:
        def predict(self, pairs): return scores
    monkeypatch.setattr(retrieval,'reranker',lambda _: Ranker())
    with pytest.raises(retrieval.NeuralUnavailable):
        retrieval.retrieve('garden',DOCS,mode='neural-rerank')
