"""Resolve the exact files included in the release by content, independent of local names."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = json.loads((ROOT/'scripts/assets.json').read_text(encoding='utf8'))
STYLES = {Path(key).stem: key for key in ASSETS if key.startswith('assets/luts/looks/')}


def digest(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def locate(key):
    path = ROOT/key
    if path.is_file() and digest(path) == ASSETS[key]:
        return path
    if key in STYLES.values():
        for local in path.parent.glob('*.cube'):
            if local.is_file() and digest(local) == ASSETS[key]:
                return local
    raise FileNotFoundError('文件缺失或校验失败 ' + key)
