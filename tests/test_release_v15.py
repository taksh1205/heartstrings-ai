import pytest
from memory_assistant import answer
from evidence_gate import filter_evidence

@pytest.mark.parametrize('query,body', [
    ('When did she marry?', 'She married Raj in 1980.'),
    ('clock repairs', 'He repaired antique clocks.'),
    ('what flowers did she grow', 'She grew tulips.'),
])
def test_ordinary_word_variations(query, body):
    result = answer(query, [{'id':'a','body':body}])
    assert result['evidence'][0]['quote'] == body
    assert result['evidence'][0]['start'] == 0
    assert result['evidence'][0]['end'] == len(body)

@pytest.mark.parametrize('query,body', [
    ('What university did Leena graduate from?', 'Her cousin graduated from Stanford University.'),
    ('What university did Leena graduate from?', "Leena's brother graduated from Stanford University."),
    ('What university did Leena graduate from?', 'Her brother graduated from Stanford University with Leena in attendance.'),
    ('When did her sister celebrate her birthday?', 'Her brother was born in 1970.'),
    ('What was her brother’s birthday?', 'Her brother graduated in 1970.'),
])
def test_wrong_subject_or_relation(query, body):
    assert not filter_evidence(query,[{'quote':body}])[0]


def test_named_graduation_positive():
    assert answer('What university did Leena graduate from?', [{'id':'a','body':'Leena graduated from Stanford University.'}])['evidence']
