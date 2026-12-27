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


def companion_note_name(pdf_name):
    stem = Path(pdf_name).stem.strip()
    if not stem or stem in ('.', '..') or any(x in stem for x in '/\\:*?"<>|'):
        raise ValueError(f'无法生成伴生笔记文件名：{pdf_name}')
    return f'pdf-notes/{stem}.md'


def metadata(statefile, folder):
    bound = bindings(statefile, folder)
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
    meta = {
        name: dict(pages=int(bound.get(name, {}).get('pages', 0)), note=companion_note_name(name))
        for name in allowed
    }
    return dict(pdfSources=list(allowed), pdfLectures=lectures, pdfMeta=meta)


def ensure_note(statefile, folder, pdf_name, create=False):
    folder = folder.resolve()
    allowed = sources(statefile, folder)
    if pdf_name not in allowed:
        raise ValueError(f'PDF 未登记到当前课程：{pdf_name}')
    rel = companion_note_name(pdf_name)
    note_dir = folder / 'pdf-notes'
    target = folder / rel
    if note_dir.exists() and note_dir.resolve() != note_dir:
        raise ValueError('pdf-notes 目录不能是符号链接')
    resolved = target.resolve(strict=False)
    if not resolved.is_relative_to(folder):
        raise ValueError('伴生笔记路径越界')
    if target.is_file():
        if target.resolve() != target:
            raise ValueError('伴生笔记不能是符号链接')
        return rel, True
    if not create:
        return rel, False
    note_dir.mkdir(exist_ok=True)
    if note_dir.resolve() != note_dir:
        raise ValueError('pdf-notes 目录不能是符号链接')
    pages = int(bindings(statefile, folder).get(pdf_name, {}).get('pages', 0))
    stem = Path(pdf_name).stem
    content = (
        f'# {stem} · PDF 精读笔记\n\n'
        f'- 原文来源：[[{pdf_name}#page=1|{pdf_name}]]\n'
        f'- 总页数：{pages} 页\n\n'
        f'> 本文件为内置 PDF 阅读器的独立伴生笔记文件，所有在 PDF 中划词与框选截图产生的提问、回答与笔记均保存在文末记录区。\n'
    )
    tmp = target.with_suffix('.' + uuid4().hex + '.tmp')
    try:
        tmp.write_text(content, encoding='utf8')
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)
    return rel, True


def save_uploaded_pdf(statefile, folder, filename, raw_bytes):
    if not raw_bytes or len(raw_bytes) > 100 * 1024 ** 2:
        raise ValueError('PDF 文件为空或超过 100 MiB 上限')
    clean = Path(filename or '').name.strip()
    if (
        not clean
        or clean.lower().endswith('.pdf') is False
        or any(x in clean for x in '[]#|<>:"/\\?*\x00')
    ):
        raise ValueError(f'PDF 文件名包含不支持字符或后缀无效：{filename}')
    folder = folder.resolve()
    pdf_dir = folder / 'pdfs'
    pdf_dir.mkdir(exist_ok=True)
    if pdf_dir.resolve() != pdf_dir:
        raise ValueError('pdfs 目录不能是符号链接')
    target = pdf_dir / clean
    if target.exists():
        if target.resolve() != target or not target.is_file():
            raise ValueError('目标 PDF 路径不可用')
        if hashlib.sha256(target.read_bytes()).hexdigest() != hashlib.sha256(raw_bytes).hexdigest():
            raise ValueError(f'课程 pdfs 目录已存在不同内容的同名文件：{clean}')
    else:
        tmp = target.with_suffix('.' + uuid4().hex + '.tmp')
        try:
            tmp.write_bytes(raw_bytes)
            tmp.replace(target)
        finally:
            tmp.unlink(missing_ok=True)
    return register(statefile, folder, [target])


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
