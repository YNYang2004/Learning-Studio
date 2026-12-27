"""End-to-end tests for in-app PDF.js viewer, split/full toggle, text highlight, box crop, and companion Markdown notes."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
import pdf_export
import pdf_sources
import studio


def make_mock_vlm():
    received = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path.endswith('/models'):
                body = json.dumps({'data': [{'id': 'mock-vlm'}]}).encode('utf8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            length = int(self.headers.get('Content-Length', 0))
            payload = json.loads(self.rfile.read(length).decode('utf8'))
            received.append(payload)
            if payload.get('stream'):
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.end_headers()
                chunk = {'choices': [{'delta': {'content': '这是结合 PDF 框选图像的流式回答。'}}]}
                self.wfile.write(f'data: {json.dumps(chunk, ensure_ascii=False)}\n\n'.encode('utf8'))
                self.wfile.write(b'data: [DONE]\n\n')
            else:
                body = json.dumps({'choices': [{'message': {'content': '这是非流式回答。'}}]}, ensure_ascii=False).encode('utf8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(body)

    srv = HTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, received


with TemporaryDirectory() as tmp, sync_playwright() as pw:
    root = Path(tmp)
    studio.statefile = root / 'reading.json'
    studio.ports.home = root / 'config'
    studio.courses = folder = root / 'course'
    folder.mkdir()

    pdf1 = root / '测试讲义.pdf'
    with fitz.open() as pdf:
        p1 = pdf.new_page(width=595, height=842)
        p1.insert_text((72, 100), 'Chapter 1 Overview of Electrochemistry', fontsize=18)
        p2 = pdf.new_page(width=595, height=842)
        p2.insert_text((72, 120), 'Page Two Key Formula: Vout = - (R2 / R1) * Vin', fontsize=18)
        p2.draw_rect(fitz.Rect(70, 160, 320, 260), color=(0, 0.45, 0.4), width=2)
        p2.insert_text((90, 215), 'Block Diagram Region', fontsize=16)
        p3 = pdf.new_page(width=595, height=842)
        p3.insert_text((72, 100), 'Page Three Conclusion', fontsize=18)
        pdf.save(pdf1)

    pdf2 = root / '附加论文.pdf'
    with fitz.open() as pdf:
        pdf.new_page().insert_text((72, 100), 'Second PDF Document', fontsize=16)
        pdf.save(pdf2)

    assert pdf_sources.register(studio.statefile, folder, [pdf1]) == {'测试讲义.pdf': 3}
    lesson_path = folder / '01-lesson.md'
    lesson_text = '# 第一课\n\n请参考 [[测试讲义.pdf#page=2|讲义第 2 页]] 核对公式推导。\n'
    lesson_path.write_text(lesson_text, encoding='utf8')
    studio.remember('01-lesson.md')

    vlm_srv, vlm_received = make_mock_vlm()
    studio.ports.save('model', vlm_srv.server_port)
    studio.ports.save_model_opts({'stream': True, 'context': True, 'template': False, 'disable_thinking': False})

    server = make_server('127.0.0.1', 0, studio.app, threaded=True)
    studio.port = server.server_port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{studio.port}'

    browser = pw.chromium.launch(executable_path=pdf_export.find_browser())
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.set_default_timeout(8000)
    errors = []
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.on('console', lambda m: errors.append('console.error: ' + m.text) if m.type == 'error' else None)
    page.on('dialog', lambda d: d.accept())

    try:
        page.goto(base)
        page.wait_for_function('doc && !restoring')

        # 1. Clicking PDF link opens split view by default (left lesson + right PDF)
        page.locator('#book .pdf-source').first.click()
        page.wait_for_selector('#stage.pdf-split')
        page.wait_for_selector('#pdfPane:not([hidden])')
        page.wait_for_function("document.querySelector('#pdfPageTotal').textContent === '3'")
        page.wait_for_selector('.pdf-page-wrap[data-page="2"] canvas')
        page.wait_for_selector('.pdf-page-wrap[data-page="2"] .textLayer span')
        assert page.locator('#pdfPageInput').input_value() == '2'

        # Companion note should NOT exist yet on disk before first Q&A/note
        companion = folder / 'pdf-notes' / '测试讲义.md'
        assert not companion.exists()

        # 2. Highlight text in PDF page 2 -> Ask/Note -> Save Question into companion Markdown
        page.evaluate("""() => {
            const spans = [...document.querySelectorAll('.pdf-page-wrap[data-page="2"] .textLayer span')];
            const target = spans.find(s => s.textContent.includes('Key Formula') || s.textContent.includes('Page Two')) || spans[0];
            const range = document.createRange();
            range.selectNodeContents(target);
            const sel = window.getSelection();
            sel.removeAllRanges();
            sel.addRange(range);
            const r = target.getBoundingClientRect();
            target.dispatchEvent(new MouseEvent('mouseup', { bubbles: true, clientX: r.right, clientY: r.bottom }));
        }""")
        page.locator('#pdfPop button', has_text='提问 / 批注').click()
        page.locator('#draft').wait_for(state='visible')
        page.locator('#draft').fill('为什么反相放大器这里有负号？')
        page.get_by_text('保存提问', exact=True).click()
        page.locator('#historyList .entry').first.wait_for()

        # Verify companion note created, lesson file untouched, mark rendered on page 2
        assert companion.is_file(), 'companion Markdown note should be created'
        assert lesson_path.read_text(encoding='utf8') == lesson_text, 'main lesson should remain untouched'
        parsed = studio.read('pdf-notes/测试讲义.md', folder)
        assert len(parsed['records']) == 1
        rec0 = parsed['records'][0]
        assert rec0['source']['type'] == 'pdf'
        assert rec0['source']['pdf'] == '测试讲义.pdf'
        assert rec0['source']['page'] == 2
        assert rec0['source']['rect']['w'] > 0
        page.locator('.pdf-page-wrap[data-page="2"] .pdf-mark-rect').first.wait_for()

        # 3. Switch to box crop mode, draw crop box on page 2, ask with Instant Answer -> VLM gets image
        page.locator('#pdfCropMode').click()
        wrap2 = page.locator('.pdf-page-wrap[data-page="2"]')
        box = wrap2.bounding_box()
        page.mouse.move(box['x'] + box['width'] * 0.12, box['y'] + box['height'] * 0.18)
        page.mouse.down()
        page.mouse.move(box['x'] + box['width'] * 0.56, box['y'] + box['height'] * 0.34, steps=5)
        page.mouse.up()
        page.locator('#pdfPop button', has_text='框选提问 / 批注').click()
        page.locator('#quote .attachment').wait_for()
        page.locator('#draft').fill('请解释框选的方块图')
        page.get_by_text('立即回答', exact=True).click()
        page.wait_for_function("document.querySelectorAll('#historyList .entry').length === 3")
        assert vlm_received, 'VLM should have received the multimodal request'
        last_msg = vlm_received[-1]['messages'][0]['content']
        assert isinstance(last_msg, list) and any(p.get('type') == 'image_url' for p in last_msg), last_msg
        img_files = list((folder / 'pdf-notes' / 'images').glob('*.png'))
        assert len(img_files) == 1

        # 4. Toggle full PDF view and back to split view
        page.locator('#pdfToggleView').click()
        page.wait_for_selector('#stage.pdf-full')
        assert page.locator('article').is_hidden()
        page.locator('#pdfToggleView').click()
        page.wait_for_selector('#stage.pdf-split')
        assert page.locator('article').is_visible()

        # 5. Switch right sidebar target between Lesson and PDF
        page.locator('#targetLessonBtn').click()
        assert page.locator('#historyList .entry').count() == 0
        page.locator('#targetPdfBtn').click()
        assert page.locator('#historyList .entry').count() == 3

        # 6. Close PDF, open companion note directly in #book, click '回到原文' -> reopens PDF to page 2
        page.locator('#pdfClose').click()
        page.wait_for_selector('#pdfPane', state='hidden')
        page.evaluate("openDoc('pdf-notes/测试讲义.md')")
        page.wait_for_function("doc.name === 'pdf-notes/测试讲义.md' && !restoring")
        page.locator('#historyList .entry button', has_text='回到原文').first.click()
        page.wait_for_selector('#stage.pdf-split')
        page.wait_for_selector('.pdf-page-wrap[data-page="2"] .pdf-mark-rect')
        assert page.locator('#pdfPageInput').input_value() == '2'

        # 7. Register a second PDF via Paste Path (with surrounding quotes)
        page.locator('#navPdfSection button', has_text='粘贴路径').click()
        page.locator('#pdfPathInput').fill(f'"{pdf2}"')
        page.locator('#pdfPathSubmit').click()
        page.wait_for_function("document.querySelector('#pdfTitle').textContent === '附加论文.pdf'")
        assert page.locator('#navPdfSection .nav-pdf-item').count() == 2

        assert not errors, errors
        print('PDF viewer E2E PASS')
    finally:
        browser.close()
        server.shutdown()
        vlm_srv.shutdown()
