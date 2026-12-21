"""CLI dispatcher for Learning Studio server launch and Agent commands."""
import json
import webbrowser
from pathlib import Path
from werkzeug.serving import make_server


def run_cli(studio_mod, argv, explicit=False):
    if len(argv) == 1:
        if not explicit:
            studio_mod.resume_folder()
        studio_mod.seed_example(studio_mod.root)
        try:
            server = make_server('127.0.0.1', studio_mod.port, studio_mod.app, threaded=True)
        except (OSError, SystemExit):
            print('无法启动，请双击 ChangePort.bat 修改阅读器端口')
            raise
        webbrowser.open(f'http://127.0.0.1:{studio_mod.port}/' + ('' if explicit else '?home'))
        server.serve_forever()
        return
    cmd = argv[1]
    if cmd == 'template':
        if not explicit:
            studio_mod.resume_folder()
        print(json.dumps(studio_mod.templates.bound(studio_mod.courses), ensure_ascii=False, indent=2))
    elif cmd == 'current':
        if not explicit:
            studio_mod.resume_folder()
        shelf = studio_mod.load_state()['shelves'].get(str(studio_mod.courses), {})
        name = shelf.get('last')
        print(json.dumps(dict(folder=str(studio_mod.courses), lesson=name, position=shelf.get('positions', {}).get(name)), ensure_ascii=False))
    elif cmd in ('task', 'done'):
        f = studio_mod.coop.taskfile(studio_mod.courses, argv[2])
        task = studio_mod.coop.load(f)
        if task['status'] == '已撤销':
            raise SystemExit('任务已撤销，请勿执行')
        doc = studio_mod.read(task['lesson'])
        if cmd == 'done':
            task['status'] = '已完成'
            studio_mod.coop.write(f, task)
        task['changed'] = doc['rev'] != task['revision']
        task['records'] = [r for r in doc['records'] if r['id'] in task['selected']]
        print(json.dumps(task, ensure_ascii=False, indent=2))
    elif cmd == 'inbox':
        print(json.dumps(list(studio_mod.inbox()), ensure_ascii=False, indent=2))
    elif cmd == 'answer':
        _, _, qid, path = argv
        n, r = next((n, r) for n, r in studio_mod.inbox() if r['id'] == qid)
        studio_mod.append(n, studio_mod.read(n)['rev'], 'A', Path(path).read_text(encoding='utf-8-sig'), r['anchor'], qid)
    else:
        print(studio_mod.files())
