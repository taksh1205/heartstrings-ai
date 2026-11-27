"""Loopback-only JSON model transport, with bounded responses and no redirects."""
import json
import os
import urllib.request


def chat_json(system, data):
    model = os.environ['HEARTSTRINGS_LOCAL_LLM_MODEL']
    payload = {'model': model, 'stream': False, 'format': 'json',
               'options': {'temperature': 0, 'num_predict': 96},
               'messages': [{'role': 'system', 'content': system},
                            {'role': 'user', 'content': json.dumps(data)}]}
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    req = urllib.request.Request('http://127.0.0.1:11434/api/chat', data=json.dumps(payload).encode(), headers={'Content-Type':'application/json'})
    with opener.open(req, timeout=15) as response:
        body = response.read(1048577)
    if len(body) > 1048576:
        raise ValueError('Oversized model response')
    return json.loads(json.loads(body)['message']['content'])
