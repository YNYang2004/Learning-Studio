"""Regression tests for Learning Studio upgrades (temporary directories only)."""
import json, os, sys, threading
from pathlib import Path
from tempfile import TemporaryDirectory
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
import fitz
import studio
import pdf_export


def run_batch1_tests():
    assert Path(pdf_export.find_browser()).is_file()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        studio.statefile = root / 'reading.json'
        studio.courses = root / 'analog'
        folder = studio.courses
        (folder / 'images').mkdir(parents=True)
        svg = '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="40"><rect width="120" height="40" fill="#087b70"/><text x="10" y="25" fill="white">R1</text></svg>'
        (folder / 'images' / 'diag.svg').write_text(svg, encoding='utf8')
        lesson = folder / '01-opamp.md'
        lesson.write_text(
            '# 运放测试\n\n'
            '理想运放满足 $V_{in} = -\\frac{R_2}{R_1} V_{ref}$ 与块公式：\n\n'
            '$$I_1 = I_2 = \\frac{V_{in}}{R_1}$$\n\n'
            '行内代码 `$R_1 + R_2$` 保持原样。\n\n'
            '![电路图](images/diag.svg)\n',
            encoding='utf8',
        )
        studio.remember('01-opamp.md')
        qid = studio.append('01-opamp.md', studio.read('01-opamp.md')['rev'], 'Q', '测试公式提问', '理想运放')
        studio.append(
            '01-opamp.md',
            studio.read('01-opamp.md')['rev'],
            'A',
            '**增益** 为 $A_v = -R_2/R_1$ 且 $V_{out} = A_v V_{in}$。',
            '理想运放',
            qid,
        )

        # Verify PDF export includes SVG without failing (before opening outer sync_playwright)
        doc = studio.read('01-opamp.md')
        pdf_bytes = pdf_export.make_pdf(folder, Path(studio.app.static_folder), doc, [])
        with fitz.open(stream=pdf_bytes, filetype='pdf') as pdf:
            assert len(pdf) >= 1
            assert '运放测试' in pdf[0].get_text()

        srv = make_server('127.0.0.1', 0, studio.app)
        studio.port = srv.server_port
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            # Verify SVG asset CSP has no allow-scripts
            client = studio.app.test_client()
            origin = f'http://127.0.0.1:{studio.port}'
            with client.get('/asset/images/diag.svg', base_url=origin) as resp:
                assert resp.status_code == 200
                assert 'allow-scripts' not in resp.headers['Content-Security-Policy']
                assert 'sandbox;' in resp.headers['Content-Security-Policy']

            # Verify center endpoint returns current python executable
            center = client.post(
                '/api',
                base_url=origin,
                headers={'Origin': origin},
                json=dict(op='center', workspace=str(folder), name='01-opamp.md', rev=doc['rev']),
            ).get_json()
            assert center['python'] == sys.executable

            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=pdf_export.find_browser())
                page = browser.new_page()
                page.set_default_timeout(4500)
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.goto(origin + '/')
                page.wait_for_function('doc && !restoring')

                # Body math protected: 2 KaTeX blocks, 0 mangled <em>, inline code untouched
                assert page.locator('#book .katex').count() == 2
                assert page.locator('#book em').count() == 0
                assert page.locator('#book code').inner_text() == '$R_1 + R_2$'
                assert page.locator('#book img').first.evaluate('i => i.complete && i.naturalWidth > 0')

                # AI answer math protected: 2 KaTeX blocks, <strong> kept, 0 mangled <em>
                assert page.locator('.thread .katex').count() == 2
                assert page.locator('.thread .record-body strong').inner_text() == '增益'
                assert page.locator('.thread .record-body em').count() == 0

                # Center copyTask uses dynamic python executable
                page.locator('.menuTab').nth(3).click()
                page.get_by_text('Agent 协作', exact=True).click()
                page.locator('#extra').fill('核对路径')
                page.locator('#makeTask').click()
                page.wait_for_function("document.querySelector('#instruction').value.includes('LS-')")
                instr = page.locator('#instruction').input_value()
                assert sys.executable in instr
                assert not errors, errors
                browser.close()
        finally:
            srv.shutdown()
    print('Batch 1 upgrades PASS')


