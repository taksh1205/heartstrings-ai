"""v0.20: first-person family narration and the oral-history StoryGuide."""
import pytest
from test_app import c, account
import grounding as g
import narration
from intelligence import extract
from memory_assistant import answer

ARCHIVE = [
    {'id': 'k0', 'body': 'My grandmother Kamala was born in Jaipur in 1936.'},
    {'id': 'k1', 'body': 'Nani ran a small sweet shop near Hawa Mahal for almost forty years.'},
    {'id': 'k2', 'body': 'I was born in 1991 and grew up in her house.'},
    {'id': 'k3', 'body': "Whenever we complained, Nani would say, 'Patience is sweeter than any laddoo.'"},
    {'id': 'k4', 'body': 'My grandfather Ramesh worked as a station master on the Western Railway.'},
    {'id': 'k5', 'body': 'My mother was born in 1962 and still lives in Jaipur.'},
    {'id': 'k6', 'body': 'Every Diwali she made the family light one hundred and eight diyas.'},
]


@pytest.mark.parametrize('narrator,phrase,expected', [
    ('grandmother', 'grandmother', ('subject', None)), ('grandmother', 'Nani', ('subject', None)),
    ('grandmother', 'grandfather', ('relation', 'husband')), ('grandmother', 'mother', ('relation', 'daughter')),
    ('father', 'mother', ('relation', 'wife')), ('mother', 'brother', ('relation', 'son')),
    ('grandfather', 'Grandma', ('relation', 'wife')), ('father', 'cousin', ('other', None)),
])
def test_kinship_composition(narrator, phrase, expected):
    assert narration.compose(narrator, phrase) == expected


def test_narrator_relation_is_inferred_without_a_relation_field():
    archive = g.archive_people(ARCHIVE, 'Kamala Sharma')
    assert archive.narrator == 'grandmother' and 'nani' in archive.titles
    assert 'Ramesh' in archive.aliases['husband']


@pytest.mark.parametrize('question,source,status', [
    ('Where was Kamala born?', 'k0', 'answered'),
    ('What did Kamala do for work?', 'k1', 'answered'),
    ('What did Kamala always say?', 'k3', 'answered'),
    ("What did Kamala's husband do?", 'k4', 'answered'),
    ('What Diwali tradition did Kamala have?', 'k6', 'answered'),
])
def test_first_person_questions(question, source, status):
    r = answer(question, ARCHIVE, subject='Kamala Sharma', relation='Grandmother')
    assert r['answerability'] == status and r['evidence'][0]['source_id'] == source


def test_narrator_events_are_not_the_subjects():
    r = answer('When was Kamala born?', ARCHIVE, subject='Kamala Sharma', relation='Grandmother')
    assert r['evidence'][0]['source_id'] == 'k0' and r['answerability'] == 'answered'
    assert all(e['source_id'] not in {'k2', 'k5'} for e in r['evidence'])


def test_extraction_ignores_the_narrator_and_relatives():
    facts = extract(ARCHIVE, subject='Kamala Sharma', relation='Grandmother')
    years = {f['value'] for f in facts['facts'] if f['field'] == 'birth_year'}
    assert years == {'1936'} and not facts['conflicts']
    by_field = {f['field']: f['value'] for f in facts['facts']}
    assert by_field['saying'] == 'Patience is sweeter than any laddoo.'
    assert by_field['tradition'].startswith('Every Diwali')


def test_quotes_stay_verbatim_while_models_read_resolved_text():
    archive = g.archive_people(ARCHIVE, 'Kamala Sharma', 'Grandmother')
    assert narration.resolve_for_models(ARCHIVE[1]['body'], archive).startswith('Kamala ran a small sweet shop')
    r = answer('What did Kamala do for work?', ARCHIVE, subject='Kamala Sharma', relation='Grandmother')
    assert r['evidence'][0]['quote'] == ARCHIVE[1]['body']


def test_storyguide_continues_into_oral_history():
    a = account('v20-oral-history@example.test')
    p = '/api/stories/' + c.post('/api/stories', headers=a, json={'name': 'Kamala Sharma', 'relation': 'Grandmother'}).json()['id']
    route = p + '/interview'
    for revision, value in enumerate(['1936', 'Jaipur', 'Sweet shop owner', 'Cooking']):
        v = c.post(route, headers=a, json={'revision': revision, 'answer': value}).json()
    assert v['core_complete'] and not v['complete'] and v['field'] == 'family' and v['progress']['total'] == 15
    v = c.post(route, headers=a, json={'revision': 4, 'answer': 'She married Ramesh in 1955 and raised three daughters.'}).json()
    assert 'family' in v['progress']['covered'] and v['field'] == 'education'
    facts = c.get(p + '/intelligence', headers=a).json()['facts']
    assert any(f['field'] == 'family' and f['value'].startswith('married Ramesh') for f in facts)


def test_subject_name_learned_when_storythread_title_is_a_nickname():
    docs = [{'id': 'a', 'body': 'My grandmother Asha was born in Pune.'}]
    r = answer('Where was Asha born?', docs, subject="Nani's story", relation='Grandmother')
    assert r['answerability'] == 'answered' and r['evidence'][0]['source_id'] == 'a'


@pytest.mark.parametrize('question', ['Where was Nani born?', "What was Nani's job?"])
def test_forms_of_address_in_questions(question):
    r = answer(question, ARCHIVE, subject='Kamala Sharma', relation='Grandmother')
    assert r['answerability'] == 'answered' and r['evidence'][0]['source_id'] in {'k0', 'k1'}
