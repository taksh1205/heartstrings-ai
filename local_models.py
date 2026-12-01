"""Loopback-only JSON model transport for a local LLM.

Family memories never leave the machine: the endpoint must resolve to a loopback address,
proxies and redirects are disabled, responses are size-bounded, and decoding is constrained to
a JSON schema. Two local servers are supported:

* ``HEARTSTRINGS_LLM_API=ollama`` (default): Ollama at http://127.0.0.1:11434
* ``HEARTSTRINGS_LLM_API=openai``: an OpenAI-compatible server such as llama.cpp's
  ``llama-server`` at ``HEARTSTRINGS_LLM_URL`` (default http://127.0.0.1:8080/v1)

``HEARTSTRINGS_LOCAL_LLM_MODEL`` names the model and switches the feature on.
"""
import ipaddress
import json
import os
import socket
import urllib.parse
import urllib.request

MAX_RESPONSE = 1024 * 1024


def _loopback(url):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != 'http' or not parsed.hostname:
        raise ValueError('Local model URL must be http://<loopback>:<port>')
    try:
        addresses = {info[4][0] for info in socket.getaddrinfo(parsed.hostname, parsed.port or 80)}
    except OSError as exc:
        raise ValueError('Local model host does not resolve') from exc
    if not addresses or not all(ipaddress.ip_address(a.split('%')[0]).is_loopback for a in addresses):
        raise ValueError('Local model URL must resolve to a loopback address')
    return url


def _post(url, payload, timeout):
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(_loopback(url), data=json.dumps(payload).encode(),
                                     headers={'Content-Type': 'application/json'})
    with opener.open(request, timeout=timeout) as response:
        body = response.read(MAX_RESPONSE + 1)
    if len(body) > MAX_RESPONSE:
        raise ValueError('Oversized model response')
    return json.loads(body)


def chat_json(system, data, schema=None, max_tokens=96, timeout=None):
    """Send one system + user turn and return the parsed JSON object the model produced."""
    model = os.environ['HEARTSTRINGS_LOCAL_LLM_MODEL']
    timeout = timeout or float(os.getenv('HEARTSTRINGS_LLM_TIMEOUT', '60'))
    messages = [{'role': 'system', 'content': system},
                {'role': 'user', 'content': json.dumps(data, ensure_ascii=False)}]
    if os.getenv('HEARTSTRINGS_LLM_API', 'ollama') == 'openai':
        base = os.getenv('HEARTSTRINGS_LLM_URL', 'http://127.0.0.1:8080/v1').rstrip('/')
        payload = {'model': model, 'messages': messages, 'temperature': 0, 'seed': 42,
                   'max_tokens': max_tokens}
        if schema:
            payload['response_format'] = {'type': 'json_schema',
                                          'json_schema': {'name': 'answer', 'strict': True, 'schema': schema}}
        else:
            payload['response_format'] = {'type': 'json_object'}
        result = _post(base + '/chat/completions', payload, timeout)
        content = result['choices'][0]['message']['content']
    else:
        payload = {'model': model, 'stream': False, 'format': schema or 'json', 'messages': messages,
                   'options': {'temperature': 0, 'seed': 42, 'num_predict': max_tokens}}
        content = _post('http://127.0.0.1:11434/api/chat', payload, timeout)['message']['content']
    return json.loads(content)


def model_name():
    return os.getenv('HEARTSTRINGS_LOCAL_LLM_MODEL')
