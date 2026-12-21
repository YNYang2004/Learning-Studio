"""Stateless course storage, Markdown record parsing, and progress persistence helpers."""
import hashlib
import json
import os
import re
import time
import uuid
from pathlib import Path

SEP = '\n<!-- Learning Studio records -->\n'
PROJECT_ROOT = Path(__file__).resolve().parent


def safe_course_name(name):
    name = (name or '').strip()
    if (
        not name
        or len(name) > 80
        or name in ('.', '..')
        or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
        or name.endswith(('.', ' '))
    ):
        raise ValueError('课程文件夹名称无效，请避免路径符号、特殊字符或以点号空格结尾')
    return name


def validate_folder(folder):
    f = Path(folder).expanduser().resolve(strict=True)
    allowed = (PROJECT_ROOT / 'courses').resolve()
    if not f.is_dir() or PROJECT_ROOT.is_relative_to(f) or (f.is_relative_to(PROJECT_ROOT) and not f.is_relative_to(allowed)):
        raise ValueError('工程内部只能选择 courses 学习区，禁止选择代码目录或工程上级')
    return f


def create_course_folder(root, name, location='courses', parent_path='', goal=''):
    clean = safe_course_name(name)
    allowed_project = (PROJECT_ROOT / 'courses').resolve()
    if location == 'courses':
        base = root / 'courses'
        base.mkdir(parents=True, exist_ok=True)
        if base.resolve() != base:
            raise ValueError('courses 目录不能是符号链接')
        parent = base
    else:
        if not (parent_path or '').strip():
            raise ValueError('请先选择存放课程的父目录')
        parent = Path(parent_path).expanduser().resolve(strict=True)
        if not parent.is_dir():
            raise ValueError('父目录不存在')
    target = parent / clean
    resolved_target = target.resolve(strict=False)
    if PROJECT_ROOT.is_relative_to(resolved_target) or (
        resolved_target.is_relative_to(PROJECT_ROOT) and not resolved_target.is_relative_to(allowed_project)
    ):
        raise ValueError('工程内部只能在 courses 学习区新建课程，禁止写入代码目录或工程上级')
    if os.path.lexists(target):
        raise ValueError('同名课程文件夹已存在，请换一个名称或直接打开文件夹')
    target.mkdir()
    goal_text = (goal or '').strip() or '待与 Agent 确认具体目标与起点'
    map_file = target / '00-课程地图与进度.md'
    map_file.write_text(
        f'# {clean} · 课程地图与进度\n\n'
        f'- 课程目录：`{clean}`\n'
        f'- 学习背景与目标：{goal_text}\n'
        f'- 当前状态：已创建初始目录，等待生成第一课\n\n'
        f'## 学习路线\n\n'
        f'请将“新建课程”窗口生成的开课提示词粘贴给文件型 Agent，由 Agent 阅读工程 `AGENTS.md` 后完善本路线并生成第一课 `01-...md`。\n',
        encoding='utf8',
    )
    return target, '00-课程地图与进度.md', clean, goal_text


def load_state(statefile):
    try:
        data = json.loads(statefile.read_text(encoding='utf8'))
        if isinstance(data, dict) and isinstance(data.get('shelves'), dict):
            return data
    except (OSError, ValueError):
        pass
    return {'shelves': {}}


def write_state(statefile, data):
    statefile.parent.mkdir(parents=True, exist_ok=True)
    tmp = statefile.with_suffix('.' + uuid.uuid4().hex + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding='utf8')
    tmp.replace(statefile)


def course_lists(data):
    pins = data.setdefault('pinned', [])
    if 'recent' not in data:
        prior = [data.get('folder'), *reversed(data['shelves'])]
        data['recent'] = list(dict.fromkeys(p for p in prior if p and p not in pins))[:5]
    return pins, data['recent']


def touch_course(data, path):
    pins, recent = course_lists(data)
    recent[:] = [p for p in recent if Path(p) != Path(path)]
    if not any(Path(p) == Path(path) for p in pins):
        recent.insert(0, path)
    del recent[5:]


def home_data(data, current_ws):
    pins, recent = course_lists(data)
    cur = str(current_ws)

    def describe(path):
        shelf = data['shelves'].get(path, {})
        return dict(
            path=path,
            title=Path(path).name or path,
            last=shelf.get('last'),
            opened=shelf.get('opened'),
            visited=len(shelf.get('positions', {})),
            pinned=any(Path(p) == Path(path) for p in pins),
        )

    return dict(current=describe(cur), pinned=list(map(describe, pins)), recent=list(map(describe, recent)))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def partition_records(raw):
    m = re.search(rb'\r?\n<!-- Learning Studio records -->\r?\n', raw)
    return (raw[:m.start()], m.group(), raw[m.end():]) if m else (raw, b'', b'')


def parse_lesson(name, raw):
    body, _, tail = raw.decode('utf8').replace('\r\n', '\n').partition(SEP)
    records = []
    for part in re.split(r'(?m)^<!-- LS:', tail)[1:]:
        header, _, rest = part.partition(' -->\n')
        meta = json.loads(header)
        content = rest.split('\n<!-- /LS -->')[0].split('\n', 1)[1]
        meta['text'] = '\n'.join(x[2:] for x in content.split('\n'))
        records.append(meta)
    return dict(body=body, rev=digest(raw), records=records, name=name)


def list_files(folder):
    return sorted(p.relative_to(folder).as_posix() for p in folder.rglob('*.md') if p.resolve() == p and p.is_file())


def progress_file(folder):
    f = folder / '.learning-progress.json'
    if f.resolve() != f:
        raise ValueError('进度文件路径不能经过链接')
    return f


def load_progress(folder):
    try:
        f = progress_file(folder)
        if f.exists():
            data = json.loads(f.read_text(encoding='utf8'))
            if isinstance(data, dict) and isinstance(data.get('understood'), dict):
                clean = {str(k): list(dict.fromkeys(str(x) for x in v)) for k, v in data['understood'].items() if isinstance(v, list)}
                return {'understood': clean}
    except (OSError, ValueError):
        pass
    return {'understood': {}}


def save_progress(folder, data):
    f = progress_file(folder)
    tmp = f.with_name(uuid.uuid4().hex + '.tmp')
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')
        tmp.replace(f)
    finally:
        tmp.unlink(missing_ok=True)


def lesson_badges(folder):
    understood = load_progress(folder)['understood']
    out = {}
    for name in list_files(folder):
        try:
            rows = parse_lesson(name, (folder / name).read_bytes())['records']
        except (OSError, ValueError):
            continue
        answered = {r['parent'] for r in rows if r['kind'] == 'A'}
        done = set(understood.get(name, []))
        unanswered = sum(1 for r in rows if r['kind'] == 'Q' and r['id'] not in answered)
        pending = sum(1 for r in rows if r['kind'] == 'Q' and r['id'] in answered and r['id'] not in done)
        out[name] = dict(unanswered=unanswered, pending=pending)
    return out
