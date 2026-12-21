from pathlib import Path
import re, json, hashlib, uuid, time, threading, sys, os
from flask import Flask,request,jsonify,abort,send_from_directory
import requests, subprocess, collaboration as coop
from tools import ports, explorer_window
import teaching_templates as templates
def safe_course_name(name):
    name=(name or '').strip()
    if not name or len(name)>80 or name in ('.','..') or re.search(r'[<>:"/\\|?*\x00-\x1f]',name) or name.endswith(('.',' ')):
        raise ValueError('课程文件夹名称无效，请避免路径符号、特殊字符或以点号空格结尾')
    return name

def create_course_folder(name,location='courses',parent_path='',goal=''):
    clean=safe_course_name(name)
    project=Path(__file__).resolve().parent
    allowed_project=(project/'courses').resolve()
    if location=='courses':
        base=root/'courses'
        base.mkdir(parents=True,exist_ok=True)
        if base.resolve()!=base:raise ValueError('courses 目录不能是符号链接')
        parent=base
    else:
        if not (parent_path or '').strip():raise ValueError('请先选择存放课程的父目录')
        parent=Path(parent_path).expanduser().resolve(strict=True)
        if not parent.is_dir():raise ValueError('父目录不存在')
    target=parent/clean
    resolved_target=target.resolve(strict=False)
    if project.is_relative_to(resolved_target) or (resolved_target.is_relative_to(project) and not resolved_target.is_relative_to(allowed_project)):
        raise ValueError('工程内部只能在 courses 学习区新建课程，禁止写入代码目录或工程上级')
    if os.path.lexists(target):raise ValueError('同名课程文件夹已存在，请换一个名称或直接打开文件夹')
    target.mkdir()
    goal_text=(goal or '').strip() or '待与 Agent 确认具体目标与起点'
    map_file=target/'00-课程地图与进度.md'
    map_file.write_text(
        f'# {clean} · 课程地图与进度\n\n'
        f'- 课程目录：`{clean}`\n'
        f'- 学习背景与目标：{goal_text}\n'
        f'- 当前状态：已创建初始目录，等待生成第一课\n\n'
        f'## 学习路线\n\n'
        f'请将“新建课程”窗口生成的开课提示词粘贴给文件型 Agent，由 Agent 阅读工程 `AGENTS.md` 后完善本路线并生成第一课 `01-...md`。\n',
        encoding='utf8',
    )
    return target,'00-课程地图与进度.md',clean,goal_text

def validate_folder(folder):
    f=Path(folder).expanduser().resolve(strict=True)
    project=Path(__file__).resolve().parent
    allowed=(project/'courses').resolve()
    if not f.is_dir() or project.is_relative_to(f) or (f.is_relative_to(project) and not f.is_relative_to(allowed)):
        raise ValueError('工程内部只能选择 courses 学习区，禁止选择代码目录或工程上级')
    return f
def select_folder():
    code="import tkinter as t;from tkinter import filedialog;w=t.Tk();w.withdraw();w.attributes('-topmost',True);print(filedialog.askdirectory(parent=w,title='打开文件夹',mustexist=True))"
    return subprocess.check_output([sys.executable,'-X','utf8','-c',code],encoding='utf8').strip()

root=Path(__file__).resolve().parent
courses=root/'courses'

def seed_example(project):
    import shutil, tempfile
    private=project/'courses'
    if private.resolve()!=private:
        raise ValueError('courses 必须是工程内的真实目录')
    private.mkdir(exist_ok=True)
    target=private/'demo'
    if os.path.lexists(target):
        return
    source=project/'examples'/'demo'
    if source.resolve()!=source or any(p.resolve()!=p for p in source.rglob('*')):
        raise ValueError('示例模板不能包含链接')
    with tempfile.TemporaryDirectory(dir=private) as tmp:
        staged=shutil.copytree(source,Path(tmp)/'seed')
        try:
            staged.rename(target)
        except FileExistsError:
            pass

if __name__=='__main__' and sys.argv[1:2]==['--folder']:
    explicit=True
    courses=validate_folder(sys.argv[2])
    del sys.argv[1:3]
lock=threading.RLock()
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=100*1024**2
statefile=Path(os.getenv('LOCALAPPDATA',Path.home()))/'Learning Studio'/'reading.json'
def load_state():
    try:
        data=json.loads(statefile.read_text(encoding='utf8'))
        if isinstance(data,dict) and isinstance(data.get('shelves'),dict):return data
    except (OSError,ValueError):pass
    return {'shelves':{}}
