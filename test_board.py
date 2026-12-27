"""Isolated browser and model request checks for the reading board."""
import json
import logging
import threading
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz
from flask import Flask, request
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

import pdf_export
import pdf_sources
import studio

logging.getLogger('werkzeug').setLevel(logging.ERROR)
received = []
mock = Flask('board_model')


@mock.get('/v1/models')
def models():
    return dict(data=[dict(id='test')])


@mock.post('/v1/chat/completions')
def answer():
    received.append(request.json['messages'][0]['content'])
    return dict(choices=[dict(message=dict(content='模拟答案 Alpha Beta'))])


def serve(app):
    server = make_server('127.0.0.1', 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


with TemporaryDirectory() as tmp, sync_playwright() as pw:
    root = Path(tmp)
    studio.courses = folder = root / 'course'
    folder.mkdir()
    studio.statefile = root / 'reading.json'
    studio.ports.home = root / 'config'
    model = serve(mock)
    studio.ports.save('model', model.server_port)
    name = '01.md'
    (folder/name).write_text('# First\n\nSource text for reading\n', encoding='utf8')
    (folder/'02.md').write_text('# Second\n\nCross document material', encoding='utf8')
    pdf = root/'ref.pdf'
    with fitz.open() as f:
        f.new_page().insert_text((70, 100), 'Formula sample')
        f.save(pdf)
    pdf_sources.register(studio.statefile, folder, [pdf])
    studio.remember(name)
    def add(kind, text, parent=''):
        return studio.append(name, studio.read(name)['rev'], kind, text, '', parent)
    q = add('Q','shared question')
    a = add('A','common answer',q)
    left = add('Q','LEFT_ONLY',a)
    right = add('Q','RIGHT_ONLY',a)
    server = serve(studio.app)
    studio.port = server.server_port
    browser = pw.chromium.launch(executable_path=pdf_export.find_browser())
    p = browser.new_page(viewport={'width':1500,'height':960})
    errors = []
    p.on('pageerror',lambda e: (errors.append(str(e)),print(e)))
    p.on('dialog',lambda d: (print('dialog',d.message),d.accept()))
    p.set_default_timeout(5000)
    loc = p.locator
    def click(label,scope='.tbTools'):
        loc(scope).get_by_text(label,exact=True).click()
    def card(rid):
        return f'.tbCard[data-id="{rid}"]'
    def ready():
        p.wait_for_function("doc && !restoring")
        loc('#openBoard').click()
        loc(card(q)).wait_for()
    def save():
        p.wait_for_function("document.querySelector('.tbStatus').textContent==='布局已保存'")
    def send(question):
        loc('.tbDialog textarea').fill(question)
        click('预览上下文','.tbDialog')
        loc('.tbPreview:not(:empty)').wait_for()
        text = loc('.tbPreview').inner_text()
        click('发送并保存','.tbDialog')
        loc('.tbDialog').wait_for(state='hidden')
        p.wait_for_function("n=>[...document.querySelectorAll('.tbText')].some(e=>e.textContent===n)",arg=question)
        p.wait_for_function("n=>document.querySelectorAll('.tbText').length>=n",arg=len(studio.read(name)['records']))
        return text
    try:
        p.goto(f'http://127.0.0.1:{studio.port}')
        ready()
        click('无限画布')
        click('总览')
        click('−',card(q)+' .tbHead')
        assert loc(card(q)+' .tbBody').is_hidden()
        click('＋',card(q)+' .tbHead')
        assert loc(card(q)+' .tbBody').is_visible()
        assert loc('.tbWires > path').count()==3
        click('追问',card(left))
        preview = send('branch-one')
        p.wait_for_function("doc.records.length===6")
        assert received[-1]==preview and 'RIGHT_ONLY' not in preview and 'LEFT_ONLY' in preview
        click('总览')
        for rid in (left,right):
            loc(card(rid)+' input').check()
        click('联合提问 · 2')
        all_text=send('merge-two')
        p.wait_for_function("doc.records.length===8")
        assert all_text==received[-1] and all_text.count('shared question')==1
        assert 'LEFT_ONLY' in all_text and 'RIGHT_ONLY' in all_text and 'branch-one' not in all_text
        click('总览')
        h=loc(card(q)+' .tbHead span').bounding_box()
        x,y=h['x']+10,h['y']+5
        p.mouse.move(x,y)
        p.mouse.down()
        p.mouse.move(x+34,y+27,steps=4)
        p.mouse.up()
        loc(card(q)+' select').select_option('3')
        click('手写')
        p.mouse.move(200,600)
        p.mouse.down()
        p.mouse.move(380,680,steps=10)
        p.mouse.up()
        click('手写')
        save()
        layout=json.loads((folder/'.learning-board.json').read_text('utf8'))
        b=layout['boxes'][json.dumps([name,q],separators=(',',':'))]
        assert b['x']>0 and b['status']==3 and len(layout['ink'])==1
        p.reload()
        ready()
        assert loc('.tbInk polyline').count()==1
        click('无限画布')
        click('总览')
        def drag(points):
            p.mouse.move(*points[0])
            p.mouse.down()
            for xy in points[1:]:
                p.mouse.move(*xy,steps=5)
            p.mouse.up()
        def center(selector):
            rect=loc(selector).bounding_box()
            return (rect['x']+rect['width']/2,rect['y']+rect['height']/2)
        sz=center(card(right)+' .tbResize')
        before=loc(card(right)).bounding_box()['width']
        drag([sz,(sz[0]+38,sz[1]+24)])
        assert loc(card(right)).bounding_box()['width']>before
        click('套索')
        x,y=center(card(q))
        drag([(x-40,y-30),(x+40,y-30),(x+40,y+30),(x-40,y+30),(x-40,y-30)])
        assert loc(card(q)+' input').is_checked()
        click('清空选择')
        drag([center(card(left)+' .tbPort'),center(card(right)+' .tbHead')])
        assert loc('.tbDialog .tbSources input:checked').count()==4
        click('关闭','.tbDialog')
        loc(card(a)+' .tbText').evaluate("""el=>{
          const range=document.createRange(),t=el.querySelector('p').firstChild
          range.setStart(t,0);range.setEnd(t,6)
          getSelection().removeAllRanges();getSelection().addRange(range)
          el.dispatchEvent(new MouseEvent('mouseup',{bubbles:true}))
        }""")
        click('选段追问',card(a))
        loc('.tbDialog textarea').fill('selection')
        click('预览上下文','.tbDialog')
        loc('.tbPreview:not(:empty)').wait_for()
        partial=loc('.tbPreview').inner_text()
        assert 'common' in partial and 'common answer' not in partial
        click('关闭','.tbDialog')
        click('笔迹提问')
        loc('.tbDialog img').wait_for()
        click('关闭','.tbDialog')
        click('资料')
        click('02.md','.tbDialog')
        loc('.tbCard[data-id="@"] input').check()
        click('总览')
        loc(card(left)+' input').check()
        click('联合提问 · 2')
        loc('.tbDialog textarea').fill('compare')
        click('预览上下文','.tbDialog')
        loc('.tbPreview:not(:empty)').wait_for()
        cross=loc('.tbPreview').inner_text()
        assert 'Cross document material' in cross and 'LEFT_ONLY' in cross
        loc('.tbSources input').last.uncheck()
        assert loc('.tbDialog .go').is_disabled()
        click('关闭','.tbDialog')
        loc(card(left)+' input').uncheck()
        click('整理专题')
        loc('.tbDialog input[placeholder^="专题"]').fill('综合课')
        click('预览上下文','.tbDialog')
        click('生成初稿','.tbDialog')
        click('保存并加入知识图谱','.tbDialog')
        p.wait_for_function("doc.files.includes('综合课.md')")
        assert '[[02.md]]' in (folder/'综合课.md').read_text('utf8')
        click('专注阅读')
        assert loc('body.focused').count()
        p.evaluate('toggleFocus()')
        loc('#openBoard').click()
        click('资料')
        click('PDF · ref.pdf','.tbDialog')
        loc('.pdf-page-wrap canvas').wait_for()
        loc('#pdfCropMode').click()
        r=loc('.pdf-page-wrap').first.bounding_box()
        x,y=r['x']+40,r['y']+40
        p.mouse.move(x,y)
        p.mouse.down()
        p.mouse.move(x+220,y+140,steps=5)
        p.mouse.up()
        click('放入画布','#pdfPop')
        loc('.tbCard .tbBody img').first.wait_for()
        click('联合提问 · 1')
        send('picture')
        p.wait_for_function("pdfViewer.getNoteDoc().records.length===3")
        assert received[-1][1]['type']=='image_url'
        click('无限画布')
        click('总览')
        import os
        if os.environ.get('LS_BOARD_SCREEN'):
            p.screenshot(path=os.environ['LS_BOARD_SCREEN'])
        pdf_records=studio.read('pdf-notes/ref.md')['records']
        for item in pdf_records[:2]:
            loc(card(item['id'])+' input').check()
        click('联合提问 · 2')
        assert loc('.tbDialog img').count()==1
        click('关闭','.tbDialog')
        click('清空选择')
        click('思考栏')
        loc('#pdfLassoMode').click()
        r=loc('.pdf-page-wrap').first.bounding_box()
        x,y=r['x']+80,r['y']+60
        drag([(x,y),(x+200,y+70),(x,y+160),(x,y)])
        click('放入画布','#pdfPop')
        p.wait_for_function("pdfViewer.getNoteDoc().records.length===4")
        last=studio.read('pdf-notes/ref.md')['records'][-1]
        assert last['source']['rect']['polygon']
        loc(card(last['id'])).wait_for()
        p.wait_for_function("id=>document.querySelector('.tbCard[data-id=\"'+id+'\"] input').checked",arg=last['id'])
        click('原文',card(last['id']))
        p.wait_for_function("pdfViewer.activePdf==='ref.pdf'")
        click('思考栏')
        p.evaluate("pdfViewer.closePdf()")
        p.evaluate("""()=>{
          const node=document.querySelector('#book p')
          const range=document.createRange();range.selectNodeContents(node)
          getSelection().removeAllRanges();getSelection().addRange(range)
          node.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,clientX:510,clientY:280}))
        }""")
        click('放入画布','#pop')
        p.wait_for_function("doc.records.at(-1).text==='原文摘录'")
        assert 'Source text' in studio.read(name)['records'][-1]['anchor']
        click('思考栏')
        p.evaluate("openKnowledgeGraph()")
        click('放入思考画布','#knowledgeGraph')
        p.wait_for_function("document.body.classList.contains('tbSplit')")
        links=p.evaluate("async()=>[...lessonGraph((await api('library')).lessons).get('综合课.md').outgoing].map(n=>n.name)")
        assert '02.md' in links,links
        loc('.tbCard[data-id="@"]').first.wait_for()
        save()
        click('思考栏')
        loc(f'[id="{a}"] .record-body').evaluate('''e=>{
            const range=document.createRange()
            range.selectNodeContents(e)
            getSelection().removeAllRanges();getSelection().addRange(range)
            e.dispatchEvent(new MouseEvent('mouseup',{bubbles:true}))
        }''')
        click('选段追问',f'[id="{a}"]')
        loc('.tbDialog textarea').fill('partial note')
        click('记笔记','.tbDialog')
        p.wait_for_function("doc.records.at(-1).text==='partial note'")
        assert studio.read(name)['records'][-1]['parent']==a
        save()
        import shutil
        copy=root/'copy'
        shutil.copytree(folder,copy)
        import thought_board
        disk=thought_board.layout(copy,{'op':'boardLoad'})
        assert disk['layout']['ink']==layout['ink']
        assert studio.read(name,copy)['records'][-1]['text']=='partial note'
        try:
            thought_board.layout(copy,dict(op='boardSave',version='stale',layout={}))
            raise AssertionError('stale write was accepted')
        except ValueError:
            pass
        assert thought_board.layout(copy,{'op':'boardLoad'})==disk
        assert not errors,errors
        print('Board E2E PASS')
    except Exception:
        print('toast',loc('#toast').text_content(), 'errors',errors)
        print('view',loc('body').get_attribute('class'))
        raise
    finally:
        browser.close()
        server.shutdown()
        model.shutdown()
