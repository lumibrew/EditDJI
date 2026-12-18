"""Low resolution temporal samples for edit decisions. No proxy video is written."""
from catalog import progress, ROOT,connect,run,Path,sp,json,ThreadPoolExecutor
import numpy as np

def measure(row):
    uid,path=row
    args=['-i',path,'-map','0:v:0','-an','-vf','fps=4,scale=96:54:flags=fast_bilinear,format=gray','-pix_fmt','gray','-f','rawvideo','-']
    try:
        try: raw=run('ffmpeg','-v','error','-hwaccel','cuda',*args)
        except sp.CalledProcessError:raw=run('ffmpeg','-v','error','-threads','4',*args)
        y=np.frombuffer(raw,np.uint8).reshape(-1,54,96).astype('f')
        if len(y)<2:return uid,json.dumps(dict(diff=[],detail=[]))
        diff=np.abs(np.diff(y,axis=0)).mean((1,2))
        detail=np.abs(np.diff(y,axis=2)).mean((1,2))
        return uid,json.dumps(dict(diff=diff.round(2).tolist(),detail=detail.round(2).tolist()))
    except Exception as exc:print('Failed',uid[:8],exc,flush=True)

def analyze_motion():
    db=connect()
    db.execute('create table if not exists motion4(id text primary key,data text)')
    todo={uid:p for uid,p in db.execute('select id,path from files where id not in (select id from motion4)') if Path(p).is_file()}
    print('New motion scans',len(todo),flush=True)
    with ThreadPoolExecutor(2) as pool:
        for n,r in enumerate(progress(pool.map(measure,todo.items()),len(todo),0,70)):
            if r:
                db.execute('insert or replace into motion4 values (?,?)',r)
                db.commit()
            if n%10==0:print(n,flush=True)
    db.close()
if __name__=='__main__': analyze_motion()
