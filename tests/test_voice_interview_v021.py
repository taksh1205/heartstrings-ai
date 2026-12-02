"""v0.21 spoken StoryGuide interviews: the person answers in their own voice, the transcript is
checked by the family, and every quoted sentence can play its own seconds of the recording."""
import pytest

import media_intelligence
from test_app import c, account, finish

SPEECH = [
    {'start': 0.0, 'end': 3.1, 'text': 'So, um, I was born in Gdansk in 1938.'},
    {'start': 3.4, 'end': 7.9, 'text': 'My wife Halina, she was a seamstress.'},
]


@pytest.fixture
def whisper(monkeypatch):
    monkeypatch.setattr(media_intelligence, 'unavailable', lambda mime: None)
    monkeypatch.setattr(media_intelligence, 'transcribe', lambda path, progress=None: [dict(s) for s in SPEECH])


def story(headers, name='Tomasz Nowak', relation='Grandfather'):
    return '/api/stories/' + c.post('/api/stories', headers=headers, json={'name': name, 'relation': relation}).json()['id']


def record(p, headers):
    r = c.post(p + '/interview/voice', headers=headers, files={'file': ('answer.webm', b'\x1aE\xdf\xa3voice', 'audio/webm')})
    job = finish(p, r, headers)
    assert job['status'] == 'done', job
    return job['result']


def test_self_interview_speaks_to_the_person_and_links_quotes_to_seconds(whisper):
    owner = account('v21-voice-owner@example.test')
    p = story(owner)
    state = c.put(p + '/interview/speaker', headers=owner, json={'speaker': 'self'}).json()
    assert state['speaker'] == 'self' and state['question'] == 'What year were you born?'
    voice = record(p, owner)
    transcript = 'So, um, I was born in Gdansk in 1938. My wife Halina, she was a seamstress.'
    assert voice['transcript'] == transcript
    assert voice['segments'][1] == {'start': 3.4, 'end': 7.9, 'char_start': len(SPEECH[0]['text']) + 1, 'char_end': len(transcript)}
    nxt = c.post(p + '/interview', headers=owner, json={'revision': state['revision'], 'field': state['field'],
                                                         'answer': transcript, 'voice_media': voice['media_id']}).json()
    assert nxt['question'] == 'What did you do for work or study?'  # birth year and place both answered
    understood = {f['field']: f['value'] for f in nxt['understood']['facts']}
    assert understood['birth_year'] == '1938' and understood['birthplace'] == 'Gdansk'
    # "I" is the grandfather himself: the companion answers, and the quote plays its own seconds.
    v = c.post(p + '/companion', headers=owner, json={'question': 'Where was Tomasz born?'}).json()
    e = v['evidence'][0]
    assert v['answerability'] == 'answered' and e['media_id'] == voice['media_id'] and e['locator'] == '0.00–3.10s'
    v = c.post(p + '/companion', headers=owner, json={'question': "What was Tomasz's wife's job?"}).json()
    assert v['evidence'][0]['locator'] == '3.40–7.90s'
    facts = {f['field']: f['value'] for f in c.get(p + '/intelligence', headers=owner).json()['facts']}
    assert facts['birth_year'] == '1938' and facts['birthplace'] == 'Gdansk'
    # The recording cannot be reused for another answer.
    state = c.get(p + '/interview', headers=owner).json()
    reuse = c.post(p + '/interview', headers=owner, json={'revision': state['revision'], 'answer': 'x', 'voice_media': voice['media_id']})
    assert reuse.status_code == 409


def test_corrected_transcript_keeps_words_exact_and_links_whole_recording(whisper):
    owner = account('v21-voice-edit@example.test')
    p = story(owner)
    state = c.put(p + '/interview/speaker', headers=owner, json={'speaker': 'self'}).json()
    voice = record(p, owner)
    corrected = 'I was born in Gdańsk in 1938. My wife Halina was a seamstress.'
    c.post(p + '/interview', headers=owner, json={'revision': state['revision'], 'answer': corrected, 'voice_media': voice['media_id']})
    e = c.post(p + '/companion', headers=owner, json={'question': 'Where was Tomasz born?'}).json()['evidence'][0]
    assert e['quote'] == 'I was born in Gdańsk in 1938.' and e['locator'] == '0.00–7.90s'


def test_relatives_answer_about_the_person_not_themselves():
    owner = account('v21-voice-family@example.test')
    p = story(owner)
    state = c.get(p + '/interview', headers=owner).json()
    assert state['speaker'] == 'family' and state['question'] == 'What year were they born?'
    c.post(p + '/interview', headers=owner, json={'revision': state['revision'], 'answer': 'I was born in 1991.'})
    assert not [f for f in c.get(p + '/intelligence', headers=owner).json()['facts'] if f['field'] == 'birth_year']


