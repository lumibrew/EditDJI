"""Build a portable, offline storyboard from an authorized shot list."""
import argparse
import hashlib
import io
import json
import math
import re
import shutil
import subprocess
import time
from contextlib import closing, nullcontext
from fractions import Fraction
from pathlib import Path

from PIL import Image
import catalog
import frames
from bundle import ASSETS, STYLES, locate
from delivery import narration


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def number(value, low=0, high=1e8):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f'Invalid number or range: {value}')
    return value


def label(value):
    if not isinstance(value, str) or re.search(r'(?i)(?:[a-z]:[\\/]|\\\\|(?:^|\s)/\w+/|https?://)', value):
        raise ValueError('Use display text without paths or URLs')
    return value


def interval(item, seen):
    uid = item['id']
    if not re.fullmatch(r'[\w-]{1,48}', uid) or uid in seen:
        raise ValueError('Invalid or duplicate ID')
    seen.add(uid)
    start, end = number(item['start']), number(item['end'])
    if start >= end:
        raise ValueError(uid + ': empty interval')
    return dict(id=uid, start=start, end=end)


def prepare(script, manifest, approved=None):
    fps = number(script['fps'], 1, 240)
    w, h = script['size']
    if any(type(x) is not int or not 16 <= x <= 16384 for x in (w,h)):
        raise ValueError('Invalid target size')
    ratio = Fraction(w,h)
    board = dict(version=1, project=label(script['project']), revision=label(script['revision']),
                 fps=fps, size=[w,h], aspect=f'{ratio.numerator}:{ratio.denominator}',
                 burned=manifest is None, shots=[], cues=[])
    allowed = {}
    note = {'mode':'auto'}
    if manifest is not None:
        if manifest.get('version',1) != 1:
            raise ValueError('Expected a v1 handoff')
        note = narration(manifest.get('narration', {'mode':'auto'}))
        for row in manifest['clips']:
            if row['id'] in allowed:
                raise ValueError('Ambiguous clip ranges')
            allowed[row['id']] = row
    seen = set()
    cursor = 0
    for item in script['shots']:
        shot = interval(item, seen)
        start, end = shot['start'], shot['end']
        length = end-start
        if abs(start-cursor)>1e-6 or length*fps < .99999 or any(
                abs(t*fps-round(t*fps))>.001 for t in (start,end)):
            raise ValueError('Use contiguous, frame-aligned cuts without overlaps')
        cursor = end
        for key in ('purpose','motion','design','audio','transition','question'):
            shot[key] = label(item.get(key,''))
        if shot['design'] and not item.get('overlay') and manifest is not None:
            shot['design']='拟添加 · '+shot['design']
        key = number(item['key'], start, end)
        if key >= end:
            raise ValueError('Key outside shot')
        shot.update(key=key, edges=bool(item.get('edges')), manual=False)
        if manifest is None:
            shot.update(sourceIn=start, sourceOut=end, name='成片', looks=[])
        else:
            uid = item['clipId']
            row = allowed.get(uid)
            if not row or row.get('skip') or row.get('excluded') or row.get('offline'):
                raise ValueError(shot['id']+': clip outside selection')
            a, b = number(item['sourceIn']), number(item['sourceOut'])
            if abs(b-a-length)>1e-6 or item.get('speed',1)!=1 or item.get('freeze'):
                raise ValueError('Only straight cuts at 1× are supported')
            if row.get('manual') and (a!=number(row['start']) or b!=number(row['stop'])):
                raise ValueError('Keep manual ranges fixed')
            looks = item.get('looks',script.get('looks',[]))
            if not isinstance(looks,list) or len(looks)>2 or len(set(looks))!=len(looks) or any(
                    look not in STYLES for look in looks):
                raise ValueError('Choose up to two distinct bundled looks')
            shot.update(clipId=uid, sourceIn=a, sourceOut=b, manual=bool(row.get('manual')),
                        looks=looks, profile=item.get('profile',''))
            if shot['profile'] not in ('','709','graded'):
                raise ValueError('Unknown profile')
        board['shots'].append(shot)
    if not cursor:
        raise ValueError('No shots')
    board['duration']=cursor
    for item in script.get('cues',[]):
        kind = item.get('kind','story')
        if kind not in ('story','title','place','dialogue'):
            raise ValueError('Unknown cue type')
        if note['mode']=='off' and kind=='story':
            continue
        cue = interval(item, seen)
        if cue['end']>cursor:
            raise ValueError('Caption beyond film')
        cue.update(text=label(item['text']), kind=kind, x=number(item.get('x',w/2),0,w),
                   y=number(item.get('y',h*.86),0,h), size=number(item.get('size',min(w,h)*.045),1,h))
        board['cues'].append(cue)
    def wording(data):
        return {c['id']:c['text'] for c in data['cues'] if c.get('kind','story')=='story'}

    if approved is not None and wording(approved)!=wording(board):
        raise ValueError('Approved cue IDs and wording must be preserved')
    if note['mode']=='verbatim':
        text=''.join(c['text'] for c in sorted(board['cues'],key=lambda c:c['start']) if c['kind']=='story')
        if text.replace('\n','')!=note['original'].replace('\n',''):
            raise ValueError('Verbatim captions must reproduce the original text')
    return board


