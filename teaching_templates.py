"""Portable Markdown templates and course-local teaching snapshots."""
from pathlib import Path
import json, re, uuid
from hashlib import sha256

PAPER = Path(__file__).parent/'teaching/templates/paper.md'
DEFAULT = '按学习目标组织讲解，区分已知事实与不确定内容，核对要求是否逐项落实'


def parse(body):
    if not isinstance(body, str) or not body.strip() or len(body)>100000 or '\x00' in body:
        raise ValueError('请提供 1 至 100000 字符的文本模板')
    lines = body.strip().splitlines()
    title = lines[0].lstrip('# ').strip()
    if not title or len(title)>100 or not any(x.strip() for x in lines[1:]):
        raise ValueError('首行填写模板名称（100 字以内），另起一行填写教学要求')
    checks = re.findall(r'(?m)^\s*[-*] \[[ xX]\][ \t]+([^\r\n]+)', body)
    return dict(title=title, body=body, checks=checks or [DEFAULT])


def checked(path):
    if path.resolve()!=path:
        raise ValueError('模板路径不能经过链接')
    return path


def bound(folder):
    file = checked(folder/'.learning-template.json')
    return parse(json.loads(file.read_text(encoding='utf8'))['body']) if file.exists() else None


def write(file, data):
    file.parent.mkdir(parents=True,exist_ok=True)
    tmp = file.with_name(uuid.uuid4().hex+'.tmp')
    try:
        tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
        tmp.replace(file)
    finally:
        tmp.unlink(missing_ok=True)


def handle(folder, state, request):
    library = checked(state.parent/'templates.json')
    saved = json.loads(library.read_text(encoding='utf8')) if library.exists() else {}
    items = {'paper':parse(PAPER.read_text(encoding='utf8'))}
    items.update({key:parse(value) for key,value in saved.items()})
    current = bound(folder)
    version = sha256(json.dumps([str(folder),items,current]).encode()).hexdigest()
    action = request.get('action')
    if not action:
        return dict(items=items,current=current,folder=str(folder),version=version)
    if request.get('version')!=version:
        raise ValueError('课程或模板已变化，请复制草稿并重新打开模板库')
    key = request.get('key')
    if action=='bind':
        file = checked(folder/'.learning-template.json')
        if key:
            write(file,items[key])
        else:
            file.unlink(missing_ok=True)
    elif action in ('save','delete'):
        if key and key not in saved:
            raise ValueError('内置模板请另存为副本')
        if action=='delete':
            del saved[key]
        else:
            saved[key or uuid.uuid4().hex] = parse(request['body'])['body']
        write(library,saved)
    else:
        raise ValueError('未知模板操作')
    return handle(folder,state,{})
