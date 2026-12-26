"""Render a local 3 s Live MP4 from one or three selected source intervals."""
import argparse
from functools import lru_cache
import numpy as np
import json
import math
from pathlib import Path
import subprocess
import tempfile

from catalog import ROOT, connect
from frames import filters, lut
from server import library
from bundle import STYLES, locate

# Creative adjustments run in SDR after technical conversion.
LOOKS = {
    'smart': 'null',
    'natural': 'null',
    'island': ("curves=master='0/0.025 0.25/0.205 0.53/0.56 0.82/0.88 1/0.98',"
               "colorbalance=rs=-0.045:bs=0.065:rm=-0.025:bm=0.035:rh=0.025:bh=-0.027,"
               "eq=saturation=1.10"),
    'amber': ("curves=master='0/0.045 0.28/0.245 0.7/0.76 1/0.965',"
              "colorbalance=rs=-0.015:bs=0.035:rm=0.035:bm=-0.035:rh=0.045:bh=-0.055,"
              "eq=saturation=0.94"),
}


def resolve(rows, args):
    items = getattr(args,'items',None)
    if items is None:
        items = {x['id']: x for x in library(ids={r['id'] for r in rows})['items']}
    db = connect()
    try:
        for row in rows:
            uid = row['id']
            x = items.get(uid)
            if not x or x['skip'] or row.get('skip') or row.get('excluded') or row.get('offline'):
                raise ValueError('原片离线或已排除，请重新选片')
            paths = db.execute('SELECT path,size,mtime FROM files WHERE id=?', (uid,))
            path = next((Path(p) for p, size, t in paths if Path(p).is_file()
                         and Path(p).stat().st_size == size and Path(p).stat().st_mtime_ns == t), None)
            if not path:
                raise ValueError('原片已改变，请重新入库')
            start = float(row['start'])
            if row.get('manual') and abs(row['stop']-start-3)>1e-6:
                raise ValueError('手动区间必须保留完整三秒')
            if not math.isfinite(start) or start < 0 or start + 3 > x['duration'] + 1e-6:
                raise ValueError('选区无效，请在 Live 候选里重新选取三秒')
            if not (x['mode'] in ('Rec.709', 'Rec.2100 HLG') or lut(x)):
                if not (args.assume_709 and x['mode'] == '待确认'):
                    raise ValueError(f"{x['name']} 色彩模式未确认、暂不支持或缺少对应还原 LUT")
            mark = None
            if args.watermarks:
                name = x['camera'].removeprefix('DJI ').replace(' ', '_') + '__dji_white.png'
                mark = next((p for p in args.watermarks.glob('*.png') if p.name == name), None)
                if not mark or not name.startswith('Osmo_'):
                    raise ValueError('缺少机型水印 ' + name)
            yield x, path, start, mark
    finally:
        db.close()


@lru_cache(maxsize=128)
def measure(path, stamp, start, conversion):
    # Use the restored frame, never the log signal, to estimate exposure and cast.
    raw = subprocess.check_output(['ffmpeg','-v','error','-threads','2','-ss',str(start+1.5),
        '-i',str(path),'-frames:v','1','-vf',conversion+',scale=96:54',
        '-pix_fmt','rgb24','-f','rawvideo','-'], cwd=ROOT, timeout=30)
    rgb = np.frombuffer(raw,np.uint8).reshape(-1,3)/255
    y = rgb @ [.213,.715,.072]
    neutral = rgb[(np.ptp(rgb,axis=1)<.09)&(y>.24)&(y<.88)]
    bias = neutral.mean(0) if len(neutral)>250 else np.zeros(3)
    return y.mean(), np.percentile(y,96), y.std(), np.ptp(rgb,axis=1).mean(), bias


