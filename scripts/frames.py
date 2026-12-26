from catalog import *
from PIL import Image
import numpy as np,io,math
from functools import lru_cache

# Official device-specific transforms are optional local resources.
DLOG_M={
    'dji osmo pocket 3':('DJI OSMO Pocket 3 D-Log M to Rec.709 V1.cube','b18162854ab47702068410c33afa98a8cb6eef159fc5a04ce0e65fad0fd8947e'),
    'dji osmo action 6':('DJI OSMO Action 6 D-LogM to Rec.709 LUT-11.17.cube','1972eb9b05699ba19d4aaa67aaa5fb00b46935c60ba9219183289f79e044cbb2')
}

@lru_cache(maxsize=16)
def checked_digest(path,mtime,size):
    return identify(path)

def lut(info):
    mode=info['mode'].lower().replace(' ','').replace('-','')
    if mode=='dlogm':
        entry=DLOG_M.get(info['camera'].lower())
        if entry:
            p=ROOT/'资源/LUT/conversion'/entry[0]
            if p.is_file():
                st=p.stat()
                if checked_digest(p,st.st_mtime_ns,st.st_size)==entry[1]:return p
        return
    if mode not in ('dlog','dlog2'):return
    for p in (ROOT/'assets/luts/conversion').glob('*.cube'):
        if not any(c in p.name for c in [chr(39),'[',']',',',';']) and p.name.lower().startswith(info['camera'].lower()+' '+('d-log2' if mode=='dlog2' else 'd-log')+' to '):return p
def filters(info,width=576):
    f=f"scale={width}:-2:flags=area,setsar=1"
    if info['h']>info['w']:f=f"scale=-2:{width}:flags=area,setsar=1"
    if 'HLG' in info['mode']: f+=',zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=1,zscale=t=bt709:m=bt709:r=tv,format=yuv420p'
    p=lut(info)
    if p:f+=",format=gbrp16le,lut3d=file='"+p.relative_to(ROOT).as_posix()+"'"
    return f
def sample(row,extra=None):
    id,path,s,ver,old=row
    info=json.loads(s)
    if not Path(path).exists():return
    l=lut(info)
    version=('hlg2' if 'HLG' in info['mode'] else 'v1')+(identify(l) if l else '')
    if extra is None and ver==version and old and all((CACHE/i['file']).exists() for i in json.loads(old)):return
    d=info['duration']
    n=max(1,min(24,math.ceil(d/4)))
    out=[]
    prior=json.loads(old) if old and extra is None and ver!=version and ver!='partial' else []
    times=enumerate(f['t'] for f in prior) if prior else enumerate(round(d*(k+.5)/n,3) for k in range(n))
    if prior:n=len(prior)
    for j,t in (extra if extra is not None else times):
        name=f'{id[:16]}{hashlib.sha256(version.encode()).hexdigest()[:8]}_{j:02}.jpg' if version!='v1' else f'{id[:24]}_{j:02}.jpg'
        try:
            args=['-ss',str(t),'-i',path,'-map','0:v:0','-frames:v','1','-vf',filters(info),'-q:v','3','-f','image2pipe','-vcodec','mjpeg','-']
            data=run('ffmpeg','-v','error','-threads','3',*args)
            im=Image.open(io.BytesIO(data)).convert('L')
            a=np.asarray(im.resize((160,90)),float)
            h=np.asarray(im.resize((9,8)),float)
            ph=hex(int(''.join(str(int(x)) for x in (h[:,1:]>h[:,:-1]).flat),2))
            (CACHE/name).write_bytes(data)
            out.append(dict(t=t,file=name,sharp=round(float(np.diff(a).std()),1),light=round(float(a.mean())),ph=ph))
        except Exception as e: print('ERROR',path,j,getattr(e,'stderr',str(e)),flush=True)
    if extra is not None:return out
    if prior:
        if len(out)!=n:raise RuntimeError('Incomplete color refresh '+id[:12])
        out[0]['scanned']=True
        for before,after in zip(prior,out):
            for key in ('anchor','change'):
                if key in before:after[key]=before[key]
    if out:return (id,version if len(out)==n else 'partial',json.dumps(out))
if __name__=='__main__':
    os.chdir(ROOT)
    db=connect()
    rows={r[0]:r for r in db.execute('select f.id,path,info,version,data from files f left join frames using(id)') if Path(r[1]).exists()}.values()
    with ThreadPoolExecutor(4) as pool:
        for i,r in enumerate(progress(pool.map(sample,rows),len(rows))):
            if r:
                old=db.execute('select data from frames where id=?',(r[0],)).fetchone()
                if old:
                    by_time={v['t']:v['file'] for v in json.loads(r[2])}
                    for v in json.loads(old[0]):
                        name=by_time.get(v['t'])
                        if name and name!=v['file']:
                            for table in ('picks','overrides'):
                                db.execute(f'update {table} set file=? where id=? and file=?',(name,r[0],v['file']))
                db.execute('insert or replace into frames values (?,?,?)',r)
                db.commit()
            if i%10==0:db.commit();print(i,flush=True)
    db.commit()

