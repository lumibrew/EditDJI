from semantic import *
def enrich():
    os.chdir(ROOT)
    db=connect()
    V={k:np.frombuffer(v,'f') for k,v in db.execute("select key,vec from vectors where key like 'visual1:%'")}
    rows={r[0]:r for r in db.execute('select f.id,path,info,version,data from files f join frames using(id)') if Path(r[1]).exists()}
    def enrich_row(row):
        id,path,s,ver,data=row
        fs=json.loads(data)
        if fs[0].get('scanned'):return
        def vec(f):return V['visual1:'+ver+':'+f['file']]
        extra=[]
        for i,(a,b) in enumerate(zip(fs,fs[1:])):
            delta=float(np.linalg.norm(vec(a)-vec(b)))
            b['change']=round(delta,2)
            if delta>2.4 and b['t']-a['t']>1:extra.append((100+i,round((a['t']+b['t'])/2,3)))
        mid=fs[len(fs)//2]
        for f in fs:f['anchor']=f is mid
        if extra:
            fs+=sample(row,extra)
            fs.sort(key=lambda f:f['t'])
        fs[0]['scanned']=True
        return json.dumps(fs),id
    with ThreadPoolExecutor(4) as pool:
        for r in progress(pool.map(enrich_row,rows.values()),len(rows),30,85):
            if r:db.execute('update frames set data=? where id=?',r);db.commit()
    db.close()
if __name__=='__main__':
    build()
    enrich()
    build()
