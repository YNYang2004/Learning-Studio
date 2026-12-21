import json,uuid,time,re
from pathlib import Path
def directory(p):
    d=p.parent/'.learning-tasks'
    if d.resolve()!=d:raise ValueError('任务路径异常')
    return d
def taskfile(folder,key):
    if not re.fullmatch('LS-[a-f0-9]{16}',key):raise ValueError('无效任务编号')
    path=folder/'.learning-tasks'/(key+'.json')
    if path.resolve()!=path:raise ValueError('任务路径异常')
    return path
def load(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,obj):
    tmp=p.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
    tmp.replace(p)
def items(p,doc):
    answered={x['parent'] for x in doc['records'] if x['kind']=='A'}
    options=[]
    for row in doc['records']:
        if row['kind']=='N' or row['kind']=='Q' and row['id'] not in answered:
            options.append(dict(id=row['id'],label=('笔记 / 作答' if row['kind']=='N' else '实验疑问' if row['state'] else '未答问题')+' · '+row['text'][:65]))
    for f in (p.parent/'exports').glob('*/*/review.json'):
        if f.resolve()!=f:continue
        try:
            if load(f.parent.parent/'manifest.json')['lesson']!=p.name:continue
            info=load(f)
            options.append(dict(id=f.parent.relative_to(p.parent).as_posix(),label='平板批注 · '+time.strftime('%m-%d %H:%M',time.localtime(f.stat().st_mtime))+' · '+str(len(info['pages']))+' 页'))
        except (OSError,ValueError,KeyError):continue
    tasks=[]
    for file in directory(p).glob('LS-*.json'):
        if file.resolve()!=file:continue
        t=load(file)
        if t['lesson']==p.name:tasks.append(t)
    return dict(options=options,tasks=sorted(tasks,key=lambda t:t['created'],reverse=True))
def create(p,doc,d,position,teaching=None):
    existing=items(p,doc)
    valid={x['id'] for x in existing['options']}
    for t in existing['tasks']:
        if (t['status']=='待处理' and t['revision']==doc['rev'] and t['action']==d['action']
            and t.get('teaching')==teaching and set(t['selected'])==set(d['ids']) and t['instructions']==d['instructions']):
            return dict(t,reused=True)
    if set(d['ids'])-valid:raise ValueError('选项已变化，请重新打开')
    task=dict(teaching=teaching,id='LS-'+uuid.uuid4().hex[:16],lesson=p.name,revision=doc['rev'],position=position,
              action=d['action'],instructions=d['instructions'],selected=d['ids'],status='待处理',created=time.time())
    directory(p).mkdir(exist_ok=True)
    write(taskfile(p.parent,task['id']),task)
    return task
