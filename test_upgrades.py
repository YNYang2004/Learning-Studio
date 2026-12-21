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


if __name__ == '__main__':
    run_batch1_tests()
