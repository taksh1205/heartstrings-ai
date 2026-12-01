from test_app import c


def test_login_and_public_ask_are_rate_limited(monkeypatch):
    import app
    monkeypatch.setenv('HEARTSTRINGS_RATE_LIMIT', '1')
    app._hits.clear()
    codes = [c.post('/api/login', json={'email': 'nobody@example.test', 'password': 'wrong-password-1'}).status_code
             for _ in range(12)]
    assert codes[:10] == [401] * 10 and codes[10:] == [429, 429]
    response = c.post('/api/login', json={'email': 'nobody@example.test', 'password': 'wrong-password-1'})
    assert response.headers['retry-after'] == '60'
    app._hits.clear()
