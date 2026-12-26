from frames import *
import import_job,math,storage,sqlite3
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
import tempfile,traceback,webbrowser
PORT=18761
def library(ids=None):
    db=connect()
    items={}
    tags={}
    for file in DB.parent.glob('*代表帧标签.json'):tags.update(json.loads(file.read_text(encoding='utf8')))
    errors=[] if ids is not None else [dict(name=Path(p).name,album=Path(p).parent.name,reason=r) for p,r in db.execute('select path,reason from errors') if Path(p).exists()]
    for path,id,size,info,data,star,skip,memo in db.execute('select path,id,size,info,data,star,skip,memo from files left join frames using(id) left join notes using(id)'):
        if ids is not None and id not in ids:continue
        if not Path(path).exists():
            errors.append(dict(name=Path(path).name,album=Path(path).parent.name,reason='原片离线'))
            continue
        if id in items:
            items[id]['copies']+=1
            continue
        x=json.loads(info)
        l=lut(x)
        frames=json.loads(data or '[]')
        items[id]=dict(**x,id=id,tags=tags.get(id,[]),size=size,frames=frames,star=star or 0,skip=skip or 0,memo=memo or '',copies=1,lut=l.name if l else '')
    from editorial import attach
    attach(db,items)
    for uid,file in db.execute('select id,file from picks'):
        if uid in items:items[uid]['pick']=file
    for uid,ms in db.execute('select id,start_ms from ranges'):
        if uid in items:items[uid]['startMs']=ms
    clip=(MODEL/'clip.onnx').is_file() and bool(db.execute("select 1 from vectors where key like 'cclip1:%' limit 1").fetchone())
    db.close()
    return dict(clip=clip,items=sorted(items.values(),key=lambda i:i['date']),errors=errors)
