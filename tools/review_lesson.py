"""Audit the final lesson, including images created outside the standard renderer."""
import hashlib, json, re, sys, tempfile
from pathlib import Path
from urllib.parse import unquote
from PIL import Image, ImageChops
from lesson import batch, check

def review(path,vision=False,base=None):
    path=path.resolve()
    root=base or path.parent
    body=path.read_text('utf-8-sig').split('<!-- Learning Studio records -->')[0]
    digest=hashlib.sha256(body.encode())
    errors=[]
    body=re.sub(r'(?ms)^```.*?^```[^\n]*','',body)
    links=re.findall(r'!\[[^\]\n]*\]\(\s*(<[^>]+>|[^\s)]+)(?:\s+["\'][^\n]*?["\'])?\s*\)',body)
    if len(links)!=len(re.findall(r'!\[',body)) or re.search(r'<(?:img|svg)\b',body,re.I):
        errors.append('存在未解析的图片，请改为本地 Markdown 行内图片')
    for i,link in enumerate(links,1):
        try:
            rel=Path(unquote(link.strip('<>')))
            pic=(root/rel).resolve()
            if rel.is_absolute() or not pic.is_relative_to(root):
                raise ValueError('图片必须使用课题内相对路径')
            digest.update(pic.read_bytes())
            with Image.open(pic) as im:
                im.load()
                status='无绘图清单，须逐项目检'
                context=next((line for line in body.splitlines() if link in line),'')
                match=re.fullmatch(r'(.+)-(\d{2,})\.png',pic.name)
                spec=pic.with_name(match[1]+'.json') if match else pic.with_suffix('.figure.json')
                if spec and spec.is_file():
                    if not spec.resolve().is_relative_to(root):
                        raise ValueError('清单越界')
                    raw=spec.read_bytes()
                    digest.update(raw)
                    row=json.loads(raw.decode('utf-8-sig'))[int(match[2])-1 if match else 0]
                    context=json.dumps(row,ensure_ascii=False)
                    if 'spec' in row:
                        check(im)
                        with tempfile.TemporaryDirectory() as tmp:
                            test=Path(tmp)/'review.json'
                            test.write_text(json.dumps([row]),encoding='utf8')
                            batch(test)
                            with Image.open(test.with_name('review-01.png')) as fresh:
                                if im.size!=fresh.size or ImageChops.difference(im.convert('RGB'),fresh.convert('RGB')).getbbox():
                                    raise ValueError('与当前清单重绘结果不一致，请核对旧图或渲染环境')
                        status='重绘一致，仍须目检'
                elif pic.with_suffix('.source.json').is_file():
                    meta=pic.with_suffix('.source.json')
                    if not meta.resolve().is_relative_to(root):
                        raise ValueError('来源信息越界')
                    info=json.loads(meta.read_text('utf8'))
                    if hashlib.sha256(pic.read_bytes()).hexdigest()!=info.get('png_sha256'):
                        raise ValueError('联网图片与来源记录不符')
                    status='来源记录与图片一致，仍须目检'
                if vision:
                    from vision_review import inspect_image
                    from ports import endpoint
                    print('视觉复核',inspect_image(im,context,endpoint()))
                print(f'{i}. {pic} ({im.width}×{im.height}) {status}')
        except Exception as e:
            errors.append(f'图 {i} {link} {e}')
    if errors:
        raise ValueError('\n'.join(errors))
    return digest.hexdigest(),len(links)

if __name__=='__main__':
    key,count=review(Path(sys.argv[1]),'--vision' in sys.argv[2:])
    print(f'共 {count} 张图。正文与配图指纹 {key}')
    print('待审核：逐图看原图与阅读器缩放效果，核对元件、极性、连线、标注、裁切和图文一致性。核算公式、例题和适用条件。')