def run_batch2_tests():
    import shutil
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        old_root = studio.root
        studio.root = root
        studio.statefile = root / 'reading.json'
        studio.courses = root / 'courses' / 'demo'
        shutil.copytree('examples/demo', studio.courses)
        studio.remember('01-inductor-current.md')

        # Security validation for create_course_folder
        for bad in ['', '..', 'a/b', 'bad:name', 'dot.']:
            try:
                studio.create_course_folder(bad, 'courses')
            except ValueError:
                pass
            else:
                raise AssertionError(bad)
        try:
            studio.create_course_folder('oops', 'custom', str(Path(__file__).resolve().parent / 'Design'))
        except ValueError:
            pass
        else:
            raise AssertionError('allowed project code dir')

        srv = make_server('127.0.0.1', 0, studio.app)
        studio.port = srv.server_port
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            origin = f'http://127.0.0.1:{studio.port}'
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=pdf_export.find_browser())
                page = browser.new_page()
                page.set_default_timeout(5000)
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))

                # 1. Test local refresh preserving live iframe on external record append & body/file update
                page.goto(origin + '/')
                page.wait_for_function('doc && !restoring')
                qid = studio.append('01-inductor-current.md', studio.read('01-inductor-current.md')['rev'], 'Q', '虚短问题', '电感')
                page.reload()
                page.wait_for_function('doc && !restoring && !!book.querySelector("iframe")')
                page.evaluate('''()=>{
                    window.liveExp = book.querySelector('iframe').contentWindow
                    window.origSec = book.querySelector('section')
                }''')
                # External Agent appends answer (same body)
                studio.append('01-inductor-current.md', studio.read('01-inductor-current.md')['rev'], 'A', '这是外部写回的回答。', '电感', qid)
                page.evaluate("el('stale').hidden=false")
                page.locator('#stale button').click()
                page.locator('.thread .record-body').wait_for()
                assert '这是外部写回的回答。' in page.locator('.thread .record-body').inner_text()
                assert page.locator('#stale').is_hidden()
                assert page.evaluate('window.origSec.isConnected && window.liveExp === book.querySelector("iframe").contentWindow')

                # External Agent edits body and creates lesson 2
                lesson_file = studio.courses / '01-inductor-current.md'
                raw_text = lesson_file.read_text(encoding='utf8')
                lesson_file.write_text(raw_text.replace('电感为什么能限制电流的变化？', '电感电流斜率详解'), encoding='utf8')
                (studio.courses / '02-next.md').write_text('# 第二课\n\n内容', encoding='utf8')
                page.evaluate("el('stale').hidden=false")
                page.locator('#stale button').click()
                page.get_by_text('电感电流斜率详解').wait_for()
                page.locator('nav button').filter(has_text='02-next').wait_for()
                assert page.evaluate('window.liveExp === book.querySelector("iframe").contentWindow')

                # 2. Test New Course Wizard in courses/ and custom external folder
                page.goto(origin + '/?home')
                page.locator('#courseHome').wait_for()
                page.locator('#courseHome').get_by_role('button', name='＋ 新建课程', exact=True).click()
                page.locator('#newCourseName').fill('模拟电子线路')
                page.locator('#newCourseGoal').fill('掌握理想运放与反相放大器')
                page.locator('#newCourseBox').get_by_role('button', name='创建课程并生成提示词', exact=True).click()
                page.locator('#starterPrompt').wait_for()
                prompt_val = page.locator('#starterPrompt').input_value()
                assert '模拟电子线路' in prompt_val and 'AGENTS.md' in prompt_val
                created_dir = root / 'courses' / '模拟电子线路'
                assert (created_dir / '00-课程地图与进度.md').is_file()
                with page.expect_navigation():
                    page.locator('#newCourseBox').get_by_role('button', name='进入课程', exact=True).click()
                page.wait_for_function("typeof doc !== 'undefined' && doc && doc.name === '00-课程地图与进度.md' && !restoring")
                assert '模拟电子线路' in page.locator('h1').inner_text()

                # Custom parent creation
                ext_parent = root / 'external_parent'
                ext_parent.mkdir()
                page.locator('.menuTab').nth(0).click()
                page.locator('.homeSwitch').click()
                page.locator('#courseHome').get_by_role('button', name='＋ 新建课程', exact=True).click()
                page.locator('#newCourseName').fill('AnalogLab')
                page.locator('#newCourseLoc').select_option('custom')
                page.locator('#newCourseParent').fill(str(ext_parent))
                page.locator('#newCourseBox').get_by_role('button', name='创建课程并生成提示词', exact=True).click()
                page.locator('#starterPrompt').wait_for()
                assert (ext_parent / 'AnalogLab' / '00-课程地图与进度.md').is_file()
                assert not errors, errors
                browser.close()
        finally:
            srv.shutdown()
            studio.root = old_root
    print('Batch 2 upgrades PASS')


