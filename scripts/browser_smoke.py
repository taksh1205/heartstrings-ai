"""Run against a local disposable server; uses fictional data only."""
import os,uuid
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--no-sandbox'])
    output=os.getenv('HEARTSTRINGS_BROWSER_EVIDENCE')
    if output: Path(output).mkdir(parents=True,exist_ok=True)
    context=browser.new_context(viewport={'width':1440,'height':1000}, **({'record_video_dir':output} if output else {}))
    page=context.new_page(); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    base=os.getenv('BASE_URL','http://127.0.0.1:8000').rstrip('/')
    page.goto(base+'/'); expect(page.locator('body')).to_contain_text('HeartStrings')
    if output: page.screenshot(path=str(Path(output)/'01-homepage.png'),full_page=True,animations='disabled')
    page.goto(base+'/workspace')
    page.locator('#email').fill(uuid.uuid4().hex+'@example.test');page.locator('#password').fill('fictional-password-123');page.get_by_role('button',name='Create account').click()
    page.locator('#name').fill('Synthetic family member');page.locator('#relation').fill('Grandparent');page.get_by_role('button',name='Create a StoryThread').click()
    page.locator('#memory').fill('She loved growing orchids.');page.get_by_role('button',name='Save memory').click();expect(page.get_by_text('She loved growing orchids.',exact=True)).to_be_visible()
    page.locator('#question').fill('orchids');page.get_by_role('button',name='Search memories').click();expect(page.locator('#answer')).to_contain_text('She loved growing orchids.')
    page.get_by_role('button',name='Start / resume interview').click();expect(page.locator('#interview textarea')).to_be_visible();page.get_by_role('button',name='Skip question').click();expect(page.locator('#interview textarea')).to_be_visible()
    if output: page.screenshot(path=str(Path(output)/'02-workspace.png'),full_page=True,animations='disabled')
    assert not errors,errors
    context.close()
    browser.close();print('Browser smoke: registration, story creation, memory, search, interview passed')
