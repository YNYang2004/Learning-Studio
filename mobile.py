"""Portable single-PDF round trip. Keep bytes and observed marks separate from interpretation."""
from pathlib import Path
import hashlib,json,re,uuid,tempfile,os
import fitz
import numpy as np
import cv2

def sha(b):return hashlib.sha256(b).hexdigest()
def write(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def safe(p):
    if p.resolve()!=p:raise ValueError('拒绝链接目录')
    return p
def archive(path,doc,pdf,opened,position):
    raw=path.read_bytes()
    if sha(raw)!=doc['rev']:raise ValueError('导出期间课文已更改，请重试')
    key=uuid.uuid4().hex[:16]
    folder=safe(path.parent/'exports'/key)
    folder.mkdir(parents=True)
    with fitz.open(stream=pdf,filetype='pdf') as f:
        pages=[]
        for page in f:
            blocks=[dict(box=list(b[:4]),text=b[4]) for b in page.get_text('blocks') if b[6]==0]
            pages.append(dict(page=page.number+1,blocks=blocks))
            page.insert_text((42,page.rect.height-18),f'LS-{key} / {page.number+1}',fontsize=8,color=(.32,.43,.46))
        pdf=f.tobytes()
    (folder/'original.pdf').write_bytes(pdf)
    (folder/'lesson.snapshot').write_bytes(raw)
    write(folder/'manifest.json',dict(id=key,lesson=path.name,rev=doc['rev'],pdf=sha(pdf),pages=pages,opened=opened,position=position))
    return pdf

def pixels(page):
    p=page.get_pixmap(matrix=fitz.Matrix(1.6,1.6),alpha=False,annots=False)
    return np.frombuffer(p.samples,np.uint8).reshape(p.height,p.width,3)

def ingest(path,data,export_id=''):
    if not data.startswith(b'%PDF-'):raise ValueError('请选择 PDF 原件')
    with fitz.open(stream=data,filetype='pdf') as f:
        if f.needs_pass or not 0<len(f)<=250:raise ValueError('需要未加密的 1–250 页 PDF')
        found=set(re.findall(r'LS-([a-f0-9]{16})',f[0].get_text()))
        if not export_id and len(found)==1:export_id=found.pop()
        if not re.fullmatch('[a-f0-9]{16}',export_id) or found-{export_id}:raise ValueError('无法匹配，请输入导出页脚的16位编号')
        base=safe(path.parent/'exports'/export_id)
        if not (base/'manifest.json').is_file():raise ValueError('本课目录找不到对应导出清单')
        meta=json.loads(safe(base/'manifest.json').read_text(encoding='utf8'))
        if meta['lesson']!=path.name:raise ValueError('请打开对应课程后再导入')
        orig=safe(base/'original.pdf').read_bytes()
        if sha(orig)!=meta['pdf']:raise ValueError('导出原件已更改')
        dest=safe(base/sha(data))
        if dest.exists():return dict(duplicate=True,folder=dest.relative_to(path.parent).as_posix())
        with tempfile.TemporaryDirectory(dir=base) as tmp,fitz.open(stream=orig,filetype='pdf') as old:
            temp=Path(tmp)
            (temp/'returned.pdf').write_bytes(data)
            pages=[]
            for i,page in enumerate(f):
                marks=[]
                for a in page.annots():
                    marks.append(dict(type=a.type[1],box=list(a.rect),text=a.info.get('content',''),colors=a.colors))
                row=dict(page=i+1,marks=marks)
                pages.append(row)
                if len(old)!=len(f) or old[i].rect!=page.rect or page.rect.get_area()>1500000:
                    row['review']='页数、尺寸或版面变化，人工核对';continue
                before,after=pixels(old[i]),pixels(page)
                mask=(cv2.absdiff(before,after).max(axis=2)>48).astype('uint8')
                if mask.mean()>.04:row['review']='差异过大，人工核对';continue
                contours,_=cv2.findContours(cv2.dilate(mask,np.ones((14,20),np.uint8)),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
                row['changes']=[]
                for c in contours:
                    x,y,w,h=cv2.boundingRect(c)
                    if mask[y:y+h,x:x+w].sum()<10:continue
                    row['changes'].append([round(k/1.6,1) for k in (x,y,x+w,y+h)])
                if marks or row['changes']:
                    row['preview']=f'page-{i+1}.png'
                    page.get_pixmap(matrix=fitz.Matrix(1.6,1.6)).save(temp/row['preview'])
            report=dict(export=export_id,lesson=path.name,changed=sha(path.read_bytes())!=meta['rev'],pages=pages)
            write(temp/'review.json',report)
            temp.rename(dest)
        return dict(folder=dest.relative_to(path.parent).as_posix(),changed=report['changed'],marks=sum(len(r['marks']) for r in pages),diff=[r['page'] for r in pages if r.get('changes')],review=[r['page'] for r in pages if r.get('review')])
