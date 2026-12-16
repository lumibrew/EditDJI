from server import *
from collections import Counter
import tempfile
def verify():
    db=connect()
    assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
    v=set(k for k, in db.execute('select key from vectors'))
    items=library()
    cache=0
    total=0
    for x in items['items']:
        row=db.execute('select version from frames where id=?',(x['id'],)).fetchone()
        assert row and x['frames'] and row[0]!='partial',x['name']
        assert sum(f.get('anchor',False) for f in x['frames'])==1
        last=-1
        for f in x['frames']:
            if 'beauty' in f:
                assert 0<=f['beauty']<=100 and 0<=f['quality']<=100
            if 'live' in f:
                assert 0<=f['live']<=100 and 0<=f['start'] and f['stop']<=x['duration']+1e-6
                assert abs(f['stop']-f['start']-3)<1e-6
            path=CACHE/f['file']
            assert last<f['t']<x['duration']
            last=f['t']
            assert 'visual1:'+row[0]+':'+f['file'] in v
            if items['clip']:assert 'cclip1:'+f['file'] in v
            with Image.open(path) as im:im.verify()
            cache+=path.stat().st_size
            total+=1
    print('files',len(items['items']),'errors',len(items['errors']),'frames',total,'bytes',cache)
    print(Counter((x['camera'],x['mode']) for x in items['items']))
    print('duration',sum(x['duration'] for x in items['items']))
    print('full hash matches',sum(x['copies']-1 for x in items['items']))
    checked=set()
    for x in items['items']:
        matched=lut(x)
        if matched and matched not in checked:
            run('ffmpeg','-v','error','-f','lavfi','-i','color=gray:s=160x90','-frames:v','1','-vf',filters(x),'-f','null','-')
            checked.add(matched)
    print('Matching LUTs verified',len(checked))
    for mode in set(x['mode'] for x in items['items']):
        i=next(x for x in items['items'] if x['mode']==mode)
        assert b'ftyp' in preview(i['id'],0)[:50]
        print('preview OK',mode)
if __name__=='__main__':
    os.chdir(ROOT)
    verify()
