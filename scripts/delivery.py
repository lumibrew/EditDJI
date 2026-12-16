"""Local-only browser actions. No client-supplied paths or shell commands."""
import base64
import json
from pathlib import Path
from types import SimpleNamespace
import subprocess
import tempfile
import threading
import uuid
from catalog import ROOT

busy = threading.Lock()


def handoff(data):
    rows = data['clips']
    if not isinstance(rows, list) or not rows or not isinstance(data['brief'], str):
        raise ValueError('请先选择素材')
    folder = ROOT/'剪辑项目'/'待剪清单'
    folder.mkdir(exist_ok=True, parents=True)
    file = folder/f'EditDJI-{uuid.uuid4().hex[:12]}.json'
    with file.open('x', encoding='utf8') as out:
        payload = dict(version=1, brief=data['brief'], clips=rows)
        for field, allowed in [('scope', ('auto','results','stars')), ('task', ('plan','first-cut')), ('language', ('en','zh'))]:
            if data.get(field) in allowed:
                payload[field] = data[field]
        json.dump(payload, out, ensure_ascii=False, indent=2)
    return {'file':file.relative_to(ROOT).as_posix()}


def export(data):
    from live import render, resolve, LOOKS, STYLES
    from PIL import Image
    import io
    rows = data['clips']
    if len(rows) not in (1, 3) or len({r['id'] for r in rows}) != len(rows):
        raise ValueError('请选一条素材，或三条不同的横屏素材')
    if data['look'] not in (*LOOKS, *STYLES):
        raise ValueError('请选择调色预设')
    args = SimpleNamespace(look=data['look'], sticker=None,
                           assume_709=data.get('sdr') is True,
                           watermarks=ROOT/'assets/watermarks/white' if data.get('mark') is True else None)
    if not busy.acquire(blocking=False):
        raise ValueError('已有一条 Live 正在导出，请稍后再试')
    try:
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)/'live.mp4'
            if data.get('png'):
                with Image.open(io.BytesIO(base64.b64decode(data['png'], validate=True)), formats=['PNG']) as pic:
                    if max(pic.size) > 4096:
                        raise ValueError('贴纸长边不能超过 4096 像素')
                    args.sticker = Path(folder)/'sticker.png'
                    pic.convert('RGBA').save(args.sticker)
            render(list(resolve(rows,args)), args, dest)
            if data.get('jpg') is True:
                return subprocess.check_output(['ffmpeg','-v','error','-ss','1.5','-i',str(dest),
                        '-frames:v','1','-q:v','1','-f','image2pipe','-vcodec','mjpeg','-']), 'image/jpeg'
            return dest.read_bytes(), 'video/mp4'
    finally:
        busy.release()