def auto_grade(stats, target):
    mean, high, contrast, chroma, bias = stats
    lift = np.clip((target-mean)*.46,-.065,.065)
    if high>.94:
        lift=min(lift,.008)
    gain=np.clip(1+(.21-contrast)*.32,.97,1.06)
    sat=np.clip(1+(.23-chroma)*.5,.94,1.10)
    r,g,b=np.clip((bias.mean()-bias)*.45,-.022,.022)
    return (f'colorbalance=rm={r:.4f}:gm={g:.4f}:bm={b:.4f},'
            f'eq=brightness={lift:.4f}:contrast={gain:.4f}:saturation={sat:.4f}')


def render(inputs, args, temp):
    tri = len(inputs) == 3
    cmd = ['ffmpeg', '-v', 'error', '-n', '-filter_complex_threads', '4']
    look = LOOKS.get(args.look)
    if args.look in STYLES:
        style = locate(STYLES[args.look]).relative_to(ROOT).as_posix()
        if any(c in style for c in ("'", "[", "]", ",", ";", ":")):
            raise ValueError('请检查调色文件名')
        look = f"format=gbrp16le,lut3d=file='{style}'"
    preview = getattr(args,'preview',False)
    steady = getattr(args,'steady','off')
    stats = [measure(p,p.stat().st_mtime_ns,t,filters(x,192)) for x,p,t,_ in inputs] if args.look=='smart' else []
    target = float(np.clip(np.median([s[0] for s in stats]),.43,.56)) if stats else .5
    chain = []
    idx = 0
    for j, (x, path, start, mark) in enumerate(inputs):
        w, h = (1080, 640) if tri else ((1080, 1920) if x['h'] > x['w'] else (1920, 1080))
        if tri and x['h'] > x['w']:
            raise ValueError('三拼需要三条横向素材，以免过度裁切')
        if preview:
            w,h = w//2,h//2
        grade = auto_grade(stats[j],target) if stats else look
        recipe = args.finish[j] if getattr(args,'finish',None) else {}
        if recipe:
            lift=float(recipe.get('brightness',0))
            sat=float(recipe.get('saturation',1))
            warmth=float(recipe.get('warmth',0))
            if not (-.2<=lift<=.2 and .5<=sat<=1.5 and -.15<=warmth<=.15):
                raise ValueError('Invalid per-shot grade')
            grade+=f',eq=brightness={lift}:saturation={sat},colorbalance=rm={warmth}:bm={-warmth}'
        nearest = min(x['frames'],key=lambda f:abs(f['t']-start-1.5),default={})
        stabilize = steady=='on' or (steady=='auto' and nearest.get('steady',100)<65)
        if steady=='auto' and 'stabilize' in recipe:
            stabilize=recipe['stabilize'] is True
        if stabilize and not preview:
            grade += ',deshake=rx=16:ry=16:edge=mirror'
        cmd += ['-threads','3','-ss',str(start+1.5 if preview else start),'-t','0.15' if preview else '3','-i',str(path)]
        f = (f'[{idx}:v:0]fps=30:start_time=0,trim=end_frame=90,setpts=PTS-STARTPTS,'
             + filters(x, 1920) + f',scale={w}:{h}:force_original_aspect_ratio=increase,'
             + f'crop={w}:{h},setsar=1,' + grade + ',format=yuv420p')
        idx += 1
        if args.sticker and j == len(inputs)//2:
            cmd += ['-loop', '1', '-framerate', '30', '-i', str(args.sticker.resolve())]
            fade='' if preview else 'fade=in:0:9:alpha=1,fade=out:80:9:alpha=1'
            f += (f'[s{j}];[{idx}:v]scale={w//6}:-2,format=rgba'
                  + (','+fade if fade else '') + '[art];'
                  f"[s{j}][art]overlay=x=W*0.06:y='H*0.13-5*sin(t*4.18879)':shortest=1")
            idx += 1
        if mark:
            cmd += ['-i', str(mark.resolve())]
            f += (f'[a{j}];[{idx}:v]scale={w//5}:-2,format=rgba[m{j}];'
                  f'[a{j}][m{j}]overlay=(W-w)/2:H-h-{round(h*.04722)}')
            idx += 1
        chain.append(f + f'[v{j}]')
    if tri:
        chain.append('[v0][v1][v2]vstack=3:shortest=1[out]')
    cmd += ['-filter_complex', ';'.join(chain), '-map', '[out]' if tri else '[v0]',
            '-map_metadata', '-1']
    if preview or tri or getattr(args,'mute',False):
        cmd += ['-an']
    else:
        cleanup='anull'
        if getattr(args,'sound','original')=='smart':
            import location_audio
            _,path,start,_=inputs[0]
            review=location_audio.inspect(path,start,3)
            cleanup=review['filter']
            print('Location audio:',review['status'],[e['action'] for e in review['events']])
        cmd += ['-map','0:a:0?','-af','aresample=48000:async=1:first_pts=0,'+cleanup+',apad=whole_dur=3,atrim=duration=3',
                '-c:a','aac','-b:a','160k','-ac','2']
    if preview:
        subprocess.run(cmd+['-frames:v','1','-q:v','2',str(temp)],cwd=ROOT,check=True,timeout=45)
        return
    cmd += ['-t', '3', '-c:v', 'libx264', '-crf', '16',
            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(temp)]
    subprocess.run(cmd, cwd=ROOT, check=True)
    probe = subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(temp)])
    v = json.loads(probe)['streams'][0]
    if int(v['nb_frames']) != 90 or abs(float(v['duration'])-3) > .0001 or (v['width'], v['height']) != (w, h*len(inputs)):
        raise ValueError('输出时长或尺寸异常，请换一个区间')


