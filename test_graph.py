from tempfile import TemporaryDirectory
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
import studio

with TemporaryDirectory() as tmp, sync_playwright() as pw:
    root = Path(tmp)
    studio.statefile = root/'state.json'
    studio.courses = folder = root/'course'
    samples = {
        'A.md':'# Alpha\n\n[[B|see]]\n\n|Note|Key|\n|---|---|\n|[[B]]|test|\n\n [B](sub/B.md#x) [[D]]\n\n`[[C]]`\n\n```\n[[C]]\n```',
        'sub/B.md':'# Beta\n\n## Detail\n\n[See](../C.md)',
        'C.md':'# Gamma\n\n[[Alpha]]',
        'sub/D.md':'# First', 'other/D.md':'# Other'}
    for name, body in samples.items():
        (folder/name).parent.mkdir(parents=True,exist_ok=True)
        (folder/name).write_text(body,encoding='utf8')
    studio.remember('A.md')
    server = make_server('127.0.0.1',0,studio.app)
    studio.port = server.server_port
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser = pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe')
    page = browser.new_page()
    page.set_default_timeout(4500)
    errors = []
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(f'http://127.0.0.1:{studio.port}')
    page.locator('#book table a.lesson-link').wait_for()
    assert page.locator('#book a.lesson-link').all_text_contents()==['see','B','B']
    assert page.locator('#book code a').count()==0
    assert '[[D]]' in page.locator('#book').inner_text()
    page.click('#openGraph')
    graph = page.locator('#knowledgeGraph')
    graph.locator('circle').first.wait_for()
    assert graph.locator('circle').count()==5
    assert graph.locator('line').count()==3
    assert graph.locator('.kg-info button').all_text_contents()[1:]==['Gamma','Beta']
    graph.locator('svg text',has_text='Beta').hover()
    assert graph.locator('g[data-linked] text').all_text_contents()==['Alpha','Gamma']
    assert graph.locator('line[data-linked]').count()==2
    assert graph.locator('line:not([data-linked])').evaluate('e=>+getComputedStyle(e).opacity')<0.2
    assert graph.locator('.kg-info strong').inner_text()=='Alpha'
    graph.locator('.kg-info').hover()
    assert not graph.locator('[data-preview]').count()
    assert graph.locator('.selected text').text_content()=='Alpha'
    graph.get_by_text('仅看相邻').click()
    assert graph.locator('circle').count()==3
    graph.locator('input[type=checkbox]').check()
    assert graph.locator('.section').count()==1
    graph.locator('input[type=search]').fill('sub/B')
    graph.locator('.section circle').hover()
    assert graph.locator('g[data-linked] text').all_text_contents()==['Beta']
    assert graph.locator('line[data-linked]').count()==1
    assert graph.locator('.section').evaluate('e=>+getComputedStyle(e).opacity')==1
    graph.locator('.kg-info').hover()
    assert graph.locator('.section').evaluate('e=>+getComputedStyle(e).opacity')<0.2
    graph.locator('.kg-info button').click()
    graph.locator('.kg-open').click()
    page.locator('#book h1',has_text='Beta').wait_for()
    assert not errors, errors
    assert all((folder/name).read_text(encoding='utf8')==body for name,body in samples.items())
    browser.close()
    server.shutdown()
    print('graph OK')
