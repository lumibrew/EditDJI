from frames import *
def feature(file):
    with Image.open(CACHE/file) as im:
        a=np.array(im.resize((48,32)),np.float32)/255
        layout=a.reshape(4,8,6,8,3).mean((1,3))
        hist=np.histogramdd(a.reshape(-1,3),bins=6,range=[(0,1)]*3)[0]
        edges=np.abs(np.diff(a.mean(2),axis=0,prepend=0)).reshape(4,8,6,8).mean((1,3))
        return np.concatenate([layout.ravel()-.45,3*np.sqrt(hist.ravel()/1536),edges.ravel()*3]).astype('f')
def build(low=0, high=100):
    db=connect()
    keys={r[0] for r in db.execute('select key from vectors')}
    todo=[('visual1:'+v+':'+f['file'],f['file']) for v,s in db.execute('select version,data from frames') for f in json.loads(s)]
    todo=[(k,f) for k,f in todo if k not in keys]
    print('new descriptors',len(todo))
    for k,f in progress(todo,len(todo),low,high):
        db.execute('insert or replace into vectors values (?,?)',(k,feature(f).tobytes()))
    db.commit()
    db.close()
def search(q):
    db=connect()
    V={k:np.frombuffer(v,'f') for k,v in db.execute("select key,vec from vectors where key like 'visual1:%'")}
    rows=[(id,j,V[k]) for id,v,data in db.execute('select id,version,data from frames') for j,f in enumerate(json.loads(data)) if (k:='visual1:'+v+':'+f['file']) in V]
    id,j=q.split(':')
    target=next(vec for i,n,vec in rows if i==id and n==int(j))
    matches={}
    for i,n,vec in rows:
        dist=float(np.linalg.norm(vec-target))
        if i not in matches or dist<matches[i][0]:matches[i]=[dist,n]
    return matches
if __name__=='__main__':build()