def test_recordings_are_private_until_answered_and_unfinished_ones_wait(whisper, monkeypatch):
    owner = account('v21-voice-priv-owner@example.test'); relative = account('v21-voice-priv-rel@example.test')
    p = story(owner)
    c.post('/api/join/' + c.post(p + '/invite', headers=owner).json()['token'], headers=relative)
    retake = record(p, owner)
    kept = record(p, owner)
    state = c.put(p + '/interview/speaker', headers=owner, json={'speaker': 'self'}).json()
    # Another member cannot submit the owner's recording as their own answer.
    rel_state = c.get(p + '/interview', headers=relative).json()
    stolen = c.post(p + '/interview', headers=relative, json={'revision': rel_state['revision'], 'answer': 'x', 'voice_media': kept['media_id']})
    assert stolen.status_code == 404
    c.post(p + '/interview', headers=owner, json={'revision': state['revision'], 'answer': kept['transcript'], 'voice_media': kept['media_id']})
    c.post(p + '/publish', headers=owner, json={'public': True})
    voices = c.get(p + '/memorial').json()['voices']
    assert [v['id'] for v in voices] == [kept['media_id']] and retake['media_id'] not in str(voices)
    assert voices[0]['narrator'] == 'self' and voices[0]['question'] == 'What year were you born?'
    assert [s['locator'] for s in voices[0]['segments']] == ['0.00–3.10s', '3.40–7.90s']
    # Unsupported formats and missing speech recognition are reported before anything is stored.
    assert c.post(p + '/interview/voice', headers=owner, files={'file': ('a.txt', b'hi', 'text/plain')}).status_code == 415
    monkeypatch.setattr(media_intelligence, 'unavailable', lambda mime: 'Speech transcription is not configured.')
    assert c.post(p + '/interview/voice', headers=owner, files={'file': ('a.webm', b'x', 'audio/webm')}).status_code == 503


def test_pauses_split_unpunctuated_transcripts():
    """Speech recognition often omits full stops; each heard pause still ends a quotable passage."""
    from memory_assistant import answer
    doc = {'id': 'v', 'body': 'I was born in Lisbon in 1941 Later I worked as a nurse for 30 years', 'narrator': 'self',
           'media_id': 'rec', 'segments': [{'start': 0.0, 'end': 3.0, 'char_start': 0, 'char_end': 28},
                                           {'start': 4.0, 'end': 7.0, 'char_start': 29, 'char_end': 67}]}
    born = answer('Where was Ines born?', [doc], subject='Ines Calloway', relation='Grandmother')['evidence'][0]
    work = answer('What did Ines do for work?', [doc], subject='Ines Calloway', relation='Grandmother')['evidence'][0]
    assert (born['quote'], born['locator']) == ('I was born in Lisbon in 1941', '0.00–3.00s')
    assert (work['quote'], work['locator']) == ('Later I worked as a nurse for 30 years', '4.00–7.00s')
    assert doc['body'][work['start']:work['end']] == work['quote']


def test_unpunctuated_transcript_does_not_invent_people():
    """'…in Mysuru He taught me' (no full stop) must not make 'Mysuru' a person, which would hide the birthplace."""
    from memory_assistant import answer
    docs = [{'id': 'a', 'body': 'My grandmother Meera was born in Mysuru in 1942.'},
            {'id': 'b', 'body': 'My father was a school headmaster in Mysuru He taught me to love the stars', 'narrator': 'self'}]
    r = answer('Where was Nani born?', docs, subject='Meera Anand', relation='Grandmother')
    assert r['answerability'] == 'answered' and r['evidence'][0]['source_id'] == 'a'
    r = answer("What did Meera's father do?", docs, subject='Meera Anand', relation='Grandmother')
    assert r['evidence'][0]['source_id'] == 'b'


def test_in_their_own_words_he_and_she_are_someone_else():
    """'My father was a headmaster. He taught me to love the stars.' recorded by Meera is about her father."""
    from intelligence import extract
    from memory_assistant import answer
    docs = [{'id': 'a', 'body': "Whenever we rushed, Nani would say, 'Slow hands make the best bread.'"},
            {'id': 'b', 'body': 'My father was a school headmaster in Mysuru. He taught me to love the stars.',
             'narrator': 'self', 'interview_field': 'education'}]
    facts = extract(docs, subject='Meera Anand', relation='Grandmother')['facts']
    assert not [f for f in facts if f['source_id'] == 'b']  # neither "education" nor "legacy" for Meera
    said = answer('What did Nani always say?', docs, subject='Meera Anand', relation='Grandmother')
    assert [e['source_id'] for e in said['evidence']] == ['a']