def run_batch3_tests():
    from urllib.parse import quote
    from PIL import Image
    from tools import check_privacy

    assert check_privacy.private('.learning-progress.json')
    assert check_privacy.private('sub/.learning-progress.json')

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        old_root = studio.root
        studio.root = root
        studio.statefile = root / 'reading.json'

        course_a = root / 'CourseA'
        course_b = root / 'CourseB'
        (course_a / 'images').mkdir(parents=True)
        (course_b / 'images').mkdir(parents=True)
        Image.new('RGB', (16, 16), (0, 120, 100)).save(course_a / 'images' / 'a.png')
        Image.new('RGB', (16, 16), (180, 60, 20)).save(course_b / 'images' / 'b.png')

        (course_a / '00-课程地图与进度.md').write_text('# 课程A地图\n\n路线概览', encoding='utf8')
        (course_a / '01-opamp.md').write_text('# 反相放大器\n\n![A图](images/a.png)\n', encoding='utf8')
        (course_b / '01-bjt.md').write_text('# 共射放大器\n\n![B图](images/b.png)\n', encoding='utf8')

        studio.courses = course_a
        studio.remember('01-opamp.md')
        q1 = studio.append('01-opamp.md', studio.read('01-opamp.md', course_a)['rev'], 'Q', '虚短为什么不能接地？', '反相放大器', folder=course_a)
        studio.append('01-opamp.md', studio.read('01-opamp.md', course_a)['rev'], 'A', '接地会破坏负反馈。', '反相放大器', q1, folder=course_a)
        studio.append('01-opamp.md', studio.read('01-opamp.md', course_a)['rev'], 'Q', '输入阻抗是多少？', '反相放大器', folder=course_a)

        studio.courses = course_b
        studio.remember('01-bjt.md')

        srv = make_server('127.0.0.1', 0, studio.app)
        studio.port = srv.server_port
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            origin = f'http://127.0.0.1:{studio.port}'
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=pdf_export.find_browser())
                ctx = browser.new_context()
                tab_a = ctx.new_page()
                tab_b = ctx.new_page()
                tab_a.set_default_timeout(5000)
                tab_b.set_default_timeout(5000)
                errors = []
                tab_a.on('pageerror', lambda e: errors.append('A:' + str(e)))
                tab_b.on('pageerror', lambda e: errors.append('B:' + str(e)))

                # Open CourseA in Tab A and CourseB in Tab B simultaneously (global studio.courses is CourseB)
                tab_a.goto(f'{origin}/?folder={quote(str(course_a))}')
                tab_a.wait_for_function("doc && doc.name === '01-opamp.md' && !restoring")
                tab_b.goto(f'{origin}/?folder={quote(str(course_b))}')
                tab_b.wait_for_function("doc && doc.name === '01-bjt.md' && !restoring")

                # Verify both tabs load their own course assets cleanly via ?ws=
                assert tab_a.locator('#book img').first.evaluate('i => i.complete && i.naturalWidth === 16')
                assert tab_b.locator('#book img').first.evaluate('i => i.complete && i.naturalWidth === 16')

                # Verify sidebar ordering (00- map first) and badges on Tab A
                nav_lessons = tab_a.locator('nav button.nav-lesson')
                assert nav_lessons.nth(0).get_attribute('data-lesson') == '00-课程地图与进度.md'
                assert nav_lessons.nth(0).locator('.badge-map').inner_text() == '地图'
                assert nav_lessons.nth(1).locator('.badge-q').inner_text() == '待答 1'
                assert nav_lessons.nth(1).locator('.badge-a').inner_text() == '待确认 1'

                # Mark answered Q1 as understood -> persists to course_a/.learning-progress.json and updates badge
                tab_a.locator('.menuTab').nth(1).click()
                tab_a.get_by_text('学习中心 · 搜索').click()
                tab_a.locator('#library select').select_option(index=2)
                with tab_a.expect_response(lambda r: r.url.endswith('/api') and '"understood"' in (r.request.post_data or '')):
                    tab_a.locator('#library>div button').filter(has_text='已理解').click()
                tab_a.keyboard.press('Escape')
                prog_path = course_a / '.learning-progress.json'
                assert prog_path.is_file()
                prog_data = json.loads(prog_path.read_text(encoding='utf8'))
                assert q1 in prog_data['understood']['01-opamp.md']
                assert nav_lessons.nth(1).locator('.badge-a').count() == 0
                assert nav_lessons.nth(1).locator('.badge-q').inner_text() == '待答 1'

                # Clear browser localStorage and reload Tab A -> understood state survives from disk!
                tab_a.evaluate('localStorage.clear()')
                tab_a.reload()
                tab_a.wait_for_function("doc && doc.name === '01-opamp.md' && !restoring")
                assert tab_a.locator('nav button.nav-lesson').nth(1).locator('.badge-a').count() == 0

                # Concurrent independent writes in Tab A (CourseA) and Tab B (CourseB)
                tab_a.locator('#newThought').click()
                tab_a.locator('#draft').fill('来自标签A的新疑问')
                tab_a.get_by_text('保存提问').click()
                tab_a.locator('nav button.nav-lesson').nth(1).locator('.badge-q').filter(has_text='待答 2').wait_for()

                tab_b.locator('#newThought').click()
                tab_b.locator('#draft').fill('来自标签B的笔记')
                tab_b.get_by_text('记笔记').click()
                tab_b.locator('.entry').wait_for()

                assert any(r['text'] == '来自标签A的新疑问' for r in studio.read('01-opamp.md', course_a)['records'])
                assert any(r['text'] == '来自标签B的笔记' for r in studio.read('01-bjt.md', course_b)['records'])
                assert not errors, errors
                browser.close()
        finally:
            srv.shutdown()
            studio.root = old_root
    print('Batch 3 upgrades PASS')


