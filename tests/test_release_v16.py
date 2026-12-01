from test_app import c
from pathlib import Path

def test_workspace_uses_original_brand_and_feature_navigation():
    page=c.get('/workspace').text
    assert '/assets/heartstrings-new-logo-icon-full-DTGhBu6R.png' in page
    assert c.get('/assets/heartstrings-new-logo-icon-full-DTGhBu6R.png').status_code==200
    assert c.get('/static/workspace.css').status_code==200
    assert '<script src="/static/workspace.js"></script>' in page
    script=c.get('/static/workspace.js').text
    assert 'StoryThread sections' in script
    for section in ('life-memories','memory-vault','share-memory','story-guide','ask-memories'):
        assert f"id: '{section}'" in script
    assert c.get('/?story=legacy').text==page
    assert c.get('/?invite=legacy').text==page
