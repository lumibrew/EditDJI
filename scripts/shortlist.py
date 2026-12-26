"""Read cached ratings locally. Print a small review queue, never a library dump."""
import argparse
import json
import math
import tempfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageDraw, ImageOps

from catalog import CACHE, ROOT
from live import suggest
from server import library


def album_manifest(album, kind, amount, task):
    """For direct chat only. The caller saves this snapshot to keep row IDs stable."""
    clips = []
    for x in library()['items']:
        if x['album'] != album or x['skip'] or not x['frames']:
            continue
        picked = next((f for f in x['frames'] if f['file']==x.get('pick')), None)
        locked = picked is not None and x.get('startMs') is not None
        f = picked or x['frames'][x.get('best',0)]
        if kind != 'video':
            if kind=='triptych' and x['w']<x['h']:
                continue
            if not locked:
                f = max((v for v in x['frames'] if v.get('start') is not None),
                        key=lambda v:v.get('live',0), default=None)
                if f is None:
                    continue
        start = x['startMs']/1000 if locked else f.get('start')
        clips.append(dict(id=x['id'], point=f['t'], start=start, manual=locked,
                          stop=round(start+3,3) if locked else f.get('stop')))
    if not clips:
        raise ValueError('No eligible indexed clips in this album')
    output = dict(kind=kind, seconds=amount)
    manifest = dict(version=1, task=task,sound='mute' if kind=='triptych' else 'smart', scope='auto', output=output, clips=clips,
                    brief='Follow the current chat request.')
    if kind!='video':
        output.update(seconds=3,count=amount)
        manifest['live']=dict(mute=kind=='triptych',look='smart',steady='auto',skin=False,sdr=False,mark=False)
    return manifest


