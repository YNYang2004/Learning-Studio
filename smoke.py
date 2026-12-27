import studio,threading,tempfile,shutil
from pathlib import Path
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
 for bad in ['.','Design','tools','examples/demo','..']:
  try:studio.validate_folder(bad)
  except ValueError:pass
  else:raise AssertionError(bad)
 studio.courses=Path(tmp)/'courses'
 shutil.copytree('examples',Path(tmp)/'examples')
 studio.seed_example(Path(tmp))
 sample=next(studio.courses.rglob('*.md'))
 original=sample.read_bytes()
 assert not studio.partition_records(original)[1]
 sample.write_bytes(b'private')
 studio.seed_example(Path(tmp))
 assert sample.read_bytes()==b'private'
 sample.write_bytes(original)
 studio.root=Path(tmp)
 studio.ports.home=Path(tmp)/'config'
 studio.statefile=Path(tmp)/'reading.json'
 other=Path(tmp)/'移动 后的课题'
 shutil.copytree(studio.courses/'demo',other)
 studio.select_folder=lambda:str(other)
 srv=make_server('127.0.0.1',0,studio.app)
 studio.port=srv.server_port
 threading.Thread(target=srv.serve_forever,daemon=True).start()
 b=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe')
 page=b.new_page();page.set_default_timeout(3500);page.on('pageerror',lambda e:print(e))
 page.goto(f'http://127.0.0.1:{studio.port}')
 page.locator('h1').wait_for()
 assert page.locator('.brand img').evaluate('i=>i.naturalWidth>0')
 menu=page.locator('.openNav')
 assert menu.is_hidden()
 page.locator('nav .paneIcon').click()
 assert page.locator('nav').is_hidden()
 menu.click();assert page.locator('nav').is_visible() and menu.is_hidden()
 page.locator('#side .rightPane').click()
 assert page.locator('#side').is_hidden()
 page.locator('.openSide').click()
 assert page.locator('#side').is_visible()
 page.locator('#settingsButton').click()
 settings=page.locator('#readerSettings')
 settings.locator('[name=lang]').select_option('en')
 assert settings.locator('h2').inner_text()=='Settings'
 assert settings.locator('input[type=color]').is_hidden()
 settings.locator('[name=accent]').select_option('custom')
 settings.locator('input[type=color]').fill('#c05727')
 settings.locator('[name=tint]').select_option('warm')
 settings.locator('[name=font-size]').select_option('20px')
 settings.locator('[name=startSide]').select_option('hide')
 settings.locator('[name=appearance]').select_option('system')
 page.emulate_media(color_scheme='dark')
 page.wait_for_selector('body.night')
 page.reload();page.wait_for_function('doc && !restoring')
 assert page.locator('#side').is_hidden()
 assert page.evaluate("getComputedStyle(book).fontSize==='20px' && document.body.dataset.tint==='warm' && getComputedStyle(book).getPropertyValue('--reader-accent').trim()==='#c05727'")
 page.locator('#settingsButton').click()
 settings.get_by_text('Reset settings',exact=True).click()
 assert settings.locator('h2').inner_text()=='设置'
 page.keyboard.press('Escape')
 page.locator('.openSide').click()
 page.emulate_media(color_scheme='light')
 page.locator('.menuTab').nth(0).click()
 page.locator('header').get_by_text('打开文件夹').click()
 page.wait_for_function("window.document.querySelector('nav').title.includes('移动 后的课题')")
 page.locator('.menuTab').nth(3).click()
 page.locator('header').get_by_text('Agent 协作').click()
 page.locator('#center button').filter(has_text='模型设置').click()
 page.locator('#modelPort').fill('23456')
 page.get_by_text('保存设置').click()
 page.get_by_text('已保存，下次请求生效').wait_for()
 assert studio.ports.endpoint()=='http://127.0.0.1:23456/v1/'
 page.keyboard.press('Escape')
 page.keyboard.press('Escape')
 assert page.locator('#draft').is_hidden()
 page.locator('#newThought').click()
 page.locator('#book img').first.click()
 page.locator('#pinFigure').wait_for()
 page.locator('#pinFigure section').hover()
 page.mouse.wheel(0,-100)
 page.wait_for_function('zoom>100')
 page.get_by_text('全屏',exact=True).click()
 assert page.locator('#pinFigure.wide').count()==1
 page.get_by_text('还原',exact=True).click()
 page.locator('#pinFigure button').last.click()
 for i,delta in [(0,30),(1,-38)]:
  handle=page.locator('.divider').nth(i)
  rect=handle.bounding_box()
  x=rect['x']+4
  page.mouse.move(x,rect['y']+80);page.mouse.down()
  page.mouse.move(x+delta,rect['y']+80,steps=4);page.mouse.up()
  assert handle.get_attribute('aria-valuenow')==str([270,378][i])
  handle.dblclick()
 assert page.locator('nav #readingPrefs').count()==0 and '阅读设置' not in page.locator('nav').inner_text()
 nav_scroll_style=page.add_style_tag(content='nav .navBody::after{content:"";display:block;height:1400px}')
 assert page.evaluate("""()=>{
  const body=document.querySelector('nav .navBody'), head=document.querySelector('nav .navHeading')
  const topBefore=head.getBoundingClientRect().top
  body.scrollTop=450
  const topAfter=head.getBoundingClientRect().top
  return body.scrollTop>=300 && nav.scrollTop===0 && Math.abs(topAfter-topBefore)<1 && Math.abs(topAfter-nav.getBoundingClientRect().top)<1
 }""")
 nav_scroll_style.evaluate('s=>s.remove()')
 page.locator('#readingSettingsButton').click()
 page.locator('#readingPrefs select').nth(0).select_option('20px')
 page.locator('#readingPrefs select').nth(1).select_option('2')
 page.locator('#readingPrefs select').nth(2).select_option('960px')
 assert page.evaluate("getComputedStyle(book).lineHeight==='40px' && getComputedStyle(book).maxWidth==='960px'")
 for choice in page.locator('#readingPrefs select').all():choice.select_option('')
 page.get_by_text('深色模式',exact=True).click()
 page.locator('.menuTab').nth(2).click()
 page.get_by_text('专注',exact=True).click()
 assert page.locator('aside').is_hidden() and page.locator('nav').is_hidden()
 page.keyboard.press('Escape')
 assert page.locator('aside').is_visible()
 page.reload();page.wait_for_function('doc && !restoring')
 assert page.locator('body.night').count()==1
 page.locator('#readingSettingsButton').click()
 page.get_by_text('浅色模式',exact=True).click()
 page.set_viewport_size({'width':390,'height':780})
 page.wait_for_function("nav.hidden && side.hidden")
 page.locator('.openSide').click()
 assert page.locator('#side').is_visible()
 menu.click()
 assert page.locator('#side').is_hidden()
 page.locator('nav .paneIcon').click()
 assert menu.is_visible()
 page.locator('.menuTab').first.click()
 assert page.locator('.menuPopup:visible').evaluate('p=>p.getBoundingClientRect().right<=innerWidth')
 assert page.locator('header').get_by_text('打开文件夹').is_visible()
 page.keyboard.press('ArrowRight')
 assert page.locator('#readerMenu1').is_visible()
 page.keyboard.press('Escape')
 assert not page.locator('.menuPopup:visible').count()
 page.set_viewport_size({'width':1280,'height':720})
 page.wait_for_function("!nav.hidden && !side.hidden")
 page.locator('#newThought').click()
 page.locator('#draft').fill('临时草稿')
 page.reload()
 page.wait_for_function("doc && !restoring && draft.value==='临时草稿'")
 page.locator('#newThought').click()
 assert page.locator('#draft').is_hidden()
 page.locator('#newThought').click()
 assert page.locator('#draft').evaluate('d=>d.value')=='临时草稿'
 page.locator('#draft').fill('')
 page.locator('#newThought').click()
 page.locator('h1').dblclick()
 assert not page.locator('article textarea').count()
 page.locator('iframe').evaluate("f=>f.scrollIntoView({block:'center'})")
 page.locator('iframe').content_frame.get_by_text('对此状态提问').click()
 q='我不懂  这里\n为什么？  '
 page.wait_for_function('document.querySelector(\x22#quote\x22).textContent.includes(\x22实验快照\x22)')
 page.locator('#draft').fill(q);page.get_by_text('保存提问').click()
 page.locator('.entry').wait_for()
 page.locator('.menuTab').nth(1).click()
 page.locator('header').get_by_text('学习中心 · 搜索').click()
 page.locator('#library input').fill('我不懂')
 assert page.locator('#library .search-context mark').first.inner_text()=='我不懂'
 page.locator('#library select').select_option(index=1)
 page.locator('#library input').fill(q[:4])
 page.locator('#library>div button').first.wait_for()
 page.locator('#library>div button').last.click()
 page.locator('#library select').select_option(index=3)
 page.get_by_text('重新学习',exact=True).click()
 page.keyboard.press('Escape')
 assert page.locator('.record-body').first.text_content()==q
 assert page.locator('.record-title').first.text_content()=='我的问题'
 assert page.locator('.record-origin').first.text_content()=='实验快照'
 assert page.locator('#draft').is_hidden()
 n,r=next(studio.inbox());assert r['text']==q and r['state']['V']==5
 page.locator('.menuTab').nth(3).click()
 page.get_by_text('Agent 协作',exact=True).click()
 page.locator('#bulk').wait_for();page.locator('#bulk').uncheck()
 assert page.locator('#choices input:checked').count()==0
 page.locator('#bulk').check()
 assert page.locator('#choices input:checked').count()==page.locator('#choices input').count()
 assert not page.get_by_text('加入笔记',exact=True).count()
 page.locator('#extra').fill("原文  保留")
 page.locator('#makeTask').click()
 page.wait_for_function("document.querySelector('#instruction').value.includes('LS-')")
 import subprocess,json,sys
 key=page.locator('#instruction').input_value().split()[-1]
 assert '原文  保留' in page.locator('#instruction').input_value()
 page.locator('#makeTask').click()
 page.get_by_text('已复用',exact=False).wait_for()
 assert page.locator('#instruction').input_value().endswith(key)
 page.get_by_text('本课任务记录').click()
 line=page.locator('#task-'+key)
 line.get_by_text('修改说明').click()
 line.locator('textarea').fill('修订文字')
 line.get_by_text('保存并重新复制').click()
 page.wait_for_function("document.querySelector('#instruction').value.includes('修订文字')")
 def cli(cmd):return json.loads(subprocess.check_output([sys.executable,'-X','utf8','studio.py','--folder',str(other),cmd,key],encoding='utf8'))
 assert cli('task')['records'][0]['text']==q
 assert cli('done')['status']=='已完成'
 print('Agent task OK')
 page.keyboard.press('Escape')
 page.reload();page.wait_for_function('doc && !restoring');page.locator('.edit').first.click()
 page.evaluate('window.liveExperiment=book.querySelector("iframe").contentWindow')
 page.locator('article textarea').fill('# 测试标题\n\n')
 page.get_by_text('保存',exact=True).click()
 page.get_by_text('测试标题').wait_for()
 assert page.evaluate('liveExperiment===book.querySelector("iframe").contentWindow')
 assert next(studio.inbox())[1]['text']==q
 rev=studio.read(n)['rev']
 studio.append(n,rev,'A','**答复** 和 $x^2$',r['anchor'],r['id'])
 assert not list(studio.inbox())
 try:studio.save(n,rev,b'conflict')
 except ValueError:pass
 else:raise AssertionError('conflict')
 assert studio.read(n)['records'][0]['text']==q
 page.reload();page.locator('.entry').last.wait_for()
 page.locator('.thread .record-body strong').wait_for()
 assert page.locator('.thread .katex').count()==1
 page.locator('.thread summary').first.click()
 assert page.locator('.entry').last.is_hidden()
 page.locator('.thread summary').first.click()
 page.on('dialog',lambda d:d.accept())
 page.locator('.entry button').filter(has_text='追问').first.click()
 assert page.locator('.entry + #composer #draft').evaluate('d=>document.activeElement===d')
 page.locator('#draft').fill('这个怎么删除？')
 assert page.locator('.draft-actions button').evaluate_all('(bs)=>bs.length===4 && bs[3].id==="discard" && bs.every(b=>b.offsetTop===bs[0].offsetTop)')
 page.locator('#discard .tip').click()
 assert page.locator('#tipCard').is_visible() and page.locator('#draft').evaluate('d=>d.value')=='这个怎么删除？'
 page.keyboard.press('Escape')
 assert not page.locator('#tipCard').is_visible()
 page.get_by_text('删除草稿').click()
 assert page.locator('#draft').evaluate('d=>d.value')=='' and page.locator('#quote').text_content()=='选中正文即可提问'
 assert len(studio.read(n)['records'])==2
 style=page.add_style_tag(content='#side::after,#book::after{content:"";display:block;height:2000px}')
 page.evaluate('''()=>{window.originalSection=book.querySelector("section");window.scrollTo(0,350);side.scrollTop=100}''')
 page.get_by_text('删除',exact=True).first.evaluate('b=>b.click()')
 page.get_by_text('撤销删除').wait_for()
 assert not studio.read(n)['records']
 assert page.evaluate('scrollY===350 && side.scrollTop===100 && originalSection.isConnected')
 page.get_by_text('撤销删除').evaluate('b=>b.click()')
 page.locator('.entry').last.wait_for()
 assert page.evaluate('scrollY===350 && side.scrollTop===100 && originalSection.isConnected')
 style.evaluate('s=>s.remove()')
 assert studio.read(n)['records'][0]['text']==q and len(studio.read(n)['records'])==2
 page.locator('.menuTab').nth(0).click()
 with page.expect_download(timeout=15000) as dl:page.get_by_text('导出 PDF').click()
 import fitz
 pdf=fitz.open(dl.value.path(),filetype='pdf')
 text=''.join(t.get_text() for t in pdf)
 assert '测试标题' in text and '127.0.0.1' not in text
 assert any(t.get_images() for t in pdf)
 import numpy as np
 xref=next(img[0] for t in pdf for img in t.get_images())
 pix=fitz.Pixmap(pdf,xref)
 rgb=np.frombuffer(pix.samples,dtype=np.uint8).reshape(-1,pix.n)[:,:3].astype(int)
 assert (rgb[:,1]-rgb[:,0]>60).sum()>100 and (rgb[:,0]-rgb[:,2]>55).sum()>100
 print('Color verified',len(rgb))
 print('PDF',len(pdf),dl.value.suggested_filename)
 pdf[0].add_text_annot((100,150),'原文  不能改！')
 pdf[0].draw_line((80,330),(185,330),color=(.6,0,.9),width=3)
 returned=pdf.tobytes()
 pdf.close()
 import mobile,json
 original=(other/n).read_bytes()
 with page.expect_response('**/import-pdf') as response:
  page.locator('#mobilePdf').set_input_files(dict(name='批注.pdf',mimeType='application/pdf',buffer=returned))
 result=response.value.json()
 assert result['marks']==1 and result['diff']==[1],result
 assert mobile.ingest(other/n,returned)['duplicate']
 assert (other/n).read_bytes()==original
 assert (other/result['folder']/'returned.pdf').read_bytes()==returned
 page.get_by_text('历史版本',exact=True).click()
 page.locator('#versionsList button').last.click()
 page.locator('#restoreVersion').wait_for()
 page.locator('#versionsBox').get_by_text('关闭',exact=True).click()
 changed=original.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
 (other/n).write_bytes(changed)
 assert studio.read(n)['records'][0]['text']==q
 with fitz.open(stream=returned,filetype='pdf') as extra:
  extra[0].add_text_annot((150,160),'第二次')
  assert mobile.ingest(other/n,extra.tobytes())['changed']
 print('Round trip OK')
 lesson=other/'02-续读.md'
 lesson.write_text('# 续读测试\n\n'+'\n\n'.join('相同文字和相同文字' if i in (1,3) else '第%d段'%i for i in range(100)),encoding='utf8')
 page.reload();page.get_by_text('02-续读',exact=True).click()
 page.wait_for_function("doc.name.startsWith('02')&&!restoring")
 page.locator('article p').filter(has_text='相同文字').last.evaluate("""p=>{
 let r=document.createRange();r.setStart(p.firstChild,5);r.setEnd(p.firstChild,9);getSelection().removeAllRanges();getSelection().addRange(r);p.dispatchEvent(new MouseEvent('mouseup',{bubbles:true}))
 }""")
 page.locator('#pop button').first.click()
 page.locator('#draft').fill('第二处')
 page.get_by_text('保存提问').click()
 page.locator('.entry').wait_for()
 assert page.locator('article section').filter(has_text='相同文字').last.locator('.thought-mark').count()==1
 assert page.locator('article section').filter(has_text='相同文字').first.locator('.thought-mark').count()==0
 assert page.locator('.thought-mark').inner_text()=='相同文字'
 assert page.locator('.thought-mark').evaluate("m=>m.previousSibling.data")=='相同文字和'
 page.reload();page.locator('.thought-mark').wait_for()
 page.locator('.thought-mark').click()
 page.locator('.entry button').filter(has_text='追问').first.click()
 page.locator('#draft').fill('看图')
 page.keyboard.press('End')
 page.evaluate("""async ()=>{
 const data=new DataTransfer(),blob=await (await fetch('/asset/images/ramp.png')).blob()
 data.items.add(new File([blob],'s.png',{type:'image/png'}))
 draft.dispatchEvent(new ClipboardEvent('paste',{clipboardData:data,bubbles:true,cancelable:true}))
 }""")
 page.locator('#draft .attachment').hover()
 page.wait_for_function("document.querySelector('#imagePreview img')?.naturalWidth>0")
 assert 'images/' in page.locator('#imagePreview').inner_text()
 page.reload()
 page.locator('#draft .attachment').wait_for()
 assert page.evaluate("parentID && draft.value.includes('看图')")
 page.get_by_text('保存提问').click()
 page.locator('.thread .record-body .attachment').wait_for()
 page.locator('.thread').evaluate('d=>d.open=false')
 page.locator('section .record-jump').last.click()
 page.locator('.thread .record-body .attachment').wait_for()
 page.locator('.thread').get_by_text('回到原文',exact=True).first.click()
 assert page.locator('.thought-mark').evaluate('m=>m.getAnimations().length>0')
 assert page.locator('.thought-mark').evaluate('''m=>{
  const range=new Range()
  range.selectNodeContents(m.closest('section'))
  range.setEndBefore(m)
  return range.toString().endsWith('相同文字和')
 }''')
 assert '![截图](images/' in lesson.read_text(encoding='utf8')
 print('Image preview + nested follow-up PASS')
 page.wait_for_function('!restoring')
 page.locator('#newThought').click()
 page.locator('#draft').fill('分课恢复')
 page.evaluate("scrollTo(0,1150)")
 page.locator('nav button').filter(has_text='01-inductor').first.click()
 page.wait_for_function("doc.name.startsWith('01')&&!restoring")
 assert page.evaluate("draft.value===''")
 page.locator('.menuTab').nth(1).click()
 page.get_by_text('返回上处',exact=True).click()
 page.wait_for_function("doc.name.startsWith('02')&&!restoring && draft.value==='分课恢复'")
 assert abs(page.evaluate('scrollY')-1150)<4
 page.evaluate("()=>{scrollTo(0,1550);return bookmark()}")
 page.close()
 with studio.lock:
  studio.courses=Path(tmp)/'courses'
  studio.resume_folder()
 assert studio.courses==other
 page=b.new_page()
 page.goto(f'http://127.0.0.1:{studio.port}')
 page.wait_for_function("doc && doc.name.startsWith('02')&&!restoring && Math.abs(scrollY-1550)<3")
 lesson.unlink()
 page.reload();page.locator('h1').wait_for()
 assert page.evaluate("doc.name.startsWith('01')")
 print('PASS')
 b.close();srv.shutdown()