def run_batch4_tests():
    import subprocess
    import mobile

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        old_root = studio.root
        studio.root = root
        studio.statefile = root / 'reading.json'
        folder = root / 'TabletCourse'
        folder.mkdir()
        lesson = folder / '01-rc.md'
        lesson.write_text('# RC 低通滤波器\n\n截止频率 $f_c = \\frac{1}{2\\pi R C}$。\n', encoding='utf8')
        studio.courses = folder
        studio.remember('01-rc.md')

        # 1. Test MCP server over stdio JSON-RPC (JSONL + full tool round-trip)
        qid = studio.append('01-rc.md', studio.read('01-rc.md', folder)['rev'], 'Q', '截止频率怎么推导？', '截止频率', folder=folder)
        task = studio.coop.create(
            lesson,
            studio.read('01-rc.md', folder),
            dict(action='回答疑问', ids=[qid], instructions='请给出推导'),
            None,
            None,
        )
        proc = subprocess.Popen(
            [sys.executable, '-X', 'utf8', 'mcp_server.py'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=str(Path(__file__).resolve().parent),
        )
        try:
            def rpc(payload):
                proc.stdin.write((json.dumps(payload, ensure_ascii=False) + '\n').encode('utf8'))
                proc.stdin.flush()
                return json.loads(proc.stdout.readline().decode('utf8'))

            init = rpc({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {}})
            assert init['result']['serverInfo']['name'] == 'learning-studio'
            tools = rpc({'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list', 'params': {}})
            names = {t['name'] for t in tools['result']['tools']}
            assert {'learning_list_lessons', 'learning_inbox', 'learning_task', 'learning_answer', 'learning_done'} <= names

            inbox_res = rpc({'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'learning_inbox', 'arguments': {'folder': str(folder)}}})
            inbox_data = json.loads(inbox_res['result']['content'][0]['text'])
            assert len(inbox_data['items']) == 1 and inbox_data['items'][0]['record']['id'] == qid

            task_res = rpc({'jsonrpc': '2.0', 'id': 4, 'method': 'tools/call', 'params': {'name': 'learning_task', 'arguments': {'folder': str(folder), 'task_id': task['id']}}})
            task_data = json.loads(task_res['result']['content'][0]['text'])
            assert task_data['records'][0]['id'] == qid

            ans_res = rpc({'jsonrpc': '2.0', 'id': 5, 'method': 'tools/call', 'params': {'name': 'learning_answer', 'arguments': {'folder': str(folder), 'question_id': qid, 'answer': '由 $|H(j\\omega)|=1/\\sqrt{2}$ 可得。'}}})
            assert not ans_res['result']['isError']

            done_res = rpc({'jsonrpc': '2.0', 'id': 6, 'method': 'tools/call', 'params': {'name': 'learning_done', 'arguments': {'folder': str(folder), 'task_id': task['id']}}})
            done_data = json.loads(done_res['result']['content'][0]['text'])
            assert done_data['status'] == '已完成'
        finally:
            proc.stdin.close()
            proc.wait(timeout=5)

        # 2. Test tablet annotation review drawer UI
        doc = studio.read('01-rc.md', folder)
        raw_pdf = pdf_export.make_pdf(folder, Path(studio.app.static_folder), doc, [])
        archived = mobile.archive(lesson, doc, raw_pdf, [], None)
        with fitz.open(stream=archived, filetype='pdf') as pdf:
            pdf[0].add_text_annot((90, 140), '这里截止频率要补幅频曲线')
            pdf[0].draw_line((70, 260), (200, 260), color=(0.7, 0.1, 0.2), width=3)
            returned = pdf.tobytes()
        ingested = mobile.ingest(lesson, returned)
        assert ingested['marks'] == 1 and ingested['diff'] == [1]

        srv = make_server('127.0.0.1', 0, studio.app)
        studio.port = srv.server_port
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            origin = f'http://127.0.0.1:{studio.port}'
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=pdf_export.find_browser())
                page = browser.new_page()
                page.set_default_timeout(5000)
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.goto(origin + '/')
                page.wait_for_function("doc && doc.name === '01-rc.md' && !restoring")

                page.locator('#side button').filter(has_text='批注审阅').click()
                page.locator('#reviewBox').wait_for()
                page.locator('.reviewPage img').first.wait_for()
                assert page.locator('.reviewPage img').first.evaluate('i => i.complete && i.naturalWidth > 0')
                assert '这里截止频率要补幅频曲线' in page.locator('#reviewPages').inner_text()

                # Send selected pages into Agent Collaboration Center
                page.locator('#reviewBox').get_by_role('button', name='送入 Agent 协作', exact=True).click()
                page.locator('#center').wait_for()
                assert ingested['folder'] in page.locator('#extra').input_value()
                assert page.locator('#choices input:checked').count() == 1
                page.keyboard.press('Escape')

                # Save selected pages as a note with preview link
                page.locator('#side button').filter(has_text='批注审阅').click()
                page.locator('#reviewBox').get_by_role('button', name='选中页转为笔记', exact=True).click()
                page.locator('#toast').wait_for()
                assert any(r['kind'] == 'N' and '平板批注摘录' in r['text'] for r in studio.read('01-rc.md', folder)['records'])
                assert not errors, errors
                browser.close()
        finally:
            srv.shutdown()
            studio.root = old_root
    print('Batch 4 upgrades PASS')


def run_batch5_tests():
    from flask import Flask, Response, request as freq

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        old_root = studio.root
        old_ports_home = studio.ports.home
        studio.root = root
        studio.ports.home = root / 'config'
        studio.statefile = root / 'reading.json'
        folder = root / 'StreamCourse'
        folder.mkdir()
        lesson = folder / '01-stream.md'
        lesson.write_text('# 运放噪声\n\n热噪声谱密度与电阻值 $R_1$ 成正比。\n', encoding='utf8')
        studio.templates.write(folder / '.learning-template.json', studio.templates.parse('# 模拟电子线路\n先讲物理直觉再写公式\n- [ ] 核对单位'))
        studio.courses = folder
        studio.remember('01-stream.md')

        captured = []
        mock = Flask('mock_sse')

        @mock.get('/v1/models')
        def _models():
            return {'data': [{'id': 'mock-qwen'}]}

        @mock.post('/v1/chat/completions')
        def _chat():
            body = freq.get_json()
            captured.append(body)
            if body.get('stream'):
                def gen():
                    for piece in ['热噪声满足 ', '$v_n = ', '\\sqrt{4kTR_1}$', '。']:
                        yield 'data: ' + json.dumps({'choices': [{'delta': {'content': piece}}]}, ensure_ascii=False) + '\n\n'
                    yield 'data: [DONE]\n\n'
                return Response(gen(), mimetype='text/event-stream')
            return {'choices': [{'message': {'content': 'non-stream-ok'}}]}

        msrv = make_server('127.0.0.1', 0, mock)
        threading.Thread(target=msrv.serve_forever, daemon=True).start()
        srv = make_server('127.0.0.1', 0, studio.app)
        studio.port = srv.server_port
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            origin = f'http://127.0.0.1:{studio.port}'
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=pdf_export.find_browser())
                page = browser.new_page()
                page.set_default_timeout(5000)
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.goto(origin + '/')
                page.wait_for_function("doc && doc.name === '01-stream.md' && !restoring")

                # Configure model port + streaming + context + template
                page.locator('.menuTab').nth(3).click()
                page.get_by_text('Agent 协作', exact=True).click()
                page.locator('#center button').filter(has_text='模型设置').click()
                page.locator('#modelPort').fill(str(msrv.server_port))
                page.locator('#optStream').check()
                page.locator('#optContext').check()
                page.locator('#optTemplate').check()
                page.locator('#optNoThink').uncheck()
                page.get_by_text('保存设置').click()
                page.get_by_text('已保存，下次请求生效').wait_for()
                opts = studio.ports.get_model_opts()
                assert opts == dict(stream=True, context=True, template=True, disable_thinking=False)
                page.keyboard.press('Escape')
                page.keyboard.press('Escape')

                # Trigger streaming instant answer
                page.locator('#newThought').click()
                page.locator('#draft').fill('热噪声公式是什么？')
                page.get_by_text('立即回答', exact=True).click()
                page.locator('.thread .katex').wait_for()
                assert captured and captured[-1].get('stream') is True
                assert 'chat_template_kwargs' not in captured[-1]
                sent_msg = captured[-1]['messages'][0]['content']
                assert '先讲物理直觉再写公式' in sent_msg
                assert any(r['kind'] == 'A' and '\\sqrt{4kTR_1}' in r['text'] for r in studio.read('01-stream.md', folder)['records'])

                # Live KaTeX preview + Esc cancel + Ctrl+S save on paragraph edit
                page.locator('.edit').last.click()
                page.get_by_role('button', name='实时预览', exact=True).click()
                ta = page.locator('article textarea')
                ta.fill('验证预览公式 $V_{out} = -10 V_{in}$')
                page.locator('.edit-preview .katex').wait_for()
                ta.press('Escape')
                assert page.locator('article textarea').count() == 0
                assert '验证预览公式' not in lesson.read_text(encoding='utf8')

                page.locator('.edit').last.click()
                ta = page.locator('article textarea')
                ta.fill('快捷键保存 $R_1 + R_2$ 测试\n')
                ta.press('Control+s')
                page.locator('#toast').wait_for()
                page.get_by_text('快捷键保存').wait_for()
                assert '快捷键保存 $R_1 + R_2$ 测试' in lesson.read_text(encoding='utf8')
                assert not errors, errors
                browser.close()
        finally:
            srv.shutdown()
            msrv.shutdown()
            studio.root = old_root
            studio.ports.home = old_ports_home
    print('Batch 5 upgrades PASS')


def run_batch6_tests():
    import storage

    assert storage.safe_course_name('AnalogCircuits') == 'AnalogCircuits'
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        old_root = studio.root
        studio.root = root
        studio.statefile = root / 'reading.json'
        folder = root / 'LangCourse'
        folder.mkdir()
        (folder / '01-bjt.md').write_text('# 三极管偏置\n\n中文课文正文不应被界面翻译改动。\n', encoding='utf8')
        studio.courses = folder
        studio.remember('01-bjt.md')

        srv = make_server('127.0.0.1', 0, studio.app)
        studio.port = srv.server_port
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            origin = f'http://127.0.0.1:{studio.port}'
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=pdf_export.find_browser())
                page = browser.new_page()
                page.set_default_timeout(5000)
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.goto(origin + '/')
                page.wait_for_function("doc && doc.name === '01-bjt.md' && !restoring")

                # Switch UI to English
                page.locator('nav summary').click()
                page.locator('#langToggle').click()
                page.locator('.menuTab').first.click()
                assert 'Open Folder' in page.locator('header').inner_text()
                assert 'Export PDF' in page.locator('header').inner_text()
                assert 'My Thoughts' in page.locator('#side').inner_text()
                # Lesson content untouched
                assert '中文课文正文不应被界面翻译改动。' in page.locator('#book').inner_text()

                # Persists across reload
                page.reload()
                page.wait_for_function("doc && doc.name === '01-bjt.md' && !restoring")
                page.locator('.menuTab').first.click()
                assert 'Open Folder' in page.locator('header').inner_text()

                # Switch back to Chinese losslessly
                page.locator('nav summary').click()
                page.locator('#langToggle').click()
                page.locator('.menuTab').first.click()
                assert '打开文件夹' in page.locator('header').inner_text()
                assert '我的思考' in page.locator('#side').inner_text()
                assert not errors, errors
                browser.close()
        finally:
            srv.shutdown()
            studio.root = old_root
    print('Batch 6 upgrades PASS')


