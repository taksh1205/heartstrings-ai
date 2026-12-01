import pytest
from evidence_gate import filter_evidence
from test_app import c

@pytest.mark.parametrize('question,quote', [
    ('Where was she born?', 'She was not born in Pune.'),
    ('When was she born?', 'She might have been born in 1948.'),
    ('What was her salary?', 'Her salary was probably $4000.'),
    ('What university did she graduate from?', 'She never graduated from Kyoto University.'),
    ('Which brand was her car?', 'Her car brand was not Honda.'),
    ('How many children did she have?', 'Perhaps she had three children.'),
    ('What year did she move overseas?', 'She did not move overseas in 1984.'),
    ('When did she marry?', 'She was not married in 1982.'),
    ('What was the ferry called?', 'The ferry was possibly called Aurora.'),
])
def test_unsupported_explicit_claim(question, quote):
    assert filter_evidence(question,[{'quote':quote}]) == ([], 'insufficient_attribute_evidence')

@pytest.mark.parametrize('question,quote', [
    ('How many children did she have?', 'She had no children.'),
    ('Where was she born?', 'She was born in Pune.'),
    ('When was she born?', 'She was born in 1948.'),
])
def test_affirmative_evidence(question, quote):
    entries = [{'quote':quote}]
    assert filter_evidence(question,entries) == (entries,'attribute_evidence')

def test_untyped_search_remains_candidate_retrieval():
    entries = [{'quote':'She never enjoyed chess.'}]
    assert filter_evidence('chess',entries) == (entries,'candidate_retrieval')

def test_release_version_and_security_headers():
    assert c.get('/openapi.json').json()['info']['version']=='0.19.0'
    for path in ('/', '/workspace', '/api/stories'):
        response=c.get(path)
        assert response.headers['referrer-policy']=='no-referrer'
        assert response.headers['x-frame-options']=='DENY'
        assert response.headers['x-content-type-options']=='nosniff'
    assert c.get('/api/stories').headers['cache-control']=='private, no-store'

from scripts.check_test_report import validate

@pytest.mark.parametrize('body', [
    '<testcase name="test_real_postgres_migration"/>',
    '<testcase name="test_real_postgres_migration"/><testcase name="test_real_pgvector_cache_scoping"><skipped/></testcase>',
    '<testcase name="test_real_postgres_migration"><failure/></testcase><testcase name="test_real_pgvector_cache_scoping"/>',
])
def test_release_report_rejects_missing_skipped_or_failed_pg(tmp_path,body):
    p=tmp_path/'results.xml';p.write_text('<testsuite>'+body+'</testsuite>')
    with pytest.raises(ValueError): validate(p,postgres=True)

def test_release_report_accepts_both_required_cases(tmp_path):
    p=tmp_path/'results.xml';p.write_text('<testsuite><testcase name="test_real_postgres_migration"/><testcase name="test_real_pgvector_cache_scoping"/></testsuite>')
    validate(p,postgres=True)
