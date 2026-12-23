from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import studio
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright

with TemporaryDirectory() as tmp,sync_playwright() as pw:
    root=Path(tmp)
    studio.statefile=root/'reading.json'
    paths=[]
    for i in range(8):
        folder=root/f'课程{i}'
        folder.mkdir()
        (folder/'01.md').write_text('# 第一课',encoding='utf8')
        (folder/'02.md').write_text('# 第二课\n\n'+'学习内容\n\n'*90,encoding='utf8')
        paths.append(folder)
        studio.courses=folder
        studio.remember('02.md')
        studio.remember('02.md',dict(y=640,depth=1,open=[]))
    def recent():
        return [Path(p).name for p in studio.load_state()['recent']]
    assert recent()==[f'课程{i}' for i in [7,6,5,4,3]]
    srv=make_server('127.0.0.1',0,studio.app)
    studio.port=srv.server_port
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe')
    page=browser.new_page()
    page.set_default_timeout(4500)
    errors=[]
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    base=f'http://127.0.0.1:{studio.port}/'
    page.goto(base+'?home')
    home=page.locator('#courseHome')
    home.wait_for()
    assert page.locator('.courseRecent .courseRow').count()==5
    page.locator('.resume button').last.click()
    page.locator('.coursePins .courseRow').wait_for()
    assert '课程7' not in recent()
    for i in [0,1,2,3,4,5,6,4]:
        studio.courses=paths[i]
        studio.remember('02.md')
    studio.courses=root
    studio.resume_folder()
    assert studio.courses==paths[4] and recent()==['课程4','课程6','课程5','课程3','课程2']
    page.reload()
    page.locator('.coursePins b').wait_for()
    assert page.locator('.coursePins b').inner_text()=='课程7'
    assert page.locator('.courseRecent .courseRow').count()==5
    page.locator('.coursePins b').click()
    page.wait_for_function("doc?.name==='02.md'&&!restoring && scrollY===640")
    assert studio.courses==paths[7] and len(recent())==5
    from unittest.mock import patch
    with patch('studio.explorer_window.reveal') as launch:
        with page.expect_response(lambda r:r.url.endswith('/api') and 'revealCourse' in (r.request.post_data or '')) as response:
            page.locator('.menuTab').nth(0).click()
            page.locator('#revealCourse').click()
        assert response.value.ok
        launch.assert_called_once_with(paths[7])
        assert page.evaluate('doc.name')=='02.md'
    page.locator('.menuTab').nth(0).click()
    page.locator('.homeSwitch').click()
    page.locator('.coursePins .courseRow button').last.click()
    page.locator('.coursePins .courseRow').wait_for(state='detached')
    assert recent()[0]=='课程7' and len(recent())==5
    page.locator('.courseRecent .courseRow').last.get_by_text('移除').click()
    page.wait_for_function("document.querySelectorAll('.courseRecent .courseRow').length===4")
    assert (paths[3]/'02.md').is_file()
    page.locator('.courseRecent b').nth(1).click()
    page.wait_for_function("doc?.workspace.endsWith('课程4')&&!restoring")
    page.locator('.menuTab').nth(0).click()
    page.locator('.homeSwitch').click()
    home.wait_for()
    paths[7].rename(root/'moved')
    messages=[]
    def collect(dialog):
        messages.append(dialog.message)
        dialog.accept()
    page.on('dialog',collect)
    page.locator('.courseRecent b').filter(has_text='课程7').click()
    page.wait_for_timeout(150)
    assert messages and '目录不可用' in messages[-1],messages
    assert studio.courses==paths[4] and studio.load_state()['folder']==str(paths[4])
    assert home.is_visible()
    page.get_by_text('返回阅读',exact=True).click()
    assert not errors,errors
    browser.close()
    srv.shutdown()
    print('Course home PASS')
