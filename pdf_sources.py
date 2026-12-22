"""Per-workspace bindings for selected PDFs. Only the local CLI can add files."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from uuid import uuid4


def registry(statefile, folder):
    key = hashlib.sha256(os.path.normcase(str(folder.resolve())).encode()).hexdigest()
    return statefile.parent / 'pdf-sources' / (key + '.json')


def bindings(statefile, folder):
    file = registry(statefile, folder)
    return json.loads(file.read_text(encoding='utf8')) if file.is_file() else {}


def sources(statefile, folder):
    result = {}
    for name, entry in bindings(statefile, folder).items():
        p = Path(entry['path'])
        try:
            if p.name == name and p.suffix.lower() == '.pdf' and p.resolve(strict=True) == p and p.is_file():
                result[name] = p
        except (OSError, RuntimeError):
            continue
    return result


def metadata(statefile, folder):
    allowed = sources(statefile, folder)
    lectures = {}
    if allowed:
        for file in folder.glob('*索引.md'):
            if file.resolve() != file or not file.is_file():
                continue
            for line in file.read_text('utf-8-sig', errors='replace').splitlines():
                match = re.match(r'^\|\s*第\s*(\d+)\s*讲[^|]*\|\s*([^|]+?\.pdf)\s*\|', line, re.I)
                if match and match[2] in allowed:
                    key, name = match.groups()
                    lectures[key] = name if lectures.get(key, name) == name else None
    return dict(pdfSources=list(allowed), pdfLectures=lectures)


def register(statefile, folder, paths, index=False, pages=False):
    import fitz
    folder = folder.resolve()
    bound = bindings(statefile, folder)
    rows = ['# 资料索引', '', '页码从 PDF 第一页起算，点击页码可查看原文。', '']
    selected = {}
    for path in paths:
        p = path.resolve(strict=True)
        if p.suffix.lower() != '.pdf' or not p.is_file() or any(x in p.name for x in '[]#|'):
            raise ValueError(f'需要可用作双链的 PDF 文件名：{p}')
        if any(k.casefold() == p.name.casefold() and Path(v['path']) != p and Path(v['path']).exists() for k,v in bound.items()):
            raise ValueError(f'资料重名，请先区分文件名：{p.name}')
        with fitz.open(p) as pdf:
            if not pdf.is_pdf or pdf.needs_pass or not pdf.page_count:
                raise ValueError(f'无法读取 PDF：{p.name}')
            selected[p.name] = bound[p.name] = dict(path=str(p), pages=pdf.page_count)
            rows.extend([f'## [[{p.name}]]（{pdf.page_count} 页）', ''])
            if index or pages:
                for i, page in enumerate(pdf, 1):
                    text = page.get_text(sort=True).strip()
                    if pages:
                        print(json.dumps(dict(file=p.name, page=i, text=text), ensure_ascii=False))
                    if index:
                        label = ' '.join(text.split())[:66] or '无文字层，请查看原页'
                        for c in '\\*_[]<>$|' + chr(96):
                            label = label.replace(c, '\\'+c)
                        rows.append(f'- [[{p.name}#page={i}|第 {i} 页]]　{label}')
                rows.append('')
    folder.mkdir(parents=True, exist_ok=True)
    file = registry(statefile, folder)
    file.parent.mkdir(parents=True, exist_ok=True)
    if index:
        with (folder/'资料索引.md').open('x', encoding='utf8') as out:
            out.write('\n'.join(rows))
    tmp = file.with_suffix('.'+uuid4().hex+'.tmp')
    tmp.write_text(json.dumps(bound, ensure_ascii=False, indent=2), encoding='utf8')
    tmp.replace(file)
    return {k:v['pages'] for k,v in selected.items()}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--folder', required=True, type=Path)
    cli.add_argument('--index', action='store_true', help='创建资料索引.md，已有时拒绝覆盖')
    cli.add_argument('--pages', action='store_true', help='逐页输出 JSONL 文本供 AI 分析')
    cli.add_argument('pdf', type=Path, nargs='+')
    args = cli.parse_args()
    state = Path(os.getenv('LOCALAPPDATA', Path.home()))/'Learning Studio'/'reading.json'
    counts = register(state, args.folder, args.pdf, args.index, args.pages)
    if not args.pages:
        print(json.dumps(counts, ensure_ascii=False))
