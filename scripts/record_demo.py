"""Record an approximately two-minute walkthrough of the actual running app.
Only fictional data; no simulated responses, overlays, or website modifications.
Requires Playwright Chromium and FFmpeg. Fails before publishing incomplete artifacts.
"""
import json, os, shutil, subprocess, tempfile, time, uuid
from pathlib import Path
from playwright.sync_api import sync_playwright, expect


def record(output):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(f'Choose a new evidence directory: {output}')
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        raise RuntimeError('FFmpeg and ffprobe are required for MP4 capture')
    output.parent.mkdir(parents=True, exist_ok=True)
    base = os.getenv('BASE_URL','http://127.0.0.1:8000').rstrip('/')
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        scratch=Path(scratch)
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--no-sandbox'])
            context=browser.new_context(viewport={'width':1440,'height':900},record_video_dir=str(scratch),record_video_size={'width':1440,'height':900},accept_downloads=True)
            page=context.new_page();errors=[]; page.on('pageerror',lambda exc:errors.append(str(exc)))
            begin=time.monotonic(); scenes=[]
            def scene(name, end, locator=None):
                if locator: locator.scroll_into_view_if_needed()
                page.wait_for_timeout(500)
                page.screenshot(path=str(scratch/(name+'.png')),animations='disabled')
                scenes.append({'name':name,'elapsed_seconds':round(time.monotonic()-begin,2)})
                page.wait_for_timeout(max(0,(begin+end-time.monotonic())*1000))
            try:
                page.goto(base+'/');expect(page.get_by_text('A memory your family can return to, again and again.',exact=False)).to_be_visible(timeout=15000)
                scene('01-homepage',12)
                page.goto(base+'/workspace');page.locator('#email').fill('demo-'+uuid.uuid4().hex[:8]+'@example.test');page.locator('#password').fill('fictional-password-123');page.get_by_role('button',name='Create account').click()
                page.locator('#name').fill('Meera Anand — fictional demo');page.locator('#relation').fill('Grandmother');page.get_by_role('button',name='Create a StoryThread').click();expect(page.locator('#life-memories')).to_be_visible()
                scene('02-storythread',30,page.locator('#life-memories'))
                page.locator('#memory').fill('She grew orchids in her garden.');page.get_by_role('button',name='Save memory').click();expect(page.get_by_text('She grew orchids in her garden.',exact=True)).to_be_visible()
                scene('03-memory',47,page.locator('#life-memories'))
                page.get_by_role('button',name='Start / resume interview').click();expect(page.get_by_role('textbox',name='Interview answer')).to_be_visible()
                page.get_by_role('textbox',name='Interview answer').fill('1948');page.get_by_role('button',name='Save answer').click();expect(page.locator('#interview')).to_contain_text('1 of 4')
                scene('04-storyguide',68,page.locator('#interview'))
                page.get_by_role('textbox',name='Interview answer').fill('Pune');page.get_by_role('button',name='Save answer').click();expect(page.locator('#interview')).to_contain_text('2 of 4')
                page.get_by_role('button',name='Review extracted facts').click();expect(page.locator('#facts')).to_contain_text('1948');expect(page.locator('#facts')).to_contain_text('Pune')
                scene('05-fact-review',84,page.locator('#facts'))
                page.locator('#question').fill('What flowers did she grow?');page.get_by_role('button',name='Memory companion').click();expect(page.locator('#answer')).to_contain_text('orchids');expect(page.locator('#answer')).to_contain_text('Evidence:')
                scene('06-grounded-answer',103,page.locator('#ask-memories'))
                page.locator('#question').fill('What was her salary?');page.get_by_role('button',name='Memory companion').click();expect(page.locator('#answer')).to_contain_text('No matching preserved memory was found.')
                scene('07-unsupported-question',120,page.locator('#ask-memories'))
                assert not errors,errors
                video=page.video
            finally:
                context.close();browser.close()
        raw=Path(video.path()); mp4=scratch/'heartstrings-demo.mp4'
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(raw),'-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(mp4)],check=True,timeout=180)
        duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(mp4)],text=True))
        if not 105 <= duration <= 150: raise RuntimeError(f'Unexpected demo duration: {duration}s')
        (scratch/'capture-manifest.json').write_text(json.dumps({'source':'Actual browser execution of HeartStrings, fictional archive, default local-first AI mode','duration_seconds':duration,'scenes':scenes,'page_errors':errors},indent=2))
        output.mkdir()
        for f in scratch.iterdir():
            if f.suffix in ('.png','.mp4','.json'): shutil.copy2(f,output/f.name)
    print(f'Captured verified browser demo: {output}')

if __name__=='__main__': record(os.getenv('HEARTSTRINGS_DEMO_OUTPUT','demo-evidence'))
