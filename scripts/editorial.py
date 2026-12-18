"""Explainable, local edit suggestions. Scores are heuristics, not human ratings."""
from catalog import progress, connect, CACHE, MODEL, DB, json, hashlib
from PIL import Image
import numpy as np
from functools import lru_cache

VERSION='edit5'
SUBJECTS={
 '人物':['人的半身自拍照','人物面部肖像','一个人在风景中摆姿势'],
 '自然':['自然风景摄影','美丽的天空海洋草地','湖泊山川树林的照片'],
 '街景':['城市街道上的车辆','城市夜景和霓虹灯','城市天际线'],
 '建筑':['建筑摄影','屋顶和门楼的建筑细节'],
 '交通':['从机舱窗口看飞机的机翼','船只停泊的港口','一辆自行车'],
 '动物':['动物特写','宠物小鸟的照片'],
 '美食':['食物特写','餐桌上的饭菜'],
 '物件':['静物细节特写','近距离拍摄的物体'],
 '植物':['花朵特写','草丛里的野花和蒲公英','植物的绿叶和藤蔓']}
SHOTS={'远景':['远处的风景和天空地平线','辽阔的自然风光全景'],
       '全景':['整体环境和完整的建筑','能看到全身和背景的照片'],
       '中景':['半身人物照','人物上半身和环境'],
       '近景':['人像摄影胸部以上的自拍','近距离拍摄的主体'],
       '特写':['脸部特写','局部细节特写']}
def score(v):return int(np.clip(round(float(v)),0,100))
@lru_cache(1)
def prompts():
    from chinese_clip import encode
    def bank(groups):
        a=np.stack([np.mean([encode(text=t)[0] for t in texts],axis=0) for texts in groups.values()])
        return list(groups),a/np.linalg.norm(a,axis=1,keepdims=True)
    return bank(SUBJECTS),bank(SHOTS)
def classify(vec,tags):
    if vec is None:return '未分类','未分类'
    (names,sub),(shots,shot)=prompts()
    a=sub@vec
    if '自拍' in tags:a[0]+=.018
    if '建筑' in tags:a[3]+=.013
    if '街道' in tags:a[2]+=.013
    if '飞机' in tags:a[4]+=.025
    if set(tags)&{'花草','植物','蒲公英'}:a[-1]+=.05
    subject=names[np.argmax(a)]
    b=shot@vec
    options={'自然':[0,1,4],'人物':[1,2,3,4],'街景':[0,1,3],'建筑':[0,1,3,4]}.get(subject,[1,3,4])
    return subject,shots[max(options,key=lambda k:b[k])]
def metrics(f):
    with Image.open(CACHE/f['file']) as im:
        rgb=np.asarray(im.convert('RGB').resize((144,90)),float)/255
    y=rgb@np.array([.299,.587,.114])
    sat=rgb.max(2)-rgb.min(2)
    exposure=score(99-170*np.mean((y<.035)|(y>.978))-140*max(0,abs(y.mean()-.5)-.22))
    contrast=score(97-240*max(0,.145-y.std())-150*max(0,y.std()-.27))
    color=score(48+min(45,175*sat.mean())-100*max(0,sat.mean()-.47)+min(5,35*sat.std()))
    detail=score(24+70*(1-np.exp(-f['sharp']/6.8)))
    energy=np.hypot(*np.gradient(y))
    # Edge-weighted centre of mass and clutter near the perimeter.
    rows,cols=np.indices(y.shape)
    edge=(rows<7)|(rows>=83)|(cols<11)|(cols>=133)
    x=(cols*energy).sum()/(energy.sum()+1e-7)/144
    h=(rows*energy).sum()/(energy.sum()+1e-7)/90
    balance=score(99-70*abs(x-.5)-56*abs(h-.5)-130*energy[edge].mean()-130*max(0,energy.mean()-.04))
    return dict(exposure=exposure,detail=detail,balance=balance,color=color,contrast=contrast)
