from pathlib import Path
from tempfile import TemporaryDirectory
import threading,subprocess,sys,json
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
import studio

with TemporaryDirectory() as tmp,sync_playwright() as pw:
    root=Path(tmp)
    studio.statefile=root/'reading.json'
    studio.courses=root/'course'
    folder=studio.courses
    folder.mkdir()
    lesson=folder/'01.md'
    lesson.write_text('# test',encoding='utf8')
    studio.remember('01.md')
    server=make_server('127.0.0.1',0,studio.app)
    studio.port=server.server_port
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe')
    page=browser.new_page()
    page.set_default_timeout(4000)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('dialog',lambda d:d.accept())
    page.goto(f'http://127.0.0.1:{studio.port}/?home')
    def click(name):
        page.locator('#courseHome' if name=='教学模板' else '#templatePanel').get_by_role('button',name=name,exact=True).first.click()
    click('教学模板')
    click('用 AI 创建')
    panel=page.locator('#templatePanel')
    panel.locator('textarea').first.fill('学习电路')
    panel.locator('select').select_option(index=1)
    assert '学习电路' in panel.locator('textarea').last.input_value()
    click('导入 AI 定稿')
    body='# 电路\n先讲电流路径\n- [ ] 核对方向'
    panel.locator('textarea').fill(body)
    click('保存到模板库')
    panel.get_by_text('编辑',exact=True).wait_for()
    click('绑定课程')
    panel.get_by_text('查看课程副本').wait_for()
    def cli(*args):
        return json.loads(subprocess.check_output([sys.executable,'-X','utf8','studio.py','--folder',str(folder),*args]))
    assert cli('template')['checks']==['核对方向']
    click('编辑')
    panel.locator('textarea').fill(body+' 变化')
    click('保存到模板库')
    click('查看课程副本')
    with page.expect_download() as download:
        click('导出 Markdown')
    assert download.value.path().read_text('utf8')==body
    click('返回模板库')
    click('解除绑定')
    panel.get_by_text('使用默认教学规则').wait_for()
    assert cli('template') is None
    click('删除')
    panel.get_by_text('编辑',exact=True).wait_for(state='detached')
    click('绑定课程')
    panel.get_by_text('查看课程副本').wait_for()
    assert len(cli('template')['checks'])==6
    assert studio.files()==['01.md']
    args=dict(action='review',ids=[],instructions='')
    task=studio.coop.create(lesson,studio.read('01.md'),args,None,studio.templates.bound(folder))
    assert cli('task',task['id'])['teaching']==cli('template')
    assert studio.coop.create(lesson,studio.read('01.md'),args,None)['id']!=task['id']
    assert not errors,errors
    browser.close()
    server.shutdown()
    print('templates passed')
