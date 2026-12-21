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


if __name__ == '__main__':
    run_batch1_tests()
    run_batch2_tests()
