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
    create table if not exists folders(path text primary key,recursive integer not null);
    create table if not exists error_stats(path text primary key,size integer,mtime integer);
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
# DJI's first djmd packet contains a protobuf stream descriptor. Only read
# the documented camera fields, never infer log from bit depth or BT.709.
def fields(b):
    i=0
    def number():
        nonlocal i
        v=0
        for shift in range(0,70,7):
            c=b[i]
            i+=1
            v|=(c&127)<<shift
            if c<128:return v
        raise ValueError
    out={}
    while i<len(b):
        tag=number()
        k,w=divmod(tag,8)
        if not k:raise ValueError
        if w==0:out[k]=number()
        elif w in (1,2,5):
            n=number() if w==2 else 8 if w==1 else 4
            if n>len(b)-i:raise ValueError
            if w==2:out[k]=b[i:i+n]
            i+=n
        else:raise ValueError
    return out

def packet_mode(packet):
    try:
        meta=fields(packet)
        schema=fields(fields(meta[1])[1])[1]
        stream=fields(meta[2])
        if schema==b'dvtm_osmo_pocket_4.proto':
            color=fields(stream[2])[3]
        elif schema in (b'dvtm_PP-101.proto',b'dvtm_ac206.proto'):
            color=stream[4]
        else:return
        value=0 if color==b'' else fields(color)[1]
        return {0:'Rec.709',2:'D-Log',9:'Rec.2100 HLG',19:'D-Log M',22:'D-Log2'}.get(value)
    except (KeyError,IndexError,TypeError,ValueError):
        return


def read_mode(p):
    try:
        b=run('ffmpeg','-v','error','-i',str(p),'-map','0:d:0','-frames:d','1','-c','copy','-f','data','-')
        return packet_mode(b)
    except (OSError,sp.SubprocessError):
        return None


def upgrade_profiles(db,paths):
    pending=[]
    for path,size,mtime,raw in db.execute("select path,size,mtime,info from files where info like '%待确认%'"):
        p=Path(path)
        info=json.loads(raw)
        if (p not in paths or info['mode']!='待确认' or 'dji' not in info['camera'].lower()
                or info.get('profileChecked') or not p.is_file()):continue
        st=p.stat()
        if (size,mtime)==(st.st_size,st.st_mtime_ns):pending.append((p,info))
    with ThreadPoolExecutor(4) as pool:
        for (p,info),mode in zip(pending,pool.map(read_mode,(p for p,_ in pending))):
            info['profileChecked']=True
            if mode:info.update(mode=mode,profileSource='djmd')
            db.execute('update files set info=? where path=?',(json.dumps(info,ensure_ascii=False),str(p)))
    db.commit()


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
    mode=t.get('com.dji.camera.ColorGammaSxS') or '待确认'
    source='tag'
    if mode=='待确认' and any(s.get('codec_tag_string')=='djmd' for s in x['streams']):
        mode=read_mode(p) or mode
        source='djmd'
    if re.sub(r'[-_ ]','',mode.lower())=='dlogm':mode='D-Log M'
    m=re.search(r'(?i)DJI_(\d{4})(\d\d)(\d\d)(\d\d)(\d\d)(\d\d)',p.name)
    date='{}-{}-{} {}:{}:{}'.format(*m.groups()) if m else (t.get('com.apple.quicktime.creationdate') or t.get('creation_time') or v.get('tags',{}).get('creation_time') or '未知')
    info=dict(name=p.name,album=p.parent.name,date=date,utc=t.get('creation_time'),camera=cam,mode=mode,lens=t.get('com.dji.camera.LensType',''),w=w,h=h,duration=float(v.get('duration',x['format']['duration'])),fps=round(float(Fraction(v['avg_frame_rate'] if v['avg_frame_rate']!='0/0' else v['r_frame_rate'])),3),codec=v['codec_name'],pix=v['pix_fmt'],audio=any(s['codec_type']=='audio' for s in x['streams']))
    if mode!='待确认':info['profileSource']=source
    info['profileChecked']=True
    uid=identify(p)
    now=p.stat()
    if (st.st_size,st.st_mtime_ns)!=(now.st_size,now.st_mtime_ns):raise ValueError('文件正在拷贝')
    return str(p),uid,st.st_size,st.st_mtime_ns,json.dumps(info,ensure_ascii=False)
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