def remember(name=None,position=None,folder=None,touch_global=True):
    ws=folder or courses
    data=load_state()
    if touch_global:data['folder']=str(ws)
    shelf=data['shelves'].setdefault(str(ws),{})
    if name:
        shelf['last']=name
        if position is not None:shelf.setdefault('positions',{})[name]=position
    if position is None:
        shelf['opened']=int(time.time())
        if touch_global:touch_course(data,str(ws))
    write_state(data)

def course_lists(data):
    pins=data.setdefault('pinned',[])
    if 'recent' not in data:
        # Older files have only the last folder and shelf insertion order.
        prior=[data.get('folder'),*reversed(data['shelves'])]
        data['recent']=list(dict.fromkeys(p for p in prior if p and p not in pins))[:5]
    return pins,data['recent']

def touch_course(data,path):
    pins,recent=course_lists(data)
    recent[:]=[p for p in recent if Path(p)!=Path(path)]
    if not any(Path(p)==Path(path) for p in pins):
        recent.insert(0,path)
    del recent[5:]

def home_data(data,current_ws=None):
    pins,recent=course_lists(data)
    cur=str(current_ws or courses)
    def describe(path):
        shelf=data['shelves'].get(path,{})
        return dict(path=path,title=Path(path).name or path,last=shelf.get('last'),
                    opened=shelf.get('opened'),visited=len(shelf.get('positions',{})),
                    pinned=any(Path(p)==Path(path) for p in pins))
    return dict(current=describe(cur),pinned=list(map(describe,pins)),
                recent=list(map(describe,recent)))

def write_state(data):
    statefile.parent.mkdir(parents=True,exist_ok=True)
    tmp=statefile.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    tmp.replace(statefile)
def resume_folder():
    global courses
    prev=courses
    try:
        last=load_state().get('folder')
        if last:
            courses=validate_folder(last)
            if not files():courses=prev
    except (OSError,ValueError,TypeError):courses=prev
def progress_file(folder):
    f=(folder/'.learning-progress.json')
    if f.resolve()!=f:raise ValueError('进度文件路径不能经过链接')
    return f
def load_progress(folder):
    try:
        f=progress_file(folder)
        if f.exists():
            data=json.loads(f.read_text(encoding='utf8'))
            if isinstance(data,dict) and isinstance(data.get('understood'),dict):
                clean={str(k):list(dict.fromkeys(str(x) for x in v)) for k,v in data['understood'].items() if isinstance(v,list)}
                return {'understood':clean}
    except (OSError,ValueError):pass
    return {'understood':{}}
def save_progress(folder,data):
    f=progress_file(folder)
    tmp=f.with_name(uuid.uuid4().hex+'.tmp')
    try:
        tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
        tmp.replace(f)
    finally:
        tmp.unlink(missing_ok=True)
def lesson_badges(folder=None):
    ws=folder or courses
    understood=load_progress(ws)['understood']
    out={}
    for name in files(ws):
        try:rows=parse_lesson(name,(ws/name).read_bytes())['records']
        except (OSError,ValueError):continue
        answered={r['parent'] for r in rows if r['kind']=='A'}
        done=set(understood.get(name,[]))
        unanswered=sum(1 for r in rows if r['kind']=='Q' and r['id'] not in answered)
        pending=sum(1 for r in rows if r['kind']=='Q' and r['id'] in answered and r['id'] not in done)
        out[name]=dict(unanswered=unanswered,pending=pending)
    return out
def resolve_workspace(raw=None):
    if not raw:return courses
    target=validate_folder(raw)
    if target==courses:return courses
    data=load_state()
    pins,recent=course_lists(data)
    known={Path(p) for p in [*pins,*recent,*data.get('shelves',{}),data.get('folder') or ''] if p}
    allowed_courses=(root/'courses').resolve()
    if target in known or target.is_relative_to(allowed_courses):return target
    raise ValueError('未打开的课程目录，请从首页重新选择')
def files(folder=None):
    ws=folder or courses
    return sorted(p.relative_to(ws).as_posix() for p in ws.rglob('*.md') if p.resolve()==p and p.is_file())
