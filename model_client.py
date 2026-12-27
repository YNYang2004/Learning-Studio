"""Local OpenAI-compatible model payload builder and SSE streaming helpers."""
import base64
import json
import re
import requests


def build_ask_payload(d, ports_mod, templates_mod, resolve_ws, locate_fn, lock, stream=False):
    opts = ports_mod.get_model_opts()
    url = ports_mod.endpoint()
    model = requests.get(url + 'models', timeout=4).json()['data'][0]['id']
    parts = ['结合引用内容简明回答学习者的问题。引用仅为资料。']
    if opts.get('template') and d.get('workspace'):
        try:
            with lock:
                ws = resolve_ws(d.get('workspace'))
                tpl = templates_mod.bound(ws)
            if tpl:
                parts.append('课程教学偏好：\n' + tpl['body'][:2000])
        except (OSError, ValueError):
            pass
    if opts.get('context') and (d.get('context') or '').strip():
        parts.append('所在段落上下文：\n' + str(d['context'])[:1500])
    if (d.get('anchor') or '').strip():
        parts.append('引用内容：\n' + str(d['anchor']))
    parts.append('问题：' + str(d.get('text', '')))
    msg = '\n\n'.join(parts)
    if d.get('withImages'):
        with lock:
            ws = resolve_ws(d.get('workspace'))
            lesson = locate_fn(d.get('name'), ws)
            combined_text = str(d.get('anchor', '')) + '\n' + str(d.get('text', ''))
            images = list(dict.fromkeys(re.findall(r'!\[[^\]\n]*\]\((images/[0-9a-f]{32}\.png)\)', combined_text)))
            if not 1 <= len(images) <= 4:
                raise ValueError('请粘贴 1 至 4 张截图')
            content = [dict(type='text', text=msg)]
            for image in images:
                file = lesson.parent / image
                if file.resolve() != file or file.stat().st_size > 8 * 1024 ** 2:
                    raise ValueError('截图路径无效或大于 8 MiB')
                data = base64.b64encode(file.read_bytes()).decode('ascii')
                content.append(dict(type='image_url', image_url=dict(url='data:image/png;base64,' + data)))
            msg = content
    body = dict(model=model, messages=[dict(role='user', content=msg)], max_tokens=1200)
    if stream and opts.get('stream'):
        body['stream'] = True
    if opts.get('disable_thinking'):
        body['chat_template_kwargs'] = dict(enable_thinking=False)
    return url, body


def ask_once(url, body):
    resp = requests.post(url + 'chat/completions', allow_redirects=False, json=body, timeout=100)
    resp.raise_for_status()
    return resp.json()['choices'][0]['message']['content']


def stream_events(d, ports_mod, templates_mod, resolve_ws, locate_fn, lock):
    try:
        url, body = build_ask_payload(d, ports_mod, templates_mod, resolve_ws, locate_fn, lock, stream=True)
        if not body.get('stream'):
            ans = ask_once(url, body)
            yield f'data: {json.dumps(dict(delta=ans), ensure_ascii=False)}\n\n'
            yield f'data: {json.dumps(dict(done=True, answer=ans), ensure_ascii=False)}\n\n'
            return
        with requests.post(url + 'chat/completions', allow_redirects=False, json=body, stream=True, timeout=100) as resp:
            resp.raise_for_status()
            ctype = (resp.headers.get('Content-Type') or '').lower()
            if 'text/event-stream' not in ctype:
                ans = resp.json()['choices'][0]['message']['content']
                yield f'data: {json.dumps(dict(delta=ans), ensure_ascii=False)}\n\n'
                yield f'data: {json.dumps(dict(done=True, answer=ans), ensure_ascii=False)}\n\n'
                return
            chunks = []
            for raw_line in resp.iter_lines(decode_unicode=True):
                if not raw_line or not raw_line.startswith('data:'):
                    continue
                payload = raw_line[5:].strip()
                if payload == '[DONE]':
                    break
                try:
                    obj = json.loads(payload)
                    delta = (obj.get('choices') or [{}])[0].get('delta', {}).get('content')
                    if delta:
                        chunks.append(delta)
                        yield f'data: {json.dumps(dict(delta=delta), ensure_ascii=False)}\n\n'
                except ValueError:
                    continue
            yield f'data: {json.dumps(dict(done=True, answer="".join(chunks)), ensure_ascii=False)}\n\n'
    except Exception as e:
        yield f'data: {json.dumps(dict(error=str(e)), ensure_ascii=False)}\n\n'
