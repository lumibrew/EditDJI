"""Local creative tools. Treat all suggestions as measurements, not approval."""
import argparse
from datetime import date
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageFont
from bundle import ROOT, digest

LIB = ROOT/'资源'/'创作索引'
TYPES = dict(music='wav flac mp3 m4a ogg', sfx='wav flac mp3 ogg',
             lut='cube', art='png webp jpg jpeg', font='ttf otf')


def audio(path, start=0, duration=180):
    if not (0<=start and 1<=duration<=600):
        raise ValueError('Invalid audio interval')
    raw = subprocess.check_output(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file,pipe',
        '-ss',str(start),'-i',str(path.resolve()),'-map','0:a:0','-t',str(duration),
        '-ar','12000','-ac','1','-f','f32le','pipe:1'])
    samples = np.frombuffer(raw,dtype='<f4')
    n = len(samples)//120
    if n<100:
        raise ValueError('Need at least one second of audio')
    chunks = samples[:n*120].reshape(n,120)
    power = (chunks**2).mean(axis=1)
    bins = np.array([v.mean() for v in np.array_split(power,np.arange(200,n,200))])
    db = 10*np.log10(bins+1e-10)
    # Half-wave spectral flux, 10 ms hop. Compute in blocks on longer tracks.
    windows = np.lib.stride_tricks.sliding_window_view(samples,480)[::120]
    flux = []
    prev = np.zeros(241)
    for i in range(0,len(windows),1000):
        mag = np.log1p(abs(np.fft.rfft(windows[i:i+1000]*np.hanning(480))))
        flux.extend(np.maximum(np.diff(mag,axis=0,prepend=prev[None,:]),0).sum(axis=1))
        prev = mag[-1]
    x = np.array(flux)
    x[0] = 0
    x -= np.median(x)
    x = np.maximum(x,0)
    y = x-x.mean()
    norm = y@y
    scores = np.array([y[:-k]@y[k:] for k in range(30,101)])/max(norm,1e-10)
    lag = scores.argmax()+30
    peaks = []
    for i in x.argsort()[::-1]:
        if len(peaks)>=12 or x[i]<=x.mean()+x.std():
            break
        if all(abs(i-j)>=35 for j in peaks):
            peaks.append(i)
    def at(i):
        return round(float(start+i),3)
    return dict(start=start,seconds=round(len(samples)/12000,2),
                bpmEstimate=round(6000/lag,1) if n>=600 and scores.max()>.18 else None,
                periodicity=round(float(scores.max()),3),
                accents=sorted(at(i/100+.02) for i in peaks),
                energyDbEvery2s=db.round(1).tolist(),quiet=at(db.argmin()*2),peak=at(db.argmax()*2),
                changes=sorted(at((i+1)*2) for i in abs(np.diff(db)).argsort()[::-1][:5]
                               if abs(db[i+1]-db[i])>3))


def cube(path):
    size = None
    table = []
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        fields = line.split('#')[0].split()
        if not fields or fields[0]=='TITLE':
            continue
        if fields[0]=='LUT_3D_SIZE' and size is None:
            size = int(fields[1])
            if not 2<=size<=129:
                raise ValueError('Invalid cube size')
        elif fields[0] in ('DOMAIN_MIN','DOMAIN_MAX'):
            if list(map(float,fields[1:]))!=[int(fields[0]=='DOMAIN_MAX')]*3:
                raise ValueError('Expected normalized domain')
        elif len(fields)==3 and size and len(table)<size**3:
            table.append(list(map(float,fields)))
        else:
            raise ValueError('Invalid cube row')
    if not size or len(table)!=size**3 or not np.isfinite(table).all():
        raise ValueError('Incomplete cube')
    ramp = np.array(table)[::size**2+size+1]
    return dict(size=size,neutralSamples=ramp[np.linspace(0,size-1,5).round().astype(int)].round(4).tolist(),
                outsideUnitRange=round(float(np.mean((np.array(table)<0)|(np.array(table)>1))),4))