def video_queue(candidates, limit, target):
    # Stratify by capture order so a single beautiful scene cannot fill the board.
    ordered = sorted(candidates, key=lambda n:candidates[n][0]['date'])
    bins = [[] for _ in range(min(len(ordered),target,12))]
    for i,n in enumerate(ordered):
        bins[i*len(bins)//len(ordered)].append(n)
    used,subjects,shots = Counter(),Counter(),Counter()
    def score(n):
        x,f,row=candidates[n]
        return (.42*f.get('beauty',0)+.38*f.get('quality',0)+.2*f.get('steady',60)
                +5*bool(x.get('star'))+5*bool(row.get('manual'))
                -24*used[x.get('group',x['id'])]
                -min(9,subjects[f.get('subject')]*3)-min(6,shots[f.get('shot')]*2))
    result=[]
    while len(result)<min(limit,len(ordered)):
        for bucket in bins:
            if not bucket or len(result)>=limit:
                continue
            n=max(bucket,key=score)
            bucket.remove(n)
            result.append([n])
            x,f,_=candidates[n]
            used[x.get('group',x['id'])]+=1
            subjects[f.get('subject')]+=1
            shots[f.get('shot')]+=1
    return result


def review(manifest,page=1,subject=None,assume=False):
    output=manifest['output']
    kind=output['kind']
    video=kind=='video'
    tri=kind=='triptych'
    amount=output['seconds' if video else 'count']
    if kind not in ('video','live','triptych') or type(amount)!=int or amount<1 or page<1:
        raise ValueError('Invalid output or page')
    target=max(4,math.ceil(amount/2.5)) if video else amount
    size=min(6 if tri else 24, max(2 if tri else 6, math.ceil(target*1.5) if tri else target*2))
    rows=manifest['clips']
    items={x['id']:x for x in library(ids={r['id'] for r in rows})['items']}
    allowed={}
    candidates={}
    for n,row in enumerate(rows,1):
        x=items.get(row['id'])
        if not x or x['skip'] or not x['frames'] or x['id'] in allowed:
            continue
        if any(row.get(k) for k in ('skip','offline','excluded')):
            continue
        if tri and x['w']<x['h']:
            continue
        t=row.get('start')
        if row.get('manual') or not video:
            if not isinstance(t,(float,int)) or not 0<=t<=x['duration']-3+1e-6:
                continue
            if row.get('manual') and abs(row['stop']-t-3)>1e-6:
                raise ValueError(f'Check manual range in row {n}')
            at=t+1.5
        else:
            at=row.get('point')
        f=min(x['frames'],key=lambda v:abs(v['t']-at)) if at is not None else x['frames'][x.get('best',0)]
        if subject and f.get('subject')!=subject:
            continue
        allowed[x['id']]=x
        candidates[n]=(x,f,row)
    ceiling=page*size+1
    if video:
        groups=video_queue(candidates,ceiling,target)
    else:
        flags=SimpleNamespace(assume_709=assume or manifest.get('live',{}).get('sdr') is True)
        groups=suggest(manifest,flags,items=allowed,limit=ceiling)
    more=len(groups)>page*size
    groups=groups[(page-1)*size:page*size]
    if video:
        groups.sort(key=lambda g:candidates[g[0]][0]['date'])
    result={k:manifest[k] for k in ('task','scope','output','language','brief','narration','live','creative','sound') if k in manifest}
    result.update(albums=sorted({x['album'] for x in items.values()}),
                  unknown=sum(x['mode']=='待确认' for x in allowed.values()),
                  total=len(rows),manual=sum(bool(r.get('manual')) for r in rows),
                  page=page,more=more,groups=groups)
    return result,candidates


def contact(groups,candidates,tri,dest):
    cols=min(3 if tri else 4,len(groups))
    w,h=(214,128) if tri else (256,144)
    height=(3 if tri else 1)*h+6
    sheet=Image.new('RGB',(cols*(w+6),math.ceil(len(groups)/cols)*height),'#191c20')
    draw=ImageDraw.Draw(sheet)
    for i,group in enumerate(groups):
        for j,n in enumerate(group):
            _,f,row=candidates[n]
            left,top=i%cols*(w+6),i//cols*height+j*h
            path=(CACHE/f['file']).resolve()
            try:
                if path.parent!=CACHE.resolve():
                    raise ValueError
                with Image.open(path) as img:
                    thumb=(ImageOps.fit if tri else ImageOps.contain)(img.convert('RGB'),(w,h))
                    sheet.paste(thumb,(left+(w-thumb.width)//2,top+(h-thumb.height)//2))
            except (OSError,ValueError):
                draw.text((left+12,top+45),'Cache missing',fill='white')
            draw.rectangle((left,top,left+64,top+18),fill='#15191d')
            draw.text((left+4,top+2),f'#{n}'+(' LOCK' if row.get('manual') else ''),fill='#d6f98b')
    sheet.save(dest,quality=87)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path)
    p.add_argument('--page',type=int,default=1)
    p.add_argument('--subject',help='Only this cached subject label')
    p.add_argument('--sheet',action='store_true',help='First-cut only. Local contact sheet from cache')
    p.add_argument('--assume-709',action='store_true',help='Only for verified untagged SDR')
    p.add_argument('--album',help='Direct chat only. Create a new manifest for an exact album name')
    p.add_argument('--kind',choices=['video','live','triptych'])
    p.add_argument('--amount',type=int)
    p.add_argument('--task',choices=['plan','first-cut'],default='plan')
    p.add_argument('--review',action='store_true',help='Review indexed candidates after choosing a direction')
    args=p.parse_args()
    if args.page<1:
        p.error('Use page numbers starting at 1')
    if args.album:
        if not args.kind or not args.amount or args.amount<1:
            p.error('Supply --kind and a positive --amount')
        data=album_manifest(args.album,args.kind,args.amount,args.task)
        args.manifest.parent.mkdir(parents=True,exist_ok=True)
        with args.manifest.open('x',encoding='utf8') as file:
            json.dump(data,file,ensure_ascii=False)
    else:
        data=json.loads(args.manifest.read_text('utf-8-sig'))
    if 'output' not in data:
        print(json.dumps({k:data[k] for k in ('task','brief','scope','language','narration') if k in data},ensure_ascii=False))
        p.error('Legacy manifest. Read the brief above, then use existing selection rules.')
    if data.get('task')=='plan' and (data.get('creative') or {}).get('inspiration') and not args.review:
        print(json.dumps({k:data[k] for k in ('task','output','language','brief','creative','sound') if k in data},ensure_ascii=False))
        return
    result,candidates=review(data,args.page,args.subject,args.assume_709)
    groups=result['groups']
    if args.sheet and data.get('task')=='first-cut' and groups:
        folder=ROOT/'缓存'/'选片初筛'
        folder.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder,suffix='.jpg',delete=False) as temp:
            dest=Path(temp.name)
        contact(groups,candidates,data['output']['kind']=='triptych',dest)
        result['sheet']=dest.relative_to(ROOT).as_posix()
    print(json.dumps(result,ensure_ascii=False,separators=(',',':')))
    print('row | start(s) | cache(s) | subject | shot | live/beauty/steady | flags')
    for group in groups:
        for n in group:
            x,f,row=candidates[n]
            flags=('LOCK ' if row.get('manual') else '')+('STAR ' if x.get('star') else '')
            if x['mode']=='待确认':
                flags+='PROFILE? '
            if not result.get('sheet'):
                flags+=f['file']
            print(n,row.get('start'),f['t'],f.get('subject','-'),f.get('shot','-'),
                  '/'.join(str(f.get(k,'-')) for k in ('live','beauty','steady')),flags)


if __name__=='__main__':
    main()
