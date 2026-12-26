"""Review only selected source ranges. No network calls or transcript storage."""
import argparse
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys

import numpy as np
from catalog import ROOT, connect


MODEL = ROOT/'模型'/'Sound'
MODES = ('smart','original','mute')


def mode(data):
    if data.get('output',{}).get('kind')=='triptych' or (data.get('live') or {}).get('mute'):
        return 'mute'
    value = data.get('sound','original')
    if value not in MODES:
        raise ValueError('Unknown sound mode')
    return value


@lru_cache(maxsize=1)
def recognizer():
    # Optional local runtime. Keep the application environment independent.
    expected={'model.int8.onnx':'32e5f17cc9a77d480f8d94bda97b7cc7a40965b6651b35385813f561a74129c8',
              'tokens.txt':'6fed8c6c248516f38e7faa19404b57413e8ce259f1cbc1fa4aebc86eac32fdfd'}
    for name,digest in expected.items():
        file=MODEL/name
        if not file.is_file():
            return None
        with file.open('rb') as stream:
            if hashlib.file_digest(stream,'sha256').hexdigest()!=digest:
                return None
    private = MODEL/f'py{sys.version_info.major}{sys.version_info.minor}'
    if private.is_dir():
        sys.path.insert(0,str(private))
    try:
        import sherpa_onnx
        return sherpa_onnx.OfflineRecognizer.from_zipformer_ctc(
            model=str(MODEL/'model.int8.onnx'),tokens=str(MODEL/'tokens.txt'),
            num_threads=2,provider='cpu')
    except (ImportError,RuntimeError,OSError,AttributeError,ValueError) as exc:
        print('Local speech model unavailable:',type(exc).__name__,file=sys.stderr)
        return None
    finally:
        if sys.path[0]==str(private):
            sys.path.pop(0)


def announcement(text):
    # Only recognizable public-address phrases. A voice or a single noun is insufficient.
    words = re.sub(r'[\W_]+','',text.casefold())
    return bool(re.search(
        r'(?:各位|尊敬的|亲爱的)(?:广大)?(?:游客|旅客|乘客|观众|遊客|旅客朋友)'
        r'|景区(?:广播|提醒|提示|即将关闭)|请勿(?:翻越|攀爬|跨越|靠近|拥挤|倚靠)'
        r'|请(?:您)?(?:有序排队|排队检票|保管好随身|看管好随身|出示您的门票)'
        r'|attentionplease|dearpassengers|お客様にお知らせ',words))


def classify(samples, engine):
    if not len(samples) or np.max(np.abs(samples))<.0002:
        return 'quiet'
    # Assess rumble independently of speech. Never classify speech by energy alone.
    frames = samples[:len(samples)//1024*1024].reshape(-1,1024)
    if not len(frames):
        return 'keep'
    power = abs(np.fft.rfft(frames*np.hanning(1024)))**2
    rumble = np.mean(power[:,1:6].sum(1)>.64*power[:,1:].sum(1))>.48
    if engine is not None and len(samples)>=8000 and power[:,8:240].mean()>.00001:
        stream=engine.create_stream()
        stream.accept_waveform(16000,samples)
        engine.decode_stream(stream)
        if announcement(stream.result.text):
            return 'announcement'
    return 'rumble' if rumble else 'keep'


def inspect(path,start,duration):
    if not math.isfinite(start) or start<0 or not 0<duration<=120:
        raise ValueError('Specify up to 120 seconds of selected audio')
    track=subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0',
        '-show_entries','stream=index','-of','csv=p=0',str(path)])
    if not track.strip():
        return dict(status='no-audio',events=[],filter='anull')
    raw=subprocess.check_output(['ffmpeg','-v','error','-nostdin','-ss',str(start),'-i',str(path),
        '-t',str(duration),'-map','0:a:0','-ac','1','-ar','16000','-f','f32le','pipe:1'])
    samples=np.frombuffer(raw,dtype='<f4')
    engine=recognizer()
    events=[]
    filters=[]
    for i in range(0,len(samples),48000):
        block=samples[i:i+48000]
        kind=classify(block,engine)
        a,b=i/16000,min(duration,(i+len(block))/16000)
        events.append(dict(start=a,end=b,action=kind))
        if kind=='announcement':
            # Soften the whole contaminated window, with short ramps at internal edges.
            left='1' if not a else f'clip((t-{a-.08:.4f})/0.08,0,1)'
            right='1' if b>=duration-.01 else f'clip(({b+.08:.4f}-t)/0.08,0,1)'
            filters.append(f"volume='1-0.94*{left}*{right}':eval=frame")
        elif kind=='rumble':
            filters.append(f"highpass=f=85:enable='gte(t,{a})*lt(t,{b})'")
    return dict(status='local-asr' if engine else 'acoustic-only',events=events,
                filter=','.join(filters) or 'anull')


def selected(data,index,start,duration):
    if not 1<=index<=len(data['clips']):
        raise ValueError('Invalid selection')
    row=data['clips'][index-1]
    if any(row.get(k) for k in ('excluded','offline','skip')):
        raise ValueError('Unavailable clip')
    if row.get('manual') and (start!=row['start'] or abs(start+duration-row['stop'])>1e-6):
        raise ValueError('Preserve locked range')
    from server import library
    items=library(ids={row['id']})['items']
    if not items or items[0]['skip'] or start+duration>items[0]['duration']+1e-6:
        raise ValueError('Invalid source range')
    db=connect()
    try:
        for filename,size,mtime in db.execute('SELECT path,size,mtime FROM files WHERE id=?',(row['id'],)):
            p=Path(filename)
            if p.is_file() and p.stat().st_size==size and p.stat().st_mtime_ns==mtime:
                return p
    finally:
        db.close()
    raise ValueError('Offline or changed source')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('manifest',type=Path)
    ap.add_argument('row',type=int)
    ap.add_argument('start',type=float)
    ap.add_argument('duration',type=float)
    ap.add_argument('--wav',type=Path,help='New local WAV for a selected timeline shot')
    args=ap.parse_args()
    data=json.loads(args.manifest.read_text(encoding='utf-8-sig'))
    if data.get('task')!='first-cut' or not math.isfinite(args.start) or args.start<0 or not 0<args.duration<=120:
        ap.error('Use an approved first-cut range of up to 120 seconds')
    sound=mode(data)
    if sound=='mute':
        print('{"status":"mute"}')
        return
    path=selected(data,args.row,args.start,args.duration)
    info=inspect(path,args.start,args.duration) if sound=='smart' else dict(status='original',filter='anull')
    print(json.dumps(info))
    if args.wav and info['status']!='no-audio':
        if args.wav.suffix.lower()!='.wav':
            ap.error('Use a new WAV path')
        subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-ss',str(args.start),'-i',str(path),
            '-t',str(args.duration),'-map','0:a:0','-af',info['filter'],'-ar','48000',
            '-map_metadata','-1','-c:a','pcm_s16le',str(args.wav)],check=True)


if __name__=='__main__':
    main()