def register(path, kind, author, source, rights, tags):
    if (not path.is_file() or path.suffix.lower()[1:] not in TYPES[kind].split()
            or not all(s.strip() for s in (author,source,rights,tags))):
        raise ValueError('Check file type and credit fields')
    if kind=='lut':
        cube(path)
    elif kind=='art':
        with Image.open(path, formats=['JPEG','PNG','WEBP']) as im:
            im.verify()
    elif kind=='font':
        ImageFont.truetype(str(path),20)
    else:
        subprocess.run(['ffmpeg','-v','error','-nostdin','-protocol_whitelist','file,pipe',
                        '-i',str(path.resolve()),'-map','0:a:0','-t','1','-f','null','-'],check=True)
    sha = digest(path)
    entry = dict(kind=kind,path=str(path.resolve()),author=author,source=source,rights=rights,
                 tags=tags,sha256=sha,recorded=date.today().isoformat())
    LIB.mkdir(parents=True,exist_ok=True)
    with (LIB/(kind+'-'+sha+'.json')).open('x',encoding='utf8') as f:
        json.dump(entry,f,ensure_ascii=False,indent=2)
    return entry


def search(kind,words):
    hits = []
    for p in LIB.glob(kind+'-*.json'):
        item = json.loads(p.read_text(encoding='utf8'))
        desc = (item['tags']+' '+item['author']+' '+Path(item['path']).stem).casefold()
        score = sum(w.casefold() in desc for w in words)
        if score or not words:
            hits.append((score,item))
    top = []
    for score,item in sorted(hits,key=lambda x:-x[0]):
        path = Path(item['path'])
        if path.is_file() and digest(path)==item['sha256']:
            top.append(item)
        if len(top)==6:
            break
    return top


def cuts(path):
    board = json.loads(path.read_text(encoding='utf-8-sig'))
    def stats(shot,role):
        f = next((f for f in shot['frames'] if f['role']==role),None)
        if not f:
            return None
        file = (path.parent/f['base']).resolve()
        if not file.is_relative_to(path.parent.resolve()):
            raise ValueError('Frame outside storyboard')
        with Image.open(file) as im:
            rgb = np.asarray(im.convert('RGB').resize((48,32)),float)/255
        luma = rgb @ [.2126,.7152,.0722]
        return rgb.mean(axis=(0,1)), luma
    result = []
    for n,(a,b) in enumerate(zip(board['shots'],board['shots'][1:]),1):
        left,right = stats(a,'last'),stats(b,'first')
        if left is None or right is None:
            result.append(dict(after=n,check='missing edges'))
            continue
        c,x = left
        d,y = right
        delta = float(y.mean()-x.mean())
        similarity = None if min(x.std(),y.std())<.02 else round(float(np.corrcoef(x.flat,y.flat)[0,1]),3)
        result.append(dict(after=n,lumaStep=round(delta,3),rgbDistance=round(float(np.linalg.norm(c-d)),3),
                           layoutCorrelation=similarity,
                           check='exposure' if abs(delta)>.18 else 'shape' if similarity and similarity>.55 else 'sound/action'))
    return result


def chart(region):
    # Send only the storefront code. The host agent does the creative selection.
    import urllib.request
    if len(region)!=2 or not region.isascii() or not region.isalpha():
        raise ValueError('Use a two-letter storefront code')
    region = region.lower()
    url = f'https://rss.marketingtools.apple.com/api/v2/{region}/music/most-played/100/songs.json'
    with urllib.request.urlopen(url,timeout=12) as response:
        feed = json.loads(response.read(2000000))['feed']
    tracks = []
    for rank,song in enumerate(feed['results'][:100],1):
        ident = str(song['id'])
        if not ident.isdecimal():
            continue
        tracks.append(dict(title=song['name'],author=song['artistName'],
                           source=f'https://music.apple.com/{region}/song/{ident}',
                           evidence=f'Apple Music {region.upper()} #{rank}',proof=url))
    return dict(updated=feed['updated'],tracks=tracks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True,dest='command')
    commands.add_parser('chart',help='Online public song metadata only').add_argument('region')
    for k in ('audio','cube','cuts','register','search'):
        p = commands.add_parser(k)
        if k!='search':
            p.add_argument('path',type=Path)
        if k=='audio':
            p.add_argument('--start',type=float,default=0)
            p.add_argument('--duration',type=float,default=180)
        if k in ('register','search'):
            p.add_argument('kind',choices=TYPES)
        if k=='register':
            for name in ('author','source','rights','tags'):
                p.add_argument('--'+name,required=True)
        if k=='search':
            p.add_argument('words',nargs='*')
    args = vars(parser.parse_args())
    fn = dict(chart=chart,audio=audio,cube=cube,cuts=cuts,register=register,search=search)[args.pop('command')]
    print(json.dumps(fn(**args),ensure_ascii=False))


if __name__=='__main__':
    main()
