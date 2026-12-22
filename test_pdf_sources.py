"""Exercise registration, indexing, local PDF delivery and rendered page links."""
from tempfile import TemporaryDirectory
from pathlib import Path
import threading
import fitz
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
import pdf_sources
import studio

with TemporaryDirectory() as tmp, sync_playwright() as pw:
    root = Path(tmp)
    studio.statefile = root/'state.json'
    studio.courses = folder = root/'graph'
    source = root/'测试 A.pdf'
    with fitz.open() as pdf:
        for i in range(4):
            pdf.new_page().insert_text((40,60), f'Slide {i+1}')
        pdf.save(source)
    assert pdf_sources.register(studio.statefile,folder,[source],index=True)=={source.name:4}
    index = folder/'资料索引.md'
    before = index.read_bytes()
    try:
        pdf_sources.register(studio.statefile,folder,[source],index=True)
        raise AssertionError('overwrote index')
    except FileExistsError:
        assert index.read_bytes()==before
    (folder/'讲义索引.md').write_text('|第2讲测试|测试 A.pdf|4|',encoding='utf8')
    (folder/'A.md').write_text("""# Notes

[[测试 A.pdf]] p2-3, p4

课件2 p1、p3

[[测试 A.pdf#page=2|指定页]]

[原文](测试%20A.pdf#page=3)

~~~text
[[测试 A.pdf]] p1
~~~
""", encoding='utf8')
    studio.remember('A.md')
    other = root/'different'
    other.mkdir()
    assert not pdf_sources.sources(studio.statefile,other)
    server = make_server('127.0.0.1',0,studio.app,threaded=True)
    studio.port = server.server_port
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser = pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe')
    page = browser.new_page()
    errors = []
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_default_timeout(5000)
    base = f'http://127.0.0.1:{studio.port}'
    page.goto(base)
    links = page.locator('#book .pdf-source')
    links.first.wait_for()
    def pages():
        return links.evaluate_all("ls => ls.map(a=>Number(a.hash.slice(6)))")
    assert pages()==[2,2,4,1,3,2,3], pages()
    url = links.first.evaluate('a=>a.href')
    r = page.request.get(url,headers={'Range':'bytes=0-3'})
    assert r.status==206 and r.body()==b'%PDF'
    assert page.request.get(base+'/source-pdf/other.pdf',params={'ws':str(folder)}).status==404
    assert page.request.get(base+'/source-pdf/'+source.name,params={'ws':str(other)}).status==404
    page.evaluate("openDoc('资料索引.md')")
    assert pages()==[1,1,2,3,4],pages()
    assert not errors, errors
    browser.close()
    server.shutdown()
    print('PDF sources OK')
