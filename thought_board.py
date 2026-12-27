"""Workspace board persistence and exact, reviewable multimodal requests."""
import base64
import json
import re
import uuid
from pathlib import Path

import requests
import model_client
from storage import digest, safe_course_name

MAX_IMAGES = 4
MAX_PROMPT = 60000
MAX_LAYOUT = 16 * 1024 ** 2


def board_file(ws):
    path = ws / '.learning-board.json'
    if path.resolve() != path:
        raise ValueError('画布路径不能是链接')
    return path


def layout(ws, data):
    path = board_file(ws)
    raw = path.read_bytes() if path.exists() else b'{}'
    if data['op'] == 'boardLoad':
        return dict(version=digest(raw), layout=json.loads(raw))
    if digest(raw) != data['version']:
        raise ValueError('另一窗口已更改画布，请重新加载后再编辑')
    body = json.dumps(data['layout'], ensure_ascii=False, allow_nan=False).encode()
    if len(body) > MAX_LAYOUT:
        raise ValueError('画布布局过大，请减少笔迹')
    tmp = path.with_suffix('.' + uuid.uuid4().hex + '.tmp')
    with tmp.open('xb') as f:
        f.write(body)
    tmp.replace(path)
    return dict(version=digest(body))


def publish(ws, data):
    name = safe_course_name(data['title']) + '.md'
    path = ws / name
    body = data['body'].strip()
    if not body or '<!-- Learning Studio records -->' in body or path.resolve() != path or Path(name).is_reserved():
        raise ValueError('请检查文件名和专题内容')
    with path.open('x', encoding='utf8') as f:
        f.write(body + '\n')
    return dict(name=name)


def prepare(ws, d, locate, templates, ports):
    prompt = d['prompt'].strip()
    if not prompt:
        raise ValueError('问题为空')
    if d.get('template'):
        tpl = templates.bound(ws)
        if tpl:
            prompt = '课程教学偏好\n' + tpl['body'][:2000] + '\n\n' + prompt
    if len(prompt) > MAX_PROMPT:
        raise ValueError('本次输入超过 60000 字符，请取消部分来源')
    content = [dict(type='text', text=prompt)]
    images = d.get('images', [])
    if len(images) > MAX_IMAGES:
        raise ValueError('一次最多发送四张图片')
    for item in images:
        path = item['path']
        if not re.fullmatch(r'images/[\w.-]+\.png', path, re.I):
            raise ValueError('仅支持课题 images 中的 PNG 截图')
        file = locate(item['name'], ws).parent / path
        if file.resolve() != file or file.stat().st_size > 8 * 1024 ** 2:
            raise ValueError('图片路径无效或超过 8 MiB')
        encoded = base64.b64encode(file.read_bytes()).decode('ascii')
        content.append(dict(type='image_url', image_url=dict(url='data:image/png;base64,' + encoded)))
    opts = ports.get_model_opts()
    payload = dict(messages=[dict(role='user', content=content if images else prompt)], max_tokens=4096)
    if opts.get('disable_thinking'):
        payload['chat_template_kwargs'] = dict(enable_thinking=False)
    url = ports.endpoint()
    version = digest(json.dumps([url, payload]).encode())
    if d['op'] == 'boardPreview':
        return dict(version=version, text=prompt)
    if version != d['version']:
        raise ValueError('图片、教学偏好或模型设置已变化，请重新预览')
    payload['model'] = requests.get(url + 'models', timeout=5).json()['data'][0]['id']
    answer = model_client.ask_once(url, payload)
    if not answer or not answer.strip():
        raise ValueError('模型没有返回正文')
    return dict(text=answer)
