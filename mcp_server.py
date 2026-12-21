"""Lightweight stdio JSON-RPC 2.0 MCP Server wrapping Learning Studio operations."""
import json
import sys
from pathlib import Path
import studio

SERVER_INFO = {'name': 'learning-studio', 'version': '1.0.0'}
PROTOCOL_VERSION = '2024-11-05'

TOOLS = [
    {
        'name': 'learning_current',
        'description': 'Get the currently active or last opened Learning Studio course folder, lesson, and reading position.',
        'inputSchema': {'type': 'object', 'properties': {}, 'additionalProperties': False},
    },
    {
        'name': 'learning_list_lessons',
        'description': 'List all Markdown lessons and unanswered/pending question counts in a confirmed course folder.',
        'inputSchema': {
            'type': 'object',
            'properties': {'folder': {'type': 'string', 'description': 'Absolute path to the course folder.'}},
            'required': ['folder'],
            'additionalProperties': False,
        },
    },
    {
        'name': 'learning_read_lesson',
        'description': 'Read a Markdown lesson body, revision hash, Q&A records, and understood progress from a course folder.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'folder': {'type': 'string', 'description': 'Absolute path to the course folder.'},
                'lesson': {'type': 'string', 'description': 'Relative Markdown lesson filename inside folder.'},
            },
            'required': ['folder', 'lesson'],
            'additionalProperties': False,
        },
    },
    {
        'name': 'learning_inbox',
        'description': 'List all unanswered learner questions in a course folder.',
        'inputSchema': {
            'type': 'object',
            'properties': {'folder': {'type': 'string', 'description': 'Absolute path to the course folder.'}},
            'required': ['folder'],
            'additionalProperties': False,
        },
    },
    {
        'name': 'learning_template',
        'description': 'Read the bound teaching template snapshot (.learning-template.json) for a course folder.',
        'inputSchema': {
            'type': 'object',
            'properties': {'folder': {'type': 'string', 'description': 'Absolute path to the course folder.'}},
            'required': ['folder'],
            'additionalProperties': False,
        },
    },
    {
        'name': 'learning_task',
        'description': 'Read a pending Agent Collaboration task by task_id, including selected records, instructions, and template snapshot.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'folder': {'type': 'string', 'description': 'Absolute path to the course folder.'},
                'task_id': {'type': 'string', 'description': 'Task ID in LS-xxxxxxxxxxxxxxxx format.'},
            },
            'required': ['folder', 'task_id'],
            'additionalProperties': False,
        },
    },
    {
        'name': 'learning_answer',
        'description': 'Append an AI answer record to an unanswered learner question without modifying learner text.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'folder': {'type': 'string', 'description': 'Absolute path to the course folder.'},
                'question_id': {'type': 'string', 'description': '12-character question record ID from inbox or task.'},
                'answer': {'type': 'string', 'description': 'UTF-8 Markdown answer text.'},
            },
            'required': ['folder', 'question_id', 'answer'],
            'additionalProperties': False,
        },
    },
    {
        'name': 'learning_done',
        'description': 'Mark an Agent Collaboration task as completed after verifying all requested actions.',
        'inputSchema': {
            'type': 'object',
            'properties': {
                'folder': {'type': 'string', 'description': 'Absolute path to the course folder.'},
                'task_id': {'type': 'string', 'description': 'Task ID in LS-xxxxxxxxxxxxxxxx format.'},
            },
            'required': ['folder', 'task_id'],
            'additionalProperties': False,
        },
    },
]


def _inbox_for(ws):
    rows_out = []
    for name in studio.files(ws):
        rows = studio.read(name, ws)['records']
        for r in rows:
            if r['kind'] == 'Q' and not any(a['parent'] == r['id'] and a['kind'] == 'A' for a in rows):
                rows_out.append({'lesson': name, 'record': r})
    return rows_out