def portrait_pass(source, dest, plans):
    # Per-frame normalized coordinates refer to the final stabilized crop.
    from edit_tools import light_skin
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(source)]))['streams'][0]
    w,h=meta['width'],meta['height']
    height=h//len(plans)
    dec=['ffmpeg','-v','error','-i',str(source),'-pix_fmt','rgb24','-f','rawvideo','-']
    enc=['ffmpeg','-v','error','-n','-f','rawvideo','-s',f'{w}x{h}','-pix_fmt','rgb24',
         '-r','30','-i','-','-i',str(source),'-map','0:v:0','-map','1:a:0?','-c:a','copy',
         '-map_metadata','-1','-c:v','libx264','-crf','16','-pix_fmt','yuv420p',str(dest)]
    with subprocess.Popen(dec,stdout=subprocess.PIPE) as reader, subprocess.Popen(enc,stdin=subprocess.PIPE) as writer:
        try:
            for i in range(90):
                rgb=np.frombuffer(reader.stdout.read(w*h*3),np.uint8).reshape(h,w,3).copy()
                for j,plan in enumerate(plans):
                    track=plan.get('face')
                    if not track or track[i] is None:
                        continue
                    x,y,r=track[i]
                    if not (0<=x<1 and 0<=y<1 and 0<r<=.5):
                        raise ValueError('Invalid face position')
                    area=rgb[j*height:(j+1)*height]
                    area[:]=light_skin(area,(x*w,y*height),max(1,r*min(w,height)),.55)
                writer.stdin.write(rgb.tobytes())
        finally:
            reader.stdout.close()
            writer.stdin.close()
    if reader.returncode or writer.returncode:
        raise ValueError('Portrait render failed')


@lru_cache(maxsize=4096)
def capture_time(date):
    from datetime import datetime
    try:
        return datetime.fromisoformat(date)
    except (TypeError,ValueError):
        return None


