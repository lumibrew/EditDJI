from frames import *
from functools import lru_cache
import threading
sys.path.insert(0,str(ROOT/'模型/runtime'))
HASH='a2c2849329eafb24100acec5a9421a39f8cb445296444c5c98855b69e5e7a751'
lock=threading.Lock()
@lru_cache(1)
def engine():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    model=MODEL/'clip.onnx'
    if identify(model)!=HASH:raise ValueError('ChineseCLIP checksum mismatch')
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=min(os.cpu_count() or 4,6)
    opts.inter_op_num_threads=1
    sess=ort.InferenceSession(str(model),sess_options=opts,providers=['CPUExecutionProvider'])
    tokenizer=Tokenizer.from_file(str(MODEL/'tokenizer.json'))
    tokenizer.enable_truncation(max_length=52)
    return sess,tokenizer
def encode(files=None,text='风景'):
    session,tok=engine()
    ids=np.asarray([tok.encode(text).ids],dtype=np.int64)
    if files:
        imgs=[]
        for name in files:
            with Image.open(CACHE/name) as im:
                imgs.append(np.asarray(im.convert('RGB').resize((224,224),Image.Resampling.BICUBIC),dtype=np.float32))
        data=((np.array(imgs)/255-[.48145466,.4578275,.40821073])/[.26862954,.26130258,.27577711]).transpose(0,3,1,2).astype('f')
    else:data=np.zeros((1,3,224,224),'f')
    args=dict(input_ids=ids,attention_mask=np.ones_like(ids),token_type_ids=np.zeros_like(ids),pixel_values=data)
    name='image_embeds' if files else 'text_embeds'
    vectors=session.run([name],{x.name:args[x.name] for x in session.get_inputs()})[0]
    return vectors/np.maximum(np.linalg.norm(vectors,axis=-1,keepdims=True),1e-8)
def index():
    db=connect()
    keys={r[0] for r in db.execute("select key from vectors where key like 'cclip1:%'")}
    todo=[f['file'] for data, in db.execute('select data from frames') for f in json.loads(data) if 'cclip1:'+f['file'] not in keys]
    print('new embeddings',len(todo),flush=True)
    for i in progress(range(0,len(todo),8),(len(todo)+7)//8):
        names=todo[i:i+8]
        features=encode(names)
        assert len(features)==len(names)
        db.executemany('insert or replace into vectors values (?,?)',[('cclip1:'+name,vec.astype('f').tobytes()) for name,vec in zip(names,features)])
        db.commit()
        if i%80==0:print(i,flush=True)
    db.close()
def rank(q):
    with lock:
        text=encode(text=q)[0]
    db=connect()
    vecs={k:np.frombuffer(b,'f') for k,b in db.execute("select key,vec from vectors where key like 'cclip1:%'")}
    best={}
    for id,s in db.execute('select id,data from frames'):
        for j,f in enumerate(json.loads(s)):
            v=vecs.get('cclip1:'+f['file'])
            if v is None:continue
            sim=float(v@text)
            if id not in best or best[id][0]>-sim:best[id]=[-sim,j]
    db.close()
    return best
if __name__=='__main__':index()
