"""Inspect the Git index, including force-added and renamed files."""
import re
import subprocess
import sys

def git(*args):
    return subprocess.check_output(['git', *args])

def private(path):
    parts = path.casefold().split('/')
    return (set(parts) & {'courses', '.learning-history', '.learning-tasks', 'exports'}
            or parts[-1] in {'reading.json', 'lesson.snapshot', 'returned.pdf', 'review.json', '.env', '.learning-progress.json'}
            or parts[-1].startswith('.env.')
            or re.fullmatch(r'[0-9a-f]{32}\.(png|jpe?g|webp)', parts[-1]))

def main():
    scan = subprocess.run(
        ['git', 'grep', '--cached', '-IlzE',
         '^[[:space:]]*<!--[[:space:]]*(Learning Studio records|LS:)'],
        stdout=subprocess.PIPE)
    if scan.returncode not in (0, 1):
        return scan.returncode
    records = set(scan.stdout.split(b'\0'))
    blocked = False
    for raw in git('ls-files', '--cached', '-z').split(b'\0'):
        if not raw:
            continue
        path = raw.decode('utf8')
        if private(path) or raw in records:
            print('拒绝提交，发现私人文件或学习记录', repr(path), file=sys.stderr)
            blocked = True
    return int(blocked)

if __name__ == '__main__':
    sys.exit(main())