def dispatch_tool(name, args):
    args = args or {}
    if name == 'learning_current':
        studio.resume_folder()
        shelf = studio.load_state()['shelves'].get(str(studio.courses), {})
        lesson = shelf.get('last')
        return {
            'folder': str(studio.courses),
            'lesson': lesson,
            'position': shelf.get('positions', {}).get(lesson),
        }
    ws = studio.validate_folder(args['folder'])
    if name == 'learning_list_lessons':
        return {'folder': str(ws), 'files': studio.files(ws), 'badges': studio.lesson_badges(ws)}
    if name == 'learning_read_lesson':
        doc = studio.read(args['lesson'], ws)
        doc['understood'] = studio.load_progress(ws)['understood'].get(args['lesson'], [])
        return doc
    if name == 'learning_inbox':
        return {'folder': str(ws), 'items': _inbox_for(ws)}
    if name == 'learning_template':
        return {'folder': str(ws), 'template': studio.templates.bound(ws)}
    if name in ('learning_task', 'learning_done'):
        f = studio.coop.taskfile(ws, args['task_id'])
        task = studio.coop.load(f)
        if task['status'] == '已撤销':
            raise ValueError('任务已撤销，请勿执行')
        doc = studio.read(task['lesson'], ws)
        if name == 'learning_done':
            task['status'] = '已完成'
            studio.coop.write(f, task)
        task['changed'] = doc['rev'] != task['revision']
        task['records'] = [r for r in doc['records'] if r['id'] in task['selected']]
        return task
    if name == 'learning_answer':
        qid = args['question_id']
        answer = args['answer']
        match = next((x for x in _inbox_for(ws) if x['record']['id'] == qid), None)
        if not match:
            raise ValueError(f'未找到待答问题编号：{qid}')
        lesson = match['lesson']
        rev = studio.read(lesson, ws)['rev']
        new_id = studio.append(lesson, rev, 'A', answer, match['record']['anchor'], qid, folder=ws)
        return {'ok': True, 'lesson': lesson, 'question_id': qid, 'answer_id': new_id}
    raise ValueError(f'Unknown tool: {name}')


def handle_message(msg):
    method = msg.get('method')
    req_id = msg.get('id')
    if method == 'notifications/initialized':
        return None
    if method == 'ping':
        return {'jsonrpc': '2.0', 'id': req_id, 'result': {}}
    if method == 'initialize':
        return {
            'jsonrpc': '2.0',
            'id': req_id,
            'result': {
                'protocolVersion': PROTOCOL_VERSION,
                'capabilities': {'tools': {}},
                'serverInfo': SERVER_INFO,
            },
        }
    if method == 'tools/list':
        return {'jsonrpc': '2.0', 'id': req_id, 'result': {'tools': TOOLS}}
    if method == 'tools/call':
        params = msg.get('params') or {}
        try:
            res = dispatch_tool(params.get('name'), params.get('arguments') or {})
            return {
                'jsonrpc': '2.0',
                'id': req_id,
                'result': {
                    'content': [{'type': 'text', 'text': json.dumps(res, ensure_ascii=False, indent=2)}],
                    'isError': False,
                },
            }
        except Exception as exc:
            return {
                'jsonrpc': '2.0',
                'id': req_id,
                'result': {
                    'content': [{'type': 'text', 'text': str(exc)}],
                    'isError': True,
                },
            }
    if req_id is not None:
        return {'jsonrpc': '2.0', 'id': req_id, 'error': {'code': -32601, 'message': f'Method not found: {method}'}}
    return None


def _read_message(stream):
    while True:
        line = stream.readline()
        if not line:
            return None, None
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith(b'{'):
            return json.loads(stripped.decode('utf8')), 'jsonl'
        headers = {}
        while stripped:
            if b':' in stripped:
                k, v = stripped.split(b':', 1)
                headers[k.strip().lower()] = v.strip().decode('ascii', errors='ignore')
            line = stream.readline()
            if not line:
                return None, None
            stripped = line.strip()
        length = int(headers.get(b'content-length', '0'))
        if length <= 0:
            continue
        body = stream.read(length)
        return json.loads(body.decode('utf8')), 'lsp'


def _write_message(stream, obj, framing):
    raw = json.dumps(obj, ensure_ascii=False).encode('utf8')
    if framing == 'lsp':
        stream.write(f'Content-Length: {len(raw)}\r\n\r\n'.encode('ascii') + raw)
    else:
        stream.write(raw + b'\n')
    stream.flush()


def main():
    inp = sys.stdin.buffer
    out = sys.stdout.buffer
    while True:
        msg, framing = _read_message(inp)
        if msg is None:
            break
        resp = handle_message(msg)
        if resp is not None:
            _write_message(out, resp, framing)


if __name__ == '__main__':
    main()