def window(f,seconds,m):
    if seconds<3 or not m:return {}
    start=max(0,min(f['t']-1.5,seconds-3))
    start=int(start*1000)/1000
    i=round(start*4)
    dif=np.array(m['diff'][i:i+11])
    sharp=np.array(m['detail'][i:i+12])
    if len(dif)<10:return {}
    variation=np.percentile(dif,90)
    still=score(100-1.6*variation-1.1*max(0,dif.max()-np.median(dif))-min(16,sharp.std()*3))
    live=score(.45*f['beauty']+.2*f['quality']+.35*still-12*(dif.mean()<1.2)-12*(abs(f['t']-start-1.5)>.4))
    return dict(start=start,stop=round(start+3,3),steady=still,live=live)
def analyze():
    db=connect()
    db.execute('create table if not exists edits(id text primary key, revision text, data text)')
    vecs={k[7:]:np.frombuffer(v,'f') for k,v in db.execute("select key,vec from vectors where key like 'cclip1:%'")}
    tags={}
    for p in DB.parent.glob('*代表帧标签.json'):tags.update(json.loads(p.read_text(encoding='utf8')))
    rows=db.execute('select id,info,frames.data,motion4.data,revision from files join frames using(id) left join motion4 using(id) left join edits using(id) group by id').fetchall()
    count=0
    for uid,info,frames,motion,old in progress(rows,len(rows),70,100):
        fs=json.loads(frames)
        data=json.loads(info)
        t=tags.get(uid,[])
        rev=hashlib.sha256((VERSION+frames+str(motion)+str(t)+str([f['file'] in vecs for f in fs])).encode()).hexdigest()
        if rev==old:continue
        m=json.loads(motion) if motion else None
        out=[]
        for f in fs:
            sub,shot=classify(vecs.get(f['file']),t)
            x=metrics(f)
            beauty=score(.32*x['balance']+.3*x['color']+.2*x['contrast']+.18*x['exposure'])
            quality=score(.55*x['detail']+.45*x['exposure'])
            v=dict(file=f['file'],subject=sub,shot=shot,beauty=beauty,quality=quality,**x)
            v.update(window(dict(f,**v),data['duration'],m))
            out.append(v)
        db.execute('insert or replace into edits values(?,?,?)',(uid,rev,json.dumps(out,ensure_ascii=False)))
        count+=1
    db.commit()
    db.close()
    print('Updated edit suggestions',count)
def attach(db,items):
    if not db.execute("select 1 from sqlite_master where name='edits'").fetchone():return
    vectors={k[7:]:np.frombuffer(v,'f') for k,v in db.execute("select key,vec from vectors where key like 'cclip1:%'")}
    # The first 24 RGB cells of each visual descriptor are centered at .45.
    palette={}
    for key,raw in db.execute("select key,substr(vec,1,288) from vectors where key like 'visual1:%'"):
        if len(raw)==288:
            rgb=np.frombuffer(raw,'f').reshape(24,3).mean(0)+.45
            palette[key.rsplit(':',1)[-1]]=np.rint(rgb*255).astype(int).tolist()
    for uid,raw in db.execute('select id,data from edits'):
        if uid not in items:continue
        x=items[uid]
        known={f['file']:f for f in json.loads(raw)}
        for f in x['frames']:
            f.update(known.get(f['file'],{}))
            if f['file'] in palette:f['rgb']=palette[f['file']]
        def rank(f):return .53*f.get('beauty',0)+.27*f.get('quality',0)+.2*f.get('steady',0)
        x['best']=max(range(len(x['frames'])),key=lambda j:rank(x['frames'][j]),default=0)
        x['group']=uid
    for uid,file,shot,subject in db.execute('select id,file,shot,subject from overrides'):
        if uid in items:
            for f in items[uid]['frames']:
                if f['file']==file:f.update(shot=shot,subject=subject,corrected=True)
    # Group by activity, visual proximity and subject. Never auto-delete a clip.
    groups={}
    for x in sorted(items.values(),key=lambda x:x['date']):
        if not x['frames'] or 'best' not in x:continue
        f=x['frames'][x['best']]
        v=vectors.get(f['file'])
        if v is None:continue
        pool=groups.setdefault((x['album'],f.get('subject')),[])
        sim,g=max(((float(v@u),g) for u,g in pool),default=(0,None))
        if sim>=.94:x['group']=g
        else:pool.append((v,x['id']))
if __name__=='__main__':analyze()