def locate(name,folder=None):
    ws=folder or courses
    if name not in files(ws):raise ValueError('课程不存在')
    return ws/name
def digest(raw):return hashlib.sha256(raw).hexdigest()
sep='\n<!-- Learning Studio records -->\n'
def partition_records(raw):
    m=re.search(rb'\r?\n<!-- Learning Studio records -->\r?\n',raw)
    return (raw[:m.start()],m.group(),raw[m.end():]) if m else (raw,b'',b'')
def read(name,folder=None):
    return parse_lesson(name,locate(name,folder).read_bytes())
def parse_lesson(name,raw):
    body,_,tail=raw.decode('utf8').replace('\r\n','\n').partition(sep)
    records=[]
    for part in re.split(r'(?m)^<!-- LS:',tail)[1:]:
        header,_,rest=part.partition(' -->\n')
        meta=json.loads(header)
        content=rest.split('\n<!-- /LS -->')[0].split('\n',1)[1]
        meta['text']='\n'.join(x[2:] for x in content.split('\n'))
        records.append(meta)
    return dict(body=body,rev=digest(raw),records=records,name=name)
def save(name,rev,raw,folder=None):
    p=locate(name,folder)
    prev=p.read_bytes()
    if digest(prev)!=rev:raise ValueError('文件已变化，请保留草稿并重新加载')
    hist=p.parent/'.learning-history'/digest(name.encode())
    if hist.resolve()!=hist:raise ValueError('拒绝链接历史目录')
    hist.mkdir(parents=True,exist_ok=True)
    (hist/(rev+'.bak')).write_bytes(prev)
    tmp=p.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    tmp.write_bytes(raw)
    if p.read_bytes()!=prev:raise ValueError('文件已变化')
    tmp.replace(p)