def preview(id,j,live=False,still=False,ms=None,full=False):
    db=connect()
    path,info,data=next(r for r in db.execute('select path,info,data from files join frames using(id) where id=?',(id,)) if Path(r[0]).exists())
    db.close()
    x=json.loads(info)
    t=json.loads(data)[j]['t']
    if ms is not None:
        ms=max(0,min(int(ms),math.floor(x['duration']*1000)-3000))
        t=ms/1000+1.5
    if still:
        return run('ffmpeg','-v','error','-ss',str(t),'-i',path,'-frames:v','1','-vf',filters(x,1600),'-q:v','2','-f','image2pipe','-vcodec','mjpeg','-')
    start=max(0,min(t-2,x['duration']-6))
    if live:
        if x['duration']<3:raise ValueError('short')
        start=int(max(0,min(t-1.5,x['duration']-3))*1000)/1000
    if full:start=0
    elif live and ms is not None:start=ms/1000
    vf=('fps=30:start_time=0:eof_action=pass,' if live else 'fps=25,')+filters(x,960).replace('flags=area','flags=fast_bilinear')
    args=['-ss',str(start),'-i',path,'-t','3' if live else '6','-map','0:v:0','-map','0:a:0?','-vf',vf,'-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-movflags','frag_keyframe+empty_moov','-f','mp4','-']
    if full:del args[4:6]  # discard -t and the preview duration
    def transcode(argv):
        try:return run('ffmpeg','-v','error','-hwaccel','cuda',*argv)
        except sp.CalledProcessError:return run('ffmpeg','-v','error',*argv)
    if not live and not full:return transcode(args)
    # A seekable MP4 lets the muxer account for AAC priming in its edit list.
    with tempfile.TemporaryDirectory() as folder:
        dest=Path(folder)/'preview.mp4'
        transcode(args[:args.index('-movflags')]+['-movflags','+faststart',str(dest)])
        return dest.read_bytes()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,data,mime='application/json',code=200):
        if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','private, max-age=1800' if mime=='image/jpeg' else 'no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.headers.get('Host') not in (f'127.0.0.1:{PORT}',f'localhost:{PORT}'):return self.send_error(403)
        u=urlparse(self.path)
        a=parse_qs(u.query)
        try:
            if u.path=='/':return self.send((ROOT/'scripts/index.html').read_bytes(),'text/html; charset=utf-8')
            if u.path=='/changes':return self.send(changes() if not import_job.lock.locked() else [])
            if u.path=='/progress':return self.send(import_job.state.copy())
            if u.path in ('/app.js','/locale.js','/brief.js','/delivery.js','/workspace.js','/style.css'):
                return self.send((ROOT/'scripts'/u.path[1:]).read_bytes(),('text/javascript' if u.path.endswith('.js') else 'text/css')+'; charset=utf-8')
            if u.path=='/still':return self.send(preview(a['id'][0],int(a['j'][0]),still=True,ms=a.get('ms',[None])[0]),'image/jpeg')
            if u.path=='/storage':return self.send(storage.manage())
            if u.path=='/library':return self.send(library())
            if u.path=='/clip':
                from chinese_clip import rank
                return self.send(rank(a['q'][0][:100]))
            if u.path=='/search':
                from semantic import search
                return self.send(search(a['q'][0][:100]))
            if re.fullmatch(r'/img/[0-9a-f]{24}_[0-9]+\.jpg',u.path):return self.send((CACHE/u.path[5:]).read_bytes(),'image/jpeg')
            if u.path=='/preview':return self.send(preview(a['id'][0],int(a['j'][0]),live='live' in a,ms=a.get('ms',[None])[0],full='full' in a),'video/mp4')
            self.send_error(404)
        except (ConnectionAbortedError,ConnectionResetError,BrokenPipeError):pass
        except Exception:
            traceback.print_exc()
            self.send(dict(error=True),code=500)
    def do_POST(self):
        if self.headers.get('Host') not in (f'127.0.0.1:{PORT}',f'localhost:{PORT}') or self.headers.get('Origin')!='http://'+self.headers.get('Host','') or self.headers.get('Content-Type')!='application/json':return self.send_error(403)
        if self.path in ('/make-live','/handoff'):
            import delivery
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=8*1024*1024:
                    raise ValueError('内容过大，请缩小贴纸或选片范围')
                data=json.loads(self.rfile.read(size))
                if self.path=='/handoff':
                    return self.send(delivery.handoff(data))
                return self.send(*delivery.export(data))
            except (ValueError, FileNotFoundError) as e:
                return self.send(dict(message=str(e)),code=400)
            except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                return
            except Exception:
                traceback.print_exc()
                return self.send(dict(message='处理失败，请检查原片、贴纸和 FFmpeg，或换一个区间'),code=400)
        x=json.loads(self.rfile.read(min(8192,int(self.headers['Content-Length']))))
        if self.path=='/storage':
            if not isinstance(x,dict):return self.send_error(400)
            try:return self.send(storage.manage(x))
            except (ValueError,OSError,sqlite3.Error):return self.send_error(400)
        if self.path=='/sync-folder':
            for item in changes():
                if (item['folder']==x.get('folder') and item['token'] and item['token']==x.get('token')
                        and not item['settling']):
                    return self.send(dict(started=import_job.start(item['folder'],item['recursive'])))
            return self.send(dict(started=False))
        if self.path=='/import':
            return self.send(dict(started=import_job.start(x.get('folder',''))))
        db=connect()
        if self.path=='/correct':
            from editorial import SUBJECTS,SHOTS
            if x['subject'] in SUBJECTS and x['shot'] in SHOTS:
                db.execute('insert or replace into overrides values (?,?,?,?)',(x['id'],x['file'],x['shot'],x['subject']))
            else:db.execute('delete from overrides where id=? and file=?',(x['id'],x['file']))
            db.commit()
        elif self.path=='/note':
            if x.get('startMs') is not None and x['star']:
                ms=int(x['startMs'])
                row=db.execute('select info from files where id=?',(x['id'],)).fetchone()
                if not row or ms<0 or ms+3000>round(json.loads(row[0])['duration']*1000,5):
                    db.close()
                    return self.send_error(400)
                db.execute('insert or replace into ranges values(?,?)',(x['id'],ms))
            elif 'startMs' in x or not x['star']:
                db.execute('delete from ranges where id=?',(x['id'],))
            if x.get('pick') and x['star']:
                db.execute('insert or replace into picks values(?,?)',(x['id'],x['pick']))
            elif not x['star']:
                db.execute('delete from picks where id=?',(x['id'],))
            db.execute('insert or replace into notes values (?,?,?,?)',(x['id'],int(x['star']),int(x['skip']),x['memo'][:500]))
            db.commit()
        elif self.path=='/locate':
            p=next(p for p, in db.execute('select path from files where id=?',(x['id'],)) if Path(p).is_file())
            sp.Popen(['explorer.exe','/select,',p])
        else:return self.send_error(404)
        db.close()
        self.send(dict(ok=True))
if __name__=='__main__':
    os.chdir(ROOT)
    url=f'http://127.0.0.1:{PORT}/'
    try:server=ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
    except OSError:
        if '--open' in sys.argv:webbrowser.open(url)
        else:raise
    else:
        if '--open' in sys.argv:webbrowser.open(url)
        try:storage.cleanup()
        except (OSError,ValueError,sqlite3.Error):traceback.print_exc()
        print(url,flush=True)
        server.serve_forever()