def library_source(db, uid):
    if db.execute('SELECT 1 FROM notes WHERE id=? AND skip=1',(uid,)).fetchone():
        raise ValueError('素材已排除')
    for path, in db.execute('SELECT path FROM files WHERE id=?',(uid,)):
        p = Path(path)
        if p.is_file():
            size, stamp, data = db.execute('SELECT size,mtime,info FROM files WHERE path=?',(path,)).fetchone()
            st = p.stat()
            if (size, stamp)==(st.st_size, st.st_mtime_ns):
                return p, json.loads(data)
    raise ValueError('原片离线或已变更，请重新入库')


def video(path):
    stream = json.loads(catalog.run('ffprobe','-v','error','-select_streams','V:0',
        '-show_streams','-of','json',str(path)))['streams'][0]
    rate = Fraction(stream['avg_frame_rate'])
    if rate<=0 or abs(float(rate-Fraction(stream['r_frame_rate'])))>.005:
        raise ValueError('帧率不固定，请先核实时间映射')
    w,h = stream['width'],stream['height']
    if any(int(s.get('rotation',0))%180 for s in stream.get('side_data_list',[])):
        w,h=h,w
    return float(rate), float(stream['duration']), w,h,stream.get('color_transfer')


def baseline(info, profile, transfer):
    if info is None:
        return '现有成片色','',False
    if profile=='graded':
        return '已调色底图','',False
    mode = re.sub(r'[- .]','',info['mode'].lower())
    if 'log' in mode:
        lut = frames.lut(info)
        if lut and mode=='dlogm':
            name=lut.relative_to(catalog.ROOT).as_posix()
            return '技术还原 · '+lut.stem, ",format=gbrp16le,lut3d=file='"+name+"'",True
        if lut and lut.relative_to(catalog.ROOT).as_posix() in ASSETS:
            name=lut.relative_to(catalog.ROOT).as_posix()
            locate(name)
            return '技术还原 · '+lut.stem, ",format=gbrp16le,lut3d=file='"+name+"'",True
        return '未还原 · 缺匹配 LUT','',False
    if 'hlg' in mode or transfer in ('arib-std-b67','smpte2084'):
        return 'HDR 未映射 · 仅供构图','',False
    if mode in ('normal','standard','rec709','bt709','709','普通') or profile=='709':
        return '原色 · Rec.709','',True
    return '色彩模式待核实','',False


def fingerprint(*parts):
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:32]


class Gallery:
    def __init__(self, out, reuse):
        self.out, self.reuse = out, reuse
        self.decoded = 0
        (out/'frames').mkdir(parents=True)

    def cached(self, name, produce):
        target = self.out/name
        if not target.exists():
            if self.reuse and (self.reuse/name).is_file():
                shutil.copyfile(self.reuse/name,target)
            else:
                produce(target)
        return name

    def still(self, path, identity, at, size, correction, looks):
        w,h=size
        token=fingerprint('v1',identity,at,size,correction)
        if correction:
            token=fingerprint(token,[digest for name,digest in ASSETS.items() if name in correction])
        def extract(target):
            vf=f'scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1'+correction
            data=subprocess.check_output(['ffmpeg','-v','error','-ss',f'{max(0,at-.00001):.9f}','-i',str(path),
                '-map','0:V:0','-frames:v','1','-vf',vf,'-f','image2pipe','-c:v','png','-'],
                cwd=catalog.ROOT,stderr=subprocess.PIPE,timeout=90)
            with Image.open(io.BytesIO(data)) as im:
                im.convert('RGB').save(target,quality=95,subsampling=0)
            self.decoded+=1
        base=self.cached('frames/'+token+'.jpg',extract)
        result={'base':base}
        for slot,look in zip(('lookA','lookB'),looks):
            name=STYLES[look]
            def grade(target):
                lut=locate(name).relative_to(catalog.ROOT).as_posix()
                if re.search(r"[^a-zA-Z0-9_./ -]",lut):
                    raise ValueError('LUT 文件名不可用')
                data=subprocess.check_output(['ffmpeg','-v','error','-i',str(self.out/base),
                    '-vf',f"format=gbrp,lut3d=file='{lut}'",'-frames:v','1','-f','image2pipe',
                    '-c:v','png','-'],cwd=catalog.ROOT,stderr=subprocess.PIPE,timeout=60)
                with Image.open(self.out/base) as src, Image.open(io.BytesIO(data)) as im:
                    Image.blend(src,im.convert('RGB'),.3).save(target,quality=95,subsampling=0)
            result[slot]=self.cached('frames/'+fingerprint(token,ASSETS[name],.3)+'.jpg',grade)
        return result

    def thumb(self, name):
        def resize(target):
            with Image.open(self.out/name) as im:
                im.thumbnail((320,320))
                im.save(target,quality=85)
        return self.cached(name.replace('.jpg','-sm.jpg'),resize)