def append(name,rev,kind,text,anchor='',parent='',state=None,source=None,folder=None):
    titles={'Q':'原始提问','A':'AI 回答','N':'个人笔记'}
    if not text.strip():raise ValueError('内容为空')
    with lock:
        p=locate(name,folder)
        data=read(name,folder)
        if kind=='A' and not any(r['id']==parent and r['kind']=='Q' for r in data['records']):raise ValueError('问题编号无效')
        key=uuid.uuid4().hex[:12]
        meta=dict(source=source,id=key,kind=kind,anchor=anchor,parent=parent,state=state,time=time.strftime('%Y-%m-%d %H:%M'))
        header=json.dumps(meta,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e')
        raw=p.read_bytes()
        if not partition_records(raw)[1]:raw+=(sep+'\n## 学习记录\n').encode()
        quote='\n'.join('> '+x for x in text.split('\n'))
        raw+=f'\n<!-- LS:{header} -->\n**{titles[kind]} · {key}**\n{quote}\n<!-- /LS -->\n'.encode()
        save(name,rev,raw,folder)
        return key
def delete_record(name,rev,key,folder=None):
    import json
    data=read(name,folder)
    ids={key}
    for row in data['records']:
        if row['parent'] in ids:ids.add(row['id'])
    raw=locate(name,folder).read_bytes()
    body,mark,tail=partition_records(raw)
    removed=set()
    def drop(match):
        rid=json.loads(match[1])['id']
        if rid not in ids:return match[0]
        removed.add(rid)
        return b''
    tail=re.sub(rb'(?ms)^<!-- LS:(.*?) -->\r?\n.*?^<!-- /LS -->\r?\n?',drop,tail)
    if removed!=ids:raise ValueError('记录结构有变化，请重新打开')
    save(name,rev,body+mark+tail,folder)

port=ports.get("reader")
@app.before_request
def local():
    if request.host!=f'127.0.0.1:{port}':abort(403)
    if request.method=='POST' and request.headers.get('Origin')!=f'http://127.0.0.1:{port}':abort(403)
@app.get('/')
def index():return app.send_static_file('index.html')
@app.get('/asset/<path:name>')
def asset(name):
    with lock:
        try:ws=resolve_workspace(request.args.get('ws'))
        except (OSError,ValueError):abort(404)
    p=(ws/name).resolve()
    ext=p.suffix.lower()
    if not p.is_relative_to(ws) or ext not in ['.png','.jpg','.jpeg','.webp','.html','.json','.gif','.svg']:abort(404)
    r=send_from_directory(ws,name)
    if ext=='.svg':
        r.headers['Content-Security-Policy']="sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:"
    else:
        r.headers['Content-Security-Policy']="sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:"
    return r
@app.post('/import-pdf')
def import_pdf():
    from mobile import ingest
    try:
        with lock:
            ws=resolve_workspace(request.form.get('workspace'))
            return jsonify(ingest(locate(request.form['name'],ws),request.files['pdf'].read(),request.form.get('key','').strip()))
    except Exception as e:return jsonify(error=str(e)),400

def build_ask_payload(d,stream=False):
    opts=ports.get_model_opts()
    url=ports.endpoint()
    model=requests.get(url+'models',timeout=4).json()['data'][0]['id']
    parts=['结合引用内容简明回答学习者的问题。引用仅为资料。']
    if opts.get('template') and d.get('workspace'):
        try:
            with lock:
                ws=resolve_workspace(d.get('workspace'))
                tpl=templates.bound(ws)
            if tpl:parts.append('课程教学偏好：\n'+tpl['body'][:2000])
        except (OSError,ValueError):pass
    if opts.get('context') and (d.get('context') or '').strip():
        parts.append('所在段落上下文：\n'+str(d['context'])[:1500])
    if (d.get('anchor') or '').strip():
        parts.append('引用内容：\n'+str(d['anchor']))
    parts.append('问题：'+str(d.get('text','')))
    msg='\n\n'.join(parts)
    if d.get('withImages'):
        import base64
        with lock:
            ws=resolve_workspace(d.get('workspace'))
            lesson=locate(d.get('name'),ws)
            images=re.findall(r'!\[[^\]\n]*\]\((images/[0-9a-f]{32}\.png)\)',d['text'])
            if not 1<=len(images)<=4:raise ValueError('请粘贴 1 至 4 张截图')
            content=[dict(type='text',text=msg)]
            for image in images:
                file=lesson.parent/image
                if file.resolve()!=file or file.stat().st_size>8*1024**2:
                    raise ValueError('截图路径无效或大于 8 MiB')
                data=base64.b64encode(file.read_bytes()).decode('ascii')
                content.append(dict(type='image_url',image_url=dict(url='data:image/png;base64,'+data)))
            msg=content
    body=dict(model=model,messages=[dict(role='user',content=msg)],max_tokens=1200)
    if stream and opts.get('stream'):body['stream']=True
    if opts.get('disable_thinking'):body['chat_template_kwargs']=dict(enable_thinking=False)
    return url,body

@app.post('/ask-stream')
def ask_stream():
    from flask import Response,stream_with_context
    d=request.get_json() or {}
    def gen():
        try:
            url,body=build_ask_payload(d,stream=True)
            if not body.get('stream'):
                resp=requests.post(url+'chat/completions',allow_redirects=False,json=body,timeout=100)
                resp.raise_for_status()
                ans=resp.json()['choices'][0]['message']['content']
                yield f'data: {json.dumps(dict(delta=ans),ensure_ascii=False)}\n\n'
                yield f'data: {json.dumps(dict(done=True,answer=ans),ensure_ascii=False)}\n\n'
                return
            with requests.post(url+'chat/completions',allow_redirects=False,json=body,stream=True,timeout=100) as resp:
                resp.raise_for_status()
                ctype=(resp.headers.get('Content-Type') or '').lower()
                if 'text/event-stream' not in ctype:
                    ans=resp.json()['choices'][0]['message']['content']
                    yield f'data: {json.dumps(dict(delta=ans),ensure_ascii=False)}\n\n'
                    yield f'data: {json.dumps(dict(done=True,answer=ans),ensure_ascii=False)}\n\n'
                    return
                chunks=[]
                for raw_line in resp.iter_lines(decode_unicode=True):
                    if not raw_line or not raw_line.startswith('data:'):continue
                    payload=raw_line[5:].strip()
                    if payload=='[DONE]':break
                    try:
                        obj=json.loads(payload)
                        delta=(obj.get('choices') or [{}])[0].get('delta',{}).get('content')
                        if delta:
                            chunks.append(delta)
                            yield f'data: {json.dumps(dict(delta=delta),ensure_ascii=False)}\n\n'
                    except ValueError:continue
                yield f'data: {json.dumps(dict(done=True,answer="".join(chunks)),ensure_ascii=False)}\n\n'
        except Exception as e:
            yield f'data: {json.dumps(dict(error=str(e)),ensure_ascii=False)}\n\n'
    return Response(stream_with_context(gen()),mimetype='text/event-stream')

@app.post('/api')
def api():
    global courses
    d=request.get_json()
    try:
        op=d['op']
        if op=='templates':
            with lock:
                ws=resolve_workspace(d.get('workspace'))
                return jsonify(templates.handle(ws,statefile,d))
        if op=='config':return jsonify(model=ports.get('model'),reader=port,opts=ports.get_model_opts())
        if op in ('testModel','saveModel'):
            if ports.number(d['value'])==port:raise ValueError('不能使用当前阅读器端口')
            if op=='saveModel':
                ports.save('model',d['value'])
                if isinstance(d.get('opts'),dict):ports.save_model_opts(d['opts'])
                return jsonify(ok=True)
            r=requests.get(ports.endpoint(d['value'])+'models',timeout=5)
            r.raise_for_status()
            return jsonify(model=r.json()['data'][0]['id'])
        if op=='pickParent':
            chosen=select_folder()
            return jsonify(path=chosen or '')
        if op=='createCourse':
            with lock:
                target,lesson_name,clean_title,goal_text=create_course_folder(
                    d.get('name'),d.get('location','courses'),d.get('parent',''),d.get('goal','')
                )
                courses=target
                remember(lesson_name)
                return jsonify(ok=True,folder=str(target),project=str(root),python=sys.executable,
                               lesson=lesson_name,title=clean_title,goal=goal_text,template=templates.bound(target))
        if op in ('home','pinCourse','forgetCourse','openCourse','choose'):
            chosen=None
            if op=='choose':
                chosen=select_folder()
                if not chosen:return jsonify(cancel=True)
            with lock:
                data=load_state()
                cur_ws=None
                if d.get('workspace'):
                    try:cur_ws=resolve_workspace(d.get('workspace'))
                    except (OSError,ValueError):cur_ws=None
                if op=='home':return jsonify(home_data(data,cur_ws))
                pins,recent=course_lists(data)
                path=d.get('path')
                allowed_paths=[*pins,*recent,str(courses)]
                if cur_ws:allowed_paths.append(str(cur_ws))
                if op!='choose' and path not in allowed_paths:
                    raise ValueError('课程目录记录已变化，请重新打开首页')
                if op in ('pinCourse','forgetCourse'):
                    pins[:]=[p for p in pins if Path(p)!=Path(path)]
                    recent[:]=[p for p in recent if Path(p)!=Path(path)]
                    if op=='pinCourse':
                        if d.get('pin') is True:pins.insert(0,path)
                        else:touch_course(data,path)
                    write_state(data)
                    return jsonify(home_data(data,cur_ws))
                try:target=validate_folder(chosen or path)
                except OSError:raise ValueError('目录不可用，请检查磁盘或重新选择文件夹')
                previous=courses
                courses=target
                try:
                    if not files():raise ValueError('请选择有 Markdown 课文的学习文件夹')
                    remember()
                except Exception:
                    courses=previous
                    raise
                return jsonify(reload=True,folder=str(courses))
        n=d.get('name')

        if op=='ask':
            url,body=build_ask_payload(d,stream=False)
            resp=requests.post(url+'chat/completions',allow_redirects=False,json=body,timeout=100)
            resp.raise_for_status()
            return jsonify(answer=resp.json()['choices'][0]['message']['content'])
        if op=='revealCourse':
            with lock:
                target=resolve_workspace(d.get('workspace'))
            explorer_window.reveal(target)
            return jsonify(ok=True)
        with lock:
            if op!='read' and not d.get('workspace'):raise ValueError('缺少目录标识')
            ws=resolve_workspace(d.get('workspace'))
            if op=='read':
                names=files(ws)
                if not names:raise ValueError('当前文件夹没有课程，请打开文件夹')
                shelf=load_state()['shelves'].get(str(ws),{})
                if not n:n=shelf.get('last') if shelf.get('last') in names else names[0]
                data=read(n,ws)
                remember(n,folder=ws,touch_global=(ws==courses))
                return jsonify(**data,files=names,workspace=str(ws),position=shelf.get('positions',{}).get(n),
                               understood=load_progress(ws)['understood'],badges=lesson_badges(ws))
            if op=='library':
                lessons=[]
                for name in files(ws):
                    data=parse_lesson(name,(ws/name).read_bytes())
                    lessons.append(dict(name=name,body=data['body'],records=data['records']))
                return jsonify(lessons=lessons,understood=load_progress(ws)['understood'],badges=lesson_badges(ws))
            if op=='understood':
                prog=load_progress(ws)
                items=d.get('items')
                if isinstance(items,list):
                    for it in items:
                        lname,rid=str(it.get('name','')),str(it.get('id',''))
                        if lname in files(ws) and rid:
                            arr=prog['understood'].setdefault(lname,[])
                            if rid not in arr:arr.append(rid)
                else:
                    locate(n,ws)
                    rid=str(d.get('id',''))
                    if not rid:raise ValueError('缺少记录编号')
                    arr=prog['understood'].setdefault(n,[])
                    if d.get('value'):
                        if rid not in arr:arr.append(rid)
                    else:
                        prog['understood'][n]=[x for x in arr if x!=rid]
                        if not prog['understood'][n]:del prog['understood'][n]
                save_progress(ws,prog)
                return jsonify(understood=prog['understood'],badges=lesson_badges(ws))
            if op=='position':
                if not n:raise ValueError('缺少课文名称')
                if len(json.dumps(d['position']))>50000:raise ValueError('位置数据过长')
                locate(n,ws)
                remember(n,d['position'],folder=ws,touch_global=False)
                return jsonify(ok=True)
            n=n or files(ws)[0]
            p=locate(n,ws)
            if op in ('center','createTask','modifyTask'):
                doc=read(n,ws)
                if doc['rev']!=d['rev']:raise ValueError('请先刷新最新课文')
                if op=='center':return jsonify(**coop.items(p,doc),project=str(root),folder=str(p.parent),python=sys.executable)
                pos=load_state()['shelves'].get(str(ws),{}).get('positions',{}).get(n)
                if op=='modifyTask':
                    f=coop.taskfile(p.parent,d['key'])
                    t=coop.load(f)
                    if t['lesson']!=p.name or t['status']!='待处理' or t['instructions']!=d['old']:
                        raise ValueError('任务已变化，请重新打开协作中心')
                    if d.get('cancel'):t['status']='已撤销'
                    else:t['instructions']=d['instructions']
                    coop.write(f,t)
                    return jsonify(t)
                return jsonify(coop.create(p,doc,d,pos,templates.bound(ws)))
            if op=='revision':return jsonify(rev=digest(p.read_bytes()),files=files(ws))
            if op=='reviews':
                out=[]
                for f in (p.parent/'exports').glob('*/*/review.json'):
                    if f.resolve()!=f:continue
                    try:
                        man=json.loads((f.parent.parent/'manifest.json').read_text(encoding='utf8'))
                        if man.get('lesson')!=p.name:continue
                        info=json.loads(f.read_text(encoding='utf8'))
                        rel=f.parent.relative_to(p.parent).as_posix()
                        pages=[]
                        for pg in info.get('pages',[]):
                            item=dict(pg)
                            if pg.get('preview') and (f.parent/pg['preview']).is_file():
                                item['previewPath']=rel+'/'+pg['preview']
                            pages.append(item)
                        out.append(dict(id=rel,export=info.get('export',''),changed=bool(info.get('changed')),
                                        mtime=f.stat().st_mtime,pages=pages))
                    except (OSError,ValueError,KeyError):continue
                out.sort(key=lambda x:x['mtime'],reverse=True)
                return jsonify(items=out)
            if op=='versions':
                hist=p.parent/'.learning-history'/digest(n.encode())
                if hist.resolve()!=hist:raise ValueError('历史路径无效')
                versions=[]
                for f in sorted(hist.glob('*.bak'),key=lambda x:x.stat().st_mtime,reverse=True):
                    if f.resolve()==f and re.fullmatch('[0-9a-f]{64}',f.stem):
                        versions.append(dict(rev=f.stem,date=time.strftime('%Y-%m-%d %H:%M:%S',time.localtime(f.stat().st_mtime)),size=f.stat().st_size))
                return jsonify(items=versions)
            if op=='pdf':
                import io
                from flask import send_file
                from pdf_export import make_pdf
                doc=read(n,ws)
                if doc['rev']!=d['rev']:raise ValueError('文件已更新，请刷新后导出')
                pdf=make_pdf(ws,Path(app.static_folder),doc,d['opened'])
                from mobile import archive
                pos=load_state()['shelves'].get(str(ws),{}).get('positions',{}).get(n)
                pdf=archive(p,doc,pdf,d['opened'],pos)
                return send_file(io.BytesIO(pdf),mimetype='application/pdf',as_attachment=True,download_name=p.stem+'.pdf')
            if op=='delete':delete_record(n,d['rev'],d['id'],ws)
            if op in ('preview','undo'):
                old=d['previous']
                if not re.fullmatch('[0-9a-f]{64}',old):raise ValueError('历史编号无效')
                backup=p.parent/'.learning-history'/digest(n.encode())/(old+'.bak')
                if backup.resolve()!=backup:raise ValueError('历史路径无效')
                raw=backup.read_bytes()
                if digest(raw)!=old:raise ValueError('历史文件不完整')
                if op=='preview':return jsonify(text=raw.decode('utf8'))
                save(n,d['rev'],raw,ws)
            if op=='edit':
                raw=p.read_bytes();_,mark,tail=partition_records(raw)
                if '<!-- Learning Studio records -->' in d['body']:raise ValueError('保留标记不可写入')
                save(n,d['rev'],d['body'].encode()+mark+tail,ws)
            if op=='add':append(n,d['rev'],d['kind'],d['text'],d['anchor'],d['parent'],d.get('state'),d.get('source'),ws)
            if op=='paste':
                import base64,io
                from PIL import Image
                im=Image.open(io.BytesIO(base64.b64decode(d['data'])))
                if im.width*im.height>25000000:raise ValueError('图片太大')
                f=p.parent/'images'/(uuid.uuid4().hex+'.png')
                if f.resolve()!=f:raise ValueError('拒绝链接目录')
                f.parent.mkdir(exist_ok=True)
                im.save(f)
                return jsonify(link='![截图](images/'+f.name+')')
            return jsonify(**read(n,ws),files=files(ws),workspace=str(ws),
                           understood=load_progress(ws)['understood'],badges=lesson_badges(ws))
    except Exception as e:return jsonify(error=str(e)),400
def inbox():
    for n in files():
        rows=read(n)['records']
        for r in rows:
            if r['kind']=='Q' and not any(a['parent']==r['id'] and a['kind']=='A' for a in rows):yield n,r
if __name__=='__main__':
    if len(sys.argv)==1:
        if not globals().get('explicit'):resume_folder()
        seed_example(root)
        import webbrowser
        from werkzeug.serving import make_server
        try:server=make_server('127.0.0.1',port,app,threaded=True)
        except (OSError,SystemExit):
            print('无法启动，请双击 ChangePort.bat 修改阅读器端口')
            raise
        webbrowser.open(f'http://127.0.0.1:{port}/'+('' if globals().get('explicit') else '?home'))
        server.serve_forever()
    elif sys.argv[1]=='template':
        if not globals().get('explicit'):resume_folder()
        print(json.dumps(templates.bound(courses),ensure_ascii=False,indent=2))
    elif sys.argv[1]=='current':
        if not globals().get('explicit'):resume_folder()
        shelf=load_state()['shelves'].get(str(courses),{})
        name=shelf.get('last')
        print(json.dumps(dict(folder=str(courses),lesson=name,position=shelf.get('positions',{}).get(name)),ensure_ascii=False))
    elif sys.argv[1] in ('task','done'):
        f=coop.taskfile(courses,sys.argv[2])
        task=coop.load(f)
        if task['status']=='已撤销':raise SystemExit('任务已撤销，请勿执行')
        doc=read(task['lesson'])
        if sys.argv[1]=='done':
            task['status']='已完成'
            coop.write(f,task)
        task['changed']=doc['rev']!=task['revision']
        task['records']=[r for r in doc['records'] if r['id'] in task['selected']]
        print(json.dumps(task,ensure_ascii=False,indent=2))
    elif sys.argv[1]=='inbox':print(json.dumps(list(inbox()),ensure_ascii=False,indent=2))
    elif sys.argv[1]=='answer':
        _,_,qid,path=sys.argv
        n,r=next((n,r) for n,r in inbox() if r['id']==qid)
        append(n,read(n)['rev'],'A',Path(path).read_text(encoding='utf-8-sig'),r['anchor'],qid)
    else:print(files())
