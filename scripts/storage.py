"""Local disk usage and explicit, version-bound render scratch files."""
import argparse
import json
import os
import re
import sqlite3
import threading
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMP = '剪辑临时'
LOCK = threading.RLock()
DAYS = (0, 7, 30)
KINDS = {'.mov', '.mp4', '.mkv', '.wav', '.webm', '.png'}


def linked(p):
    return p.is_symlink() or bool(getattr(p.lstat(), 'st_file_attributes', 0) & 1024)


def usage():
    totals, seen, errors = {}, set(), []

    def walk(folder):
        for p in folder.iterdir():
            try:
                if linked(p):
                    continue
                if p.is_dir():
                    walk(p)
                elif p.is_file():
                    st = p.stat()
                    key = (st.st_dev, st.st_ino)
                    if key in seen:
                        continue
                    seen.add(key)
                    parts = p.relative_to(ROOT).parts
                    group = parts[1] if parts[0] == '工作数据' else parts[0]
                    kind = {'logs': 'logs', '中间文件归档': 'archive', '剪辑项目': 'projects',
                            '素材库': 'media', '模型': 'model', '缓存': 'library',
                            '数据库': 'library', TEMP: 'temp'}.get(group, 'other')
                    totals[kind] = totals.get(kind, 0) + st.st_size
            except OSError:
                errors.append(1)
    walk(ROOT)
    return totals, bool(errors)


def base():
    path = ROOT / TEMP
    if path.resolve() != path:
        raise ValueError('Invalid scratch directory')
    return path


def begin():
    path = base() / uuid.uuid4().hex
    path.mkdir(parents=True)
    return path


def job_path(job):
    if not re.fullmatch('[0-9a-f]{32}', job):
        raise ValueError('Invalid job')
    directory = base() / job
    if not directory.is_dir() or linked(directory):
        raise ValueError('Unknown job')
    return directory


def stamp(p):
    if not p.is_file() or p.resolve() != p or linked(p):
        raise ValueError('Expected a local file')
    st = p.stat()
    if st.st_nlink != 1:
        raise ValueError('Shared file')
    return [st.st_size, st.st_mtime_ns, st.st_ino]


def output_info(output):
    p = Path(output).absolute()
    if not p.is_relative_to(ROOT / '剪辑项目') or p.suffix.lower() not in {'.mp4', '.mov', '.mkv'}:
        raise ValueError('Keep the approved export in 剪辑项目')
    info = stamp(p)
    if not info[0]:
        raise ValueError('Empty export')
    return [str(p.relative_to(ROOT)), info]


def scratch(directory, name):
    if not name or Path(name).name != name or ':' in name or Path(name).suffix.lower() not in KINDS:
        raise ValueError('Invalid intermediate filename')
    return directory / name


def accept(job, output, names):
    directory = job_path(job)
    data = dict(output=output_info(output), accepted=time.time(),
                files={n: stamp(scratch(directory, n)) for n in names})
    if not data['files']:
        raise ValueError('List regenerable files explicitly')
    with (base() / (job + '.json')).open('x', encoding='utf8') as f:
        json.dump(data, f)


def protected():
    db = ROOT / '数据库/media.db'
    if not db.exists():
        return set()
    con = sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)
    try:
        return {Path(row[0]).absolute() for row in con.execute('SELECT path FROM files')}
    finally:
        con.close()


def candidates():
    if not base().is_dir():
        return
    records = list(base().glob('*.json'))
    if not records:
        return
    originals = protected()
    for record in records:
        try:
            job = record.stem
            directory = job_path(job)
            stamp(record)
            data = json.loads(record.read_text('utf8'))
            output = data['output']
            if output_info(ROOT / output[0]) != output:
                continue
            files = []
            for name, info in data['files'].items():
                p = scratch(directory, name)
                if not p.exists():
                    continue  # A previous cleanup may have been interrupted.
                if p in originals or stamp(p) != info:
                    break
                files.append((p, info))
            else:
                if files and 0 < data['accepted'] <= time.time():
                    yield job, data, files
        except (ValueError, OSError, KeyError, TypeError, AttributeError, IndexError):
            continue


def policy():
    try:
        days = int((base() / 'days.txt').read_text('ascii'))
        return days if days in DAYS else 0
    except (ValueError, OSError):
        return 0


def cleanup(selected=None):
    with LOCK:
        days = policy()
        if selected is None and not days:
            return 0
        freed = 0
        for job, data, files in candidates():
            if selected is None:
                if time.time() - data['accepted'] < days * 86400:
                    continue
            elif job not in selected:
                continue
            try:
                for p, info in files:
                    if stamp(p) != info:
                        raise ValueError()
                    p.unlink()
                    freed += info[0]
                (base() / (job + '.json')).unlink()
                (base() / job).rmdir()  # Only if empty
            except (OSError, ValueError):
                continue
        return freed


def manage(request=None):
    with LOCK:
        freed = 0
        if request is not None:
            if not isinstance(request, dict):
                raise ValueError()
            if set(request) == {'days'} and type(request['days']) is int and request['days'] in DAYS:
                folder = base()
                folder.mkdir(exist_ok=True)
                tmp = folder / (uuid.uuid4().hex + '.tmp')
                tmp.write_text(str(request['days']), 'ascii')
                tmp.replace(folder / 'days.txt')
            elif set(request) == {'jobs'} and isinstance(request['jobs'], list):
                freed = cleanup(request['jobs'])
            else:
                raise ValueError()
        totals, partial = usage()
        jobs = [dict(id=job, title=data['output'][0], size=sum(s[0] for _, s in files))
                for job, data, files in candidates()]
        return dict(groups=totals, partial=partial, days=policy(), jobs=jobs, freed=freed)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('begin')
    approved = commands.add_parser('accept')
    approved.add_argument('job')
    approved.add_argument('output')
    approved.add_argument('files', nargs='+')
    args = parser.parse_args()
    if args.command == 'begin':
        print(begin())
    else:
        accept(args.job, args.output, args.files)
        print('Registered')
