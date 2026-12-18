import subprocess as sp, json, re, sys, sqlite3, hashlib, time, os, shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1]
DB=ROOT/'数据库/media.db'
CACHE=ROOT/'缓存/关键帧'
MODEL=ROOT/'模型/ChineseCLIP'
def connect():
    DB.parent.mkdir(exist_ok=True,parents=True)
    CACHE.mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(DB,timeout=60)
    db.executescript("""pragma journal_mode=WAL;
    create table if not exists errors(path text primary key, reason text);
    create table if not exists files(path text primary key, id text, size integer,mtime integer,info text);
    create table if not exists frames(id text primary key,version text,data text);
    create table if not exists vectors(key text primary key,vec blob);
    create table if not exists ranges(id text primary key, start_ms integer);
    create table if not exists picks(id text primary key, file text);
    create table if not exists overrides(id text, file text, shot text, subject text,primary key(id,file));
    create table if not exists notes(id text primary key, star integer default 0, skip integer default 0, memo text default '');
    """)
    return db
def run(*cmd):
    return sp.check_output(cmd,stderr=sp.PIPE,creationflags=getattr(sp,'CREATE_NO_WINDOW',0),timeout=120)
def identify(p):
    h=hashlib.sha256()
    with p.open('rb') as file:
        for block in iter(lambda:file.read(4194304),b''): h.update(block)
    return h.hexdigest()
def probe(p):
    st=p.stat()
    x=json.loads(run('ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)))
    t=x['format'].get('tags',{})
    v=next(s for s in x['streams'] if s['codec_type']=='video' and not s.get('disposition',{}).get('attached_pic'))
    w,h=v['width'],v['height']
    if any(int(i.get('rotation',0))%180 for i in v.get('side_data_list',[])):w,h=h,w
    cam=t.get('encoder','')
    if 'dji' not in cam.lower():cam=t.get('com.dji.camera.CameraModel',t.get('model','未知'))
    cam=re.sub('Osmo(?=[A-Z])','Osmo ',cam)
    cam=re.sub(r'(Pocket|Action)(\d)',r'\1 \2',cam)
    mode=t.get('com.dji.camera.ColorGammaSxS','待确认')
    m=re.search(r'DJI_(\d{4})(\d\d)(\d\d)(\d\d)(\d\d)(\d\d)',p.name)
    date='{}-{}-{} {}:{}:{}'.format(*m.groups()) if m else t.get('creation_time','未知')
    info=dict(name=p.name,album=p.parent.name,date=date,utc=t.get('creation_time'),camera=cam,mode=mode,lens=t.get('com.dji.camera.LensType',''),w=w,h=h,duration=float(v.get('duration',x['format']['duration'])),fps=round(float(Fraction(v['avg_frame_rate'] if v['avg_frame_rate']!='0/0' else v['r_frame_rate'])),3),codec=v['codec_name'],pix=v['pix_fmt'],audio=any(s['codec_type']=='audio' for s in x['streams']))
    return str(p),identify(p),st.st_size,st.st_mtime_ns,json.dumps(info,ensure_ascii=False)
def progress(rows, total, low=0, high=100):
    last = low
    for i, row in enumerate(rows, 1):
        yield row
        pct = low + (high-low)*i//total
        if pct != last:
            print('PROGRESS', pct, flush=True)
            last = pct
    if last != high:
        print('PROGRESS', high, flush=True)


def scan(folder):
    db=connect()
    old={p:(s,t) for p,s,t in db.execute('select path,size,mtime from files')}
    paths=[p for p in sorted(folder.resolve().rglob('*')) if p.suffix.lower() in {'.mp4','.mov','.m4v','.mkv'} and p.is_file()]
    todo=[p for p in paths if old.get(str(p))!=(p.stat().st_size,p.stat().st_mtime_ns)]
    print('files',len(paths),'new or changed',len(todo),flush=True)
    def safe(p):
        try:return probe(p)
        except Exception as e:
            reason=getattr(e,'stderr',b'').decode('utf8','replace') or str(e)
            return str(p),'缺少 moov 索引，无法读取' if 'moov atom not found' in reason else reason[:240]
    with ThreadPoolExecutor(3) as pool:
        for i,row in enumerate(progress(pool.map(safe,todo),len(todo))):
            if len(row)==2:
                db.execute('insert or replace into errors values(?,?)',row)
                db.execute('delete from files where path=?',row[:1])
                print('FAILED',row,flush=True)
            else:
                db.execute('delete from errors where path=?',row[:1])
                db.execute('insert or replace into files values(?,?,?,?,?)',row)
            if i%10==0: db.commit();print(i+1,flush=True)
    db.commit()
    db.close()
if __name__=='__main__':scan(Path(sys.argv[1]))