def generate(script, out, manifest=None, master=None, reuse=None, approved=None):
    if (manifest is None)==(master is None):
        raise ValueError('Choose a manifest or a finished master')
    board=prepare(script,manifest,approved)
    if out.exists():
        raise FileExistsError('Choose a new version folder')
    gallery=Gallery(out,reuse)
    fps=board['fps']
    w,h=board['size']
    sources={}
    with (closing(catalog.connect()) if master is None else nullcontext()) as db:
        for shot,item in zip(board['shots'],script['shots']):
            uid=shot.get('clipId')
            try:
                if uid not in sources:
                    path,info=(master.resolve(),None) if master else library_source(db,uid)
                    st=path.stat()
                    sources[uid]=(path,info,(uid,st.st_size,st.st_mtime_ns,fingerprint(str(path))),video(path))
                path,info,identity,(rate,duration,sw,sh,transfer)=sources[uid]
                shot['name']=path.name
                a,b=shot['sourceIn'],shot['sourceOut']
                if master and abs(rate-fps)>.005:
                    raise ValueError('成片帧率与脚本不符')
                if b>duration+1e-5:
                    raise ValueError('素材出点越界')
                note,correction,can_grade=baseline(info,shot.get('profile'),transfer)
                shot['color']=note
                if not can_grade:
                    shot['looks']=[]
                scale=min(1,1920/max(w,h),sw/w,sh/h)
                size=[max(2,round(v*scale/2)*2) for v in (w,h)]
                shot['resolution']=' × '.join(map(str,size))+(' · 低清' if max(size)<min(1920,max(w,h))-1 else '')
                first=math.ceil(a*rate-1e-6)
                last=math.ceil(b*rate-1e-6)-1
                if first>last:
                    raise ValueError('区间内没有完整采样点')
                roles={'key':round((shot['key']-shot['start'])*fps)}
                if shot['edges']:
                    roles.update(first=0,last=round((b-a)*fps)-1)
                shot['frames']=[]
                for role,i in roles.items():
                    i=min(i,round((b-a)*fps)-1)
                    index=max(first,min(last,round((a+i/fps)*rate)))
                    if role=='last':
                        index=last
                    at=shot['start']+i/fps
                    frame=dict(role=role,at=at,sourceAt=index/rate)
                    frame.update(gallery.still(path,identity,round(index/rate,6),size,correction,shot['looks']))
                    if role=='key':
                        frame['thumbs']={k:gallery.thumb(frame[k]) for k in ('base','lookA','lookB') if k in frame}
                    shot['frames'].append(frame)
                if item.get('overlay') and not master:
                    overlay=Path(item['overlay'])
                    def save_layer(target):
                        with Image.open(overlay) as im:
                            if im.size!=(w,h) or 'A' not in im.getbands():
                                raise ValueError('手绘层需为目标尺寸透明图')
                            Image.frombytes('RGBA',im.size,im.convert('RGBA').tobytes()).save(target)
                    shot['overlay']=gallery.cached('frames/'+catalog.identify(overlay)+'.png',save_layer)
            except (OSError,ValueError,subprocess.SubprocessError,KeyError,IndexError) as exc:
                shot['error']=str(exc) if type(exc) is ValueError and str(exc) in (
                    '素材已排除','原片离线或已变更，请重新入库','成片帧率与脚本不符','素材出点越界','帧率不固定，请先核实时间映射',
                    '手绘层需为目标尺寸透明图','区间内没有完整采样点') else '素材、图层或 LUT 不可用'
                shot['frames']=[]
                shot['looks']=[]
    data=json.dumps(board,ensure_ascii=False,indent=2,allow_nan=False)
    (out/'storyboard.json').write_text(data,encoding='utf8')
    template=Path(__file__).with_name('storyboard.html').read_text('utf8')
    (out/'index.html').write_text(template.replace('__BOARD__',data.replace('<',r'\u003c')),encoding='utf8')
    return gallery.decoded, sum('error' in s for s in board['shots'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('script',type=Path)
    parser.add_argument('out',type=Path)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--manifest',type=Path)
    group.add_argument('--master',type=Path)
    parser.add_argument('--approved',type=Path,help='Previous storyboard.json with locked narrative cues')
    parser.add_argument('--reuse',type=Path)
    args=parser.parse_args()
    start=time.monotonic()
    count,errors=generate(read(args.script),args.out.resolve(),read(args.manifest) if args.manifest else None,
                          args.master,args.reuse,read(args.approved) if args.approved else None)
    files=list((args.out/'frames').iterdir())
    print(f'{count} decoded, {errors} unavailable, {len(files)} images, '
          f'{sum(p.stat().st_size for p in args.out.rglob("*") if p.is_file())/1048576:.2f} MiB, '
          f'{time.monotonic()-start:.2f}s')
