from pathlib import Path
from urllib.parse import urlsplit,unquote
from playwright.sync_api import sync_playwright

def make_pdf(course,static,doc,opened):
    def serve(route):
        u=urlsplit(route.request.url)
        if u.netloc!='studio.local':return route.abort()
        path=unquote(u.path)
        if path=='/api':return route.fulfill(json={**doc,'files':[doc['name']],'workspace':'pdf'})
        if path=='/':return route.fulfill(path=static/'index.html')
        for prefix,base,extensions in [('/static/',static,{'.js','.css','.woff2','.woff','.ttf','.jpg'}),('/asset/',course,{'.jpg','.png','.jpeg','.gif','.webp'})]:
            if path.startswith(prefix):
                f=(base/path[len(prefix):]).resolve()
                if f.is_relative_to(base) and f.suffix.lower() in extensions and f.is_file():
                    return route.fulfill(path=f)
        return route.abort()
    with sync_playwright() as pw:
        chrome=next((str(p) for p in [Path('C:/Program Files/Google/Chrome/Application/chrome.exe'),Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')] if p.exists()),None)
        b=pw.chromium.launch(executable_path=chrome,headless=True)
        page=b.new_page()
        page.route('**/*',serve)
        page.emulate_media(media='print')
        page.goto('http://studio.local/')
        page.wait_for_function('typeof doc!=="undefined" && !!doc && book.children.length>0',timeout=10000)
        page.evaluate("""async opened=>{
          book.querySelectorAll('details').forEach((d,i)=>d.open=opened[i])
          await document.fonts.ready
          for(const img of document.images) await img.decode()
        }""",opened)
        return page.pdf(format='A4',print_background=True,display_header_footer=False)
