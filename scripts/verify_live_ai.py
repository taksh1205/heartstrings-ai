"""Opt-in real-model acceptance check. Missing models fail; no mocks or downloads.

This is a small functional probe, not a model quality benchmark.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def check_embeddings():
    from retrieval import retrieve
    path = Path(os.environ['HEARTSTRINGS_EMBEDDING_MODEL'])
    if not path.is_dir():
        raise ValueError('Configure an existing local embedding model directory')
    docs = [{'id':'garden','body':'She cultivated roses and orchids in her garden.'},
            {'id':'work','body':'She repaired bicycles at her workshop.'}]
    result = retrieve('flower gardening', docs, mode='hybrid-neural')
    if not result or result[0]['id'] != 'garden' or result[0]['retrieval_backend'] != 'hybrid-neural':
        raise ValueError('Neural retrieval probe did not retrieve the expected memory')
    return {'expected':'garden','top_source':result[0]['id'],'backend':result[0]['retrieval_backend']}


def check_reranking():
    from retrieval import retrieve
    for name in ('HEARTSTRINGS_EMBEDDING_MODEL', 'HEARTSTRINGS_RERANK_MODEL'):
        if not Path(os.environ[name]).is_dir():
            raise ValueError(f'Configure local model directory: {name}')
    docs = [{'id':'a','body':'Her garden contained orchids and roses.'},
            {'id':'b','body':'She painted a garden fence blue.'}]
    result = retrieve('Which flowers were in her garden?', docs, mode='neural-rerank')
    if not result or result[0]['id'] != 'a' or 'first_stage_score' not in result[0]:
        raise ValueError('Cross-encoder did not rank expected evidence first')
    return {'top_source':result[0]['id'], 'backend':result[0]['retrieval_backend']}


def check_llm():
    from memory_assistant import answer
    if not os.getenv('HEARTSTRINGS_LOCAL_LLM_MODEL'):
        raise ValueError('Configure HEARTSTRINGS_LOCAL_LLM_MODEL and run local Ollama')
    result = answer('What flowers did she grow?', [{'id':'a','body':'She grew roses and orchids.'}], use_local_model=True)
    if result['mode'] != 'local LLM evidence selection' or result['warning'] or not result['evidence']:
        raise ValueError('Live local LLM evidence selection did not complete')
    if result['answer'] != 'She grew roses and orchids.':
        raise ValueError('Unexpected evidence selected')
    return {'mode':result['mode'],'answer':result['answer']}


def check_speech():
    from media_intelligence import process
    if not Path(os.environ['HEARTSTRINGS_WHISPER_MODEL']).is_dir():
        raise ValueError('Configure an existing local speech model directory')
    engine = shutil.which('espeak-ng') or shutil.which('espeak')
    if not engine:
        raise ValueError('Install espeak-ng to generate a fictional audio fixture')
    with tempfile.TemporaryDirectory() as temp:
        wav = Path(temp)/'synthetic.wav'
        subprocess.run([engine,'-s','140','-w',str(wav),'She grew roses in her garden.'],check=True,timeout=30)
        segments = process(wav,'audio/wav')
        transcript = ' '.join(s['text'] for s in segments)
        if 'roses' not in transcript.casefold() or 'garden' not in transcript.casefold():
            raise ValueError('Speech probe did not recognize expected words')
        return {'transcript':transcript,'segments':segments,'fixture':'synthetic speech'}


def check_storyguide():
    from interview import model_plan, QUESTIONS
    state={'field':'interest','question':QUESTIONS['interest'],'complete':False,'evidence':[], 'history':[{'field':'career','answer':'She worked at a library.'}], 'revision':1,'mode':'deterministic interview planner'}
    result=model_plan(state)
    if result['mode']!='local LLM question selection' or result['field']!='interest' or result.get('warning'):
        raise ValueError('Live interview model did not select a valid prompt')
    return {'mode':result['mode'],'question':result['question']}


def check_entailment():
    from neural_evidence import validate
    for key in ('HEARTSTRINGS_QA_MODEL','HEARTSTRINGS_NLI_MODEL'):
        if not Path(os.environ[key]).is_dir(): raise ValueError('Missing local model: '+key)
    evidence=[{'quote':'Mira was born in Pune in 1948.'}]
    accepted, mode, warning=validate('Where was Mira born?',evidence)
    if mode!='qa_nli' or warning or not accepted: raise ValueError('Positive QA/NLI probe failed')
    rejected, mode, warning=validate('Where was Mira born?',[{'quote':'Mira visited Pune in 1948.'}])
    if mode!='qa_nli' or warning or rejected: raise ValueError('Negative QA/NLI probe failed')
    return {'positive_accepted':True,'negative_rejected':True}


def check_video_speech():
    from media_intelligence import process
    if not Path(os.environ['HEARTSTRINGS_WHISPER_MODEL']).is_dir(): raise ValueError('Missing speech model')
    engine=shutil.which('espeak-ng') or shutil.which('espeak')
    if not engine or not shutil.which('ffmpeg'): raise ValueError('espeak and ffmpeg required')
    with tempfile.TemporaryDirectory() as temp:
        wav=Path(temp)/'synthetic.wav'; video=Path(temp)/'synthetic.mp4'
        subprocess.run([engine,'-s','140','-w',str(wav),'She grew roses in her garden.'],check=True,timeout=30)
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=320x240:r=10','-i',str(wav),'-shortest','-c:v','mpeg4','-c:a','aac',str(video)],check=True,timeout=30)
        segments=process(video,'video/mp4'); transcript=' '.join(s['text'] for s in segments)
        if 'roses' not in transcript.casefold() or 'garden' not in transcript.casefold(): raise ValueError('Video audio probe failed')
        return {'transcript':transcript,'segments':segments,'fixture':'synthetic video with speech'}


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--component',choices=['embeddings','reranking','llm','speech','storyguide','entailment','video_speech','all'],default='all')
    args=parser.parse_args()
    checks={'embeddings':check_embeddings,'reranking':check_reranking,'llm':check_llm,'speech':check_speech,'storyguide':check_storyguide,'entailment':check_entailment,'video_speech':check_video_speech}
    rows=[]
    for name, fn in checks.items():
        if args.component not in (name,'all'):
            continue
        started=time.perf_counter()
        try:
            row={'component':name,'status':'passed','evidence':fn()}
        except Exception as exc:
            row={'component':name,'status':'failed','reason':str(exc),'error_type':type(exc).__name__}
        row['elapsed_seconds']=round(time.perf_counter()-started,3)
        rows.append(row)
    print(json.dumps({'scope':'real local model functional probes, not quality metrics','results':rows},indent=2))
    sys.exit(0 if all(r['status']=='passed' for r in rows) else 1)
