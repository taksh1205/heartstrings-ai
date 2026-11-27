import pytest
from evidence_gate import filter_evidence
from memory_assistant import answer

@pytest.mark.parametrize('question,quote', [
    ('Which brand was her car?', 'The fridge brand was Siemens.'),
    ('What university did Emi graduate from?', 'Emi studied architecture in Kyoto.'),
    ('What was the ferry called?', 'They took the ferry to Hakodate.'),
    ('What was her grandson named?', 'Her grandson cooked noodles.'),
    ('What year did she move overseas?', 'She moved to Sendai in 1984.'),
    ('Which factory did she own?', 'She owned a sewing machine.'),
    ('What was the fault in the freezer?', 'The doorbell was broken.'),
])
def test_missing_relation(question, quote):
    assert filter_evidence(question,[{'quote':quote}]) == ([], 'insufficient_attribute_evidence')

@pytest.mark.parametrize('question,quote', [
    ('Where was she born?', 'She was born in Pune.'),
    ('Which brand was her car?', 'Her car brand was Honda.'),
    ('What university did Emi graduate from?', 'Emi graduated from Kyoto University.'),
    ('What was the ferry called?', 'The ferry was called Aurora.'),
    ('How many children did she have?', 'She had three children.'),
    ('What year did she move overseas?', 'She moved overseas in 1984.'),
])
def test_present_relation(question, quote):
    e=[{'quote':quote}]
    assert filter_evidence(question,e) == (e,'attribute_evidence')


def test_exact_source_offsets():
    text='An unrelated memory. Her car brand was Honda.'
    r=answer('Which brand was her car?', [{'id':'a','body':text}])
    assert r['evidence']
    for e in r['evidence']:
        assert text[e['start']:e['end']]==e['quote']