def run_batch7_tests():
    import subprocess
    import mobile

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        old_root = studio.root
        studio.root = root
        studio.statefile = root / 'reading.json'
        seed = root / 'courses' / 'seed'
        seed.mkdir(parents=True)
        lesson = seed / '01-base.md'
        lesson.write_text('# 测试底课\n\n基础内容。\n', encoding='utf8')
        studio.courses = seed
        studio.remember('01-base.md')

        # 1. Test MCP server over Content-Length (LSP) framing
        proc = subprocess.Popen(
            [sys.executable, '-X', 'utf8', 'mcp_server.py'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=str(Path(__file__).resolve().parent),
        )
        try:
            def lsp_rpc(payload):
                raw = json.dumps(payload, ensure_ascii=False).encode('utf8')
                proc.stdin.write(f'Content-Length: {len(raw)}\r\n\r\n'.encode('ascii') + raw)
                proc.stdin.flush()
                headers = {}
                while True:
                    line = proc.stdout.readline()
                    if line in (b'\r\n', b'\n', b''):
                        break
                    k, v = line.split(b':', 1)
                    headers[k.strip().lower()] = v.strip()
                length = int(headers[b'content-length'])
                return json.loads(proc.stdout.read(length).decode('utf8'))

            init = lsp_rpc({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {}})
            assert init['result']['serverInfo']['name'] == 'learning-studio'
            listed = lsp_rpc({'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call', 'params': {'name': 'learning_list_lessons', 'arguments': {'folder': str(seed)}}})
            list_data = json.loads(listed['result']['content'][0]['text'])
            assert list_data['files'] == ['01-base.md']
        finally:
            proc.stdin.close()
            proc.wait(timeout=5)

        # Prepare returned PDF for toast action button test
        doc = studio.read('01-base.md', seed)
        raw_pdf = pdf_export.make_pdf(seed, Path(studio.app.static_folder), doc, [])
        archived = mobile.archive(lesson, doc, raw_pdf, [], None)
        with fitz.open(stream=archived, filetype='pdf') as pdf:
            pdf[0].add_text_annot((80, 120), '快速审阅测试批注')
            returned = pdf.tobytes()

        srv = make_server('127.0.0.1', 0, studio.app)
        studio.port = srv.server_port
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            origin = f'http://127.0.0.1:{studio.port}'
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=pdf_export.find_browser())
                page = browser.new_page()
                page.set_default_timeout(5000)
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))

                # 2. Test Home language toggle + placeholder/data-hint translation + New Course template binding
                page.goto(origin + '/?home')
                page.locator('#courseHome').wait_for()
                page.locator('#homeLangToggle').click()
                assert 'Templates' in page.locator('#courseHome .homeTop').inner_text()
                assert '+ New Course' in page.locator('#courseHome .homeTop').inner_text()
                # Toggle back to Chinese
                page.locator('#homeLangToggle').click()
                assert '教学模板' in page.locator('#courseHome .homeTop').inner_text()

                page.locator('#courseHome').get_by_role('button', name='＋ 新建课程', exact=True).click()
                page.locator('#newCourseTemplate option[value="paper"]').wait_for(state='attached')
                page.locator('#newCourseName').fill('TemplateBoundCourse')
                page.locator('#newCourseTemplate').select_option('paper')
                page.locator('#newCourseBox').get_by_role('button', name='创建课程并生成提示词', exact=True).click()
                page.locator('#starterPrompt').wait_for()
                bound_dir = root / 'courses' / 'TemplateBoundCourse'
                assert (bound_dir / '.learning-template.json').is_file()
                assert '教学模板已绑定' in page.locator('#starterPrompt').input_value()

                # 3. Test non-blocking toast with inline Review button on PDF import + placeholder translation
                page.goto(origin + f'/?folder={seed}')
                page.wait_for_function("doc && doc.name === '01-base.md' && !restoring")
                page.locator('nav summary').click()
                page.locator('#langToggle').click()
                assert page.locator('#draft').get_attribute('data-hint') == 'Write a question or paste screenshots'
                page.locator('#langToggle').click()
                assert page.locator('#draft').get_attribute('data-hint') == '写下疑问，或粘贴截图'

                page.locator('#mobilePdf').set_input_files(dict(name='ret.pdf', mimeType='application/pdf', buffer=returned))
                page.locator('#toast .toast-action').wait_for()
                page.locator('#toast .toast-action').click()
                page.locator('#reviewBox').wait_for()
                assert '快速审阅测试批注' in page.locator('#reviewPages').inner_text()
                assert not errors, errors
                browser.close()
        finally:
            srv.shutdown()
            studio.root = old_root
    print('Batch 7 upgrades PASS')


if __name__ == '__main__':
    run_batch1_tests()
    run_batch2_tests()
    run_batch3_tests()
    run_batch4_tests()
    run_batch5_tests()
    run_batch6_tests()
    run_batch7_tests()