def suggest(manifest,args,*,items=None,limit=None):
    output=manifest['output']
    count=output['count']
    tri=output['kind']=='triptych'
    if output['kind'] not in ('live','triptych') or type(count)!=int or count<1:
        raise ValueError('Invalid batch')
    if items is None:
        allowed={r['id'] for r in manifest['clips']}
        items={x['id']:x for x in library(ids=allowed)['items']}
    args.items=items
    candidates={}
    for n,row in enumerate(manifest['clips'],1):
        x=items.get(row['id'])
        if not x or x['skip'] or not x['frames'] or row.get('skip') or row.get('excluded') or row.get('offline') or (tri and x['w']<x['h']):
            continue
        if not (x['mode'] in ('Rec.709','Rec.2100 HLG') or lut(x) or
                (args.assume_709 and x['mode']=='待确认')):
            continue
        t=row.get('start')
        if not isinstance(t,(int,float)) or not 0<=t<=x['duration']-3+1e-6:
            continue
        f=min(x['frames'],key=lambda f:abs(f['t']-t-1.5))
        candidates[x['id']]=(n,x,f)
    if limit is not None:
        count=min(limit,len(candidates)//(3 if tri else 1))
    if len(candidates)<count*(3 if tri else 1):
        raise ValueError('可用原片不足，请核实色彩模式、在线状态和数量')
    used=set()
    subjects={}
    def rank(row):
        n,x,f=row
        return (.6*f.get('live',0)+.3*f.get('beauty',0)+.1*f.get('steady',0)
                +3*bool(x.get('star'))-25*(x.get('group',x['id']) in used)
                -min(8,subjects.get(f.get('subject'),0)*2))
    def distance(a,b):
        _,x,f=a
        _,y,g=b
        color=math.dist(f.get('rgb',[f.get('light',128)]*3),g.get('rgb',[g.get('light',128)]*3))
        t,u=capture_time(x.get('date')),capture_time(y.get('date'))
        proximity=0
        if t and u and t.tzinfo==u.tzinfo:
            minutes=abs((t-u).total_seconds())/60
            proximity=min(20,7*math.log1p(minutes/12))
        repeat=16 if f.get('subject')==g.get('subject')=='人物' else 0
        return (proximity+repeat+.14*color+.16*abs(f.get('steady',60)-g.get('steady',60))
                +25*(x.get('group',x['id'])==y.get('group',y['id']))
                +6*(f.get('subject')==g.get('subject'))+8*(f.get('shot')==g.get('shot')))
    def depth(row,pos):
        levels={'远景':0,'全景':1,'中景':2,'近景':3,'特写':4}
        return abs(levels.get(row[2].get('shot'),pos)-pos)*5
    groups=[]
    for _ in range(count):
        pool=list(candidates.values())
        mid=max(pool,key=lambda r:rank(r)-(depth(r,2) if tri else 0))
        group=[mid]
        if tri:
            pool.remove(mid)
            top=max(pool,key=lambda r:rank(r)-depth(r,0)-distance(mid,r))
            pool.remove(top)
            bottom=max(pool,key=lambda r:rank(r)-depth(r,4)-distance(mid,r)-.6*distance(top,r))
            group=[top,mid,bottom]
        groups.append([r[0] for r in group])
        for _,x,frame in group:
            sub=frame.get('subject')
            subjects[sub]=subjects.get(sub,0)+1
            used.add(x.get('group',x['id']))
            del candidates[x['id']]
    return groups


def batch(manifest,args):
    import copy
    if manifest.get('task')!='first-cut' or args.finish:
        raise ValueError('Use first-cut for batch rendering and --rows for individual finishing')
    if args.picks:
        width=3 if manifest['output']['kind']=='triptych' else 1
        if len(args.picks)!=manifest['output']['count']*width:
            raise ValueError('Selected row count must match requested output')
        clips=manifest['clips']
        if any(n<1 or n>len(clips) for n in args.picks):
            raise ValueError('Row outside manifest')
        selected=[clips[n-1] for n in args.picks]
        ids={r['id'] for r in selected}
        if len(ids)!=len(selected) or any(r.get('skip') or r.get('excluded') or r.get('offline') for r in selected):
            raise ValueError('Repeated or excluded source')
        args.items={x['id']:x for x in library(ids=ids)['items']}
        list(resolve(selected,args))
        groups=[args.picks[i:i+width] for i in range(0,len(args.picks),width)]
    else:
        groups=suggest(manifest,args)
    args.output.mkdir(parents=True,exist_ok=False)
    print('Selected rows:',json.dumps(groups))
    for i,rows in enumerate(groups,1):
        job=copy.copy(args)
        job.output=args.output/f'Live-{i:03}.mp4'
        job.rows=rows
        save_one(job,manifest['clips'],manifest.get('live',{}))


def save_one(args,clips,live):
    if args.finish:
        args.finish=json.loads(args.finish.read_text('utf-8-sig'))
        if not isinstance(args.finish,list) or len(args.finish)!=len(args.rows) or not all(isinstance(r,dict) for r in args.finish):
            raise ValueError('One grading object per selected row required')
        for row in args.finish:
            if 'face' in row and (live.get('skin') is not True or len(row['face'])!=90):
                raise ValueError('Face work requires permission and 90 positions')
    if len(args.rows) not in (1, 3) or any(n < 1 or n > len(clips) for n in args.rows):
        raise ValueError('指定清单内的一行或三行')
    if args.output.suffix.lower() != '.mp4' or args.output.exists():
        raise ValueError('请选择新的 .mp4 文件名')
    if args.sticker and (args.sticker.suffix.lower() != '.png' or not args.sticker.is_file()):
        raise ValueError('请提供 PNG 贴纸')
    inputs = list(resolve([clips[n-1] for n in args.rows], args))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as folder:
        temp = Path(folder)/'live.mp4'
        render(inputs, args, temp)
        if args.finish and any('face' in plan for plan in args.finish):
            result=Path(folder)/'portrait.mp4'
            portrait_pass(temp,result,args.finish)
            temp=result
        with args.output.open('xb') as out:
            out.write(temp.read_bytes())
    print(args.output)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--rows', nargs='+', type=int, default=None, help='清单行号，从 1 开始。三行依次为上中下')
    p.add_argument('--look', choices=[*LOOKS, *STYLES], default=None)
    p.add_argument('--steady',choices=['off','auto','on'],default=None)
    p.add_argument('--watermarks', type=Path, nargs='?', const=ROOT/'assets/watermarks/white', help='各机型白色 PNG 所在文件夹')
    p.add_argument('--sticker', type=Path, help='透明 PNG，三拼仅加到中间格')
    p.add_argument('--assume-709', action='store_true', help='仅在确认待确认素材为 Rec.709 时使用')
    p.add_argument('--picks',nargs='+',type=int,help='Reviewed row numbers in delivery order for --batch')
    p.add_argument('--batch',action='store_true',help='Auto-select Live outputs into a new directory')
    p.add_argument('--suggest',action='store_true',help='Print recommended row groups without rendering')
    p.add_argument('--mute',action='store_true',help='Mute single Live MP4s. Triptychs are always silent.')
    p.add_argument('--finish',type=Path,help='Per-row grading and optional face tracks')
    args = p.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text('utf-8-sig'))
        clips = manifest['clips']
        live = manifest.get('live',{})
        if type(live.get('mute',False)) is not bool:
            raise ValueError('Invalid mute value')
        from location_audio import mode
        args.sound=mode(manifest)
        args.mute = args.mute or args.sound=='mute'
        args.look=args.look or live.get('look','natural')
        args.steady=args.steady or live.get('steady','off')
        if args.look not in (*LOOKS,*STYLES) or args.steady not in ('off','auto','on'):
            p.error('Invalid Live settings')
        if args.picks and (not args.batch or args.suggest):
            p.error('--picks requires --batch')
        explicit=bool(args.rows)
        args.assume_709 |= live.get('sdr') is True
        if args.suggest:
            print(json.dumps(suggest(manifest,args)))
            return
        if manifest.get('task')=='plan':
            p.error('Planning only')
        if live:
            if live.get('mark') is True and not args.watermarks:
                args.watermarks=ROOT/'assets/watermarks/white'
            args.rows=args.rows or list(range(1,len(clips)+1))
        args.rows=args.rows or [1]
        if args.batch:
            if explicit:
                p.error('Choose --batch or --rows')
            batch(manifest,args)
        else:
            if manifest.get('output') and not explicit:
                p.error('Use --batch with a new directory or choose --rows')
            save_one(args,clips,live)
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as e:
        p.error(str(e))


if __name__ == '__main__':
    main()