EXTENSIONS={'.mp4','.mov','.m4v','.mkv'}


def inventory(folder,recursive):
    def fail(exc):
        raise exc
    if not folder.is_dir() or folder.parent==folder:
        raise ValueError('请选择在线的活动文件夹')
    result={}
    for parent,dirs,files in os.walk(folder,onerror=fail):
        if not recursive:dirs.clear()
        for name in files:
            path=Path(parent)/name
            if path.suffix.lower() not in EXTENSIONS or path.is_symlink():continue
            st=path.stat()
            result[str(path)]=(st.st_size,st.st_mtime_ns)
    return result


def known_files(db,folder,recursive):
    def inside(p):
        return p.parent==folder or (recursive and p.is_relative_to(folder))
    files={p:(s,t) for p,s,t in db.execute('select path,size,mtime from files') if inside(Path(p))}
    for p,s,t in db.execute('select path,size,mtime from errors left join error_stats using(path)'):
        if inside(Path(p)):
            if s is None and Path(p).is_file():
                st=Path(p).stat()
                s,t=st.st_size,st.st_mtime_ns
                db.execute('insert or ignore into error_stats values(?,?,?)',(p,s,t))
            files.setdefault(p,(s,t))
    return files


def folders():
    db=connect()
    try:
        roots={Path(p):bool(r) for p,r in db.execute('select path,recursive from folders')}
        for p, in db.execute('select path from files union select path from errors'):
            roots.setdefault(Path(p).parent,False)
        return {p:r for p,r in roots.items() if p!=p.parent and not any(roots.get(a) for a in p.parents)}
    finally:db.close()


def changes():
    db=connect()
    reports=[]
    try:
        for root,recursive in folders().items():
            try:
                now=inventory(root,recursive)
                old=known_files(db,root,recursive)
            except (OSError,ValueError):
                continue  # Unavailable folders are never treated as empty.
            added=now.keys()-old.keys()
            removed=old.keys()-now.keys()
            changed={p for p in now.keys()&old.keys() if old[p]!=now[p]}
            delta=sorted((p,now.get(p)) for p in added|changed|removed)
            reports.append(dict(folder=str(root),name=root.name,recursive=recursive,
                added=len(added),removed=len(removed),changed=len(changed),
                token=hashlib.sha256(repr(delta).encode()).hexdigest()[:16] if delta else '',
                settling=any(time.time_ns()-now[p][1]<8_000_000_000 for p in added|changed)))
        db.commit()
        return reports
    finally:db.close()


def scan(folder,recursive=True):
    db=connect()
    folder=folder.resolve()
    found=inventory(folder,recursive)
    old=known_files(db,folder,recursive)
    db.execute('insert or replace into folders values(?,?)',(str(folder),int(recursive)))
    paths=sorted(Path(p) for p in found)
    failed={p for p, in db.execute('select path from errors')}
    todo=[p for p in paths if old.get(str(p))!=found[str(p)] or str(p) in failed]
    upgrade_profiles(db,set(paths)-set(todo))
    print('files',len(paths),'new or changed',len(todo),flush=True)
    def safe(p):
        try:return probe(p)
        except Exception as e:
            reason=getattr(e,'stderr',b'').decode('utf8','replace') or str(e)
            return str(p),'缺少 moov 索引，无法读取' if 'moov atom not found' in reason else reason[:240]
    with ThreadPoolExecutor(3) as pool:
        for i,row in enumerate(progress(pool.map(safe,todo),len(todo))):
            if len(row)==2:
                db.execute('insert or replace into error_stats values(?,?,?)',(row[0],*found[row[0]]))
                db.execute('insert or replace into errors values(?,?)',row)
                db.execute('delete from files where path=?',row[:1])
                print('FAILED',row,flush=True)
            else:
                db.execute('delete from error_stats where path=?',row[:1])
                db.execute('delete from errors where path=?',row[:1])
                db.execute('insert or replace into files values(?,?,?,?,?)',row)
            if i%10==0: db.commit();print(i+1,flush=True)
    if folder.is_dir():
        for p in old.keys()-found.keys():
            if not Path(p).exists():
                for table in ('files','errors','error_stats'):
                    db.execute(f'delete from {table} where path=?',(p,))
    db.commit()
    db.close()
if __name__=='__main__':scan(Path(sys.argv[1]))
