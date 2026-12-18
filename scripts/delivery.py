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
preview_lock = threading.Lock()


def narration(value):
    if not isinstance(value, dict) or value.get('mode') not in ('auto','polish','verbatim','off'):
        raise ValueError('Invalid narration mode')
    mode = value['mode']
    original = value.get('original', '')
    if not isinstance(original, str):
        raise ValueError('Invalid narration text')
    if mode in ('polish','verbatim'):
        return dict(mode=mode, original=original) if original.strip() else dict(mode='auto')
    return dict(mode=mode)


def handoff(data):
    rows = data['clips']
    if not isinstance(rows, list) or not rows or not isinstance(data['brief'], str):
        raise ValueError('请先选择素材')
    note = narration(data['narration']) if 'narration' in data else None
    output=data.get('output')
    if output is not None:
        if not isinstance(output,dict) or output.get('kind') not in ('video','live','triptych'):
            raise ValueError('Invalid output')
        seconds=output.get('seconds')
        if type(seconds) is not int or seconds<1:
            raise ValueError('Invalid duration')
        output=dict(kind=output['kind'],seconds=seconds)
        if output['kind']!='video':
            count=data['output'].get('count')
            capacity=len({r['id'] for r in rows})//(3 if output['kind']=='triptych' else 1)
            if type(count) is not int or not 1<=count<=capacity or seconds!=3:
                raise ValueError('Invalid Live count')
            output['count']=count
    live = data.get('live')
    if live is not None:
        from live import LOOKS, STYLES
        if (not isinstance(live,dict) or (not output and len(rows) not in (1,3))
                or live.get('look') not in (*LOOKS,*STYLES)
                or live.get('steady') not in ('auto','on','off')
                or any(type(live.get(k)) is not bool for k in ('skin','mark','sdr'))):
            raise ValueError('Invalid Live settings')
        live={k:live[k] for k in ('look','steady','mark','sdr','skin')}
    folder = ROOT/'剪辑项目'/'待剪清单'
    folder.mkdir(exist_ok=True, parents=True)
    file = folder/f'EditDJI-{uuid.uuid4().hex[:12]}.json'
    with file.open('x', encoding='utf8') as out:
        payload = dict(version=1, brief=data['brief'], clips=rows)
        if output:
            payload['output']=output
        if live is not None:
            payload['live'] = live
        if note:
            payload["narration"] = note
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
    args.preview = data.get('preview') is True
    args.steady = data.get('steady','off')
    if args.steady not in ('off','auto','on'):
        raise ValueError('Invalid stabilization mode')
    lock = preview_lock if args.preview else busy
    if not lock.acquire(blocking=False):
        raise ValueError('已有一条 Live 正在导出，请稍后再试')
    try:
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder)/('middle.jpg' if args.preview else 'live.mp4')
            if data.get('png'):
                with Image.open(io.BytesIO(base64.b64decode(data['png'], validate=True)), formats=['PNG']) as pic:
                    if max(pic.size) > 4096:
                        raise ValueError('贴纸长边不能超过 4096 像素')
                    args.sticker = Path(folder)/'sticker.png'
                    pic.convert('RGBA').save(args.sticker)
            render(list(resolve(rows,args)), args, dest)
            if args.preview:
                return dest.read_bytes(),'image/jpeg'
            if data.get('jpg') is True:
                return subprocess.check_output(['ffmpeg','-v','error','-ss','1.5','-i',str(dest),
                        '-frames:v','1','-q:v','1','-f','image2pipe','-vcodec','mjpeg','-']), 'image/jpeg'
            return dest.read_bytes(), 'video/mp4'
    finally:
        lock.release()
