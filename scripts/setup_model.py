"""Download only the optional model and tokenizer. No media is accessed."""
from pathlib import Path
import hashlib,urllib.request,shutil
base='https://huggingface.co/Xenova/chinese-clip-vit-base-patch16/resolve/f26904860903e70e050b8f48255e5f48401816e9/'
root=Path(__file__).resolve().parents[1]/'模型/ChineseCLIP'
assets=[
 ('tokenizer.json','tokenizer.json','7dfbf1966ebf99d471c3796e9b457329d2b2182b817e144f1e904b957745c839'),
 ('onnx/model_quantized.onnx','clip.onnx','a2c2849329eafb24100acec5a9421a39f8cb445296444c5c98855b69e5e7a751')]
def digest(path):
    with path.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def setup():
    root.mkdir(exist_ok=True,parents=True)
    for source,name,expected in assets:
        dest=root/name
        if dest.exists():
            if digest(dest)!=expected:raise ValueError('Existing file has an unexpected hash: '+name)
            continue
        tmp=dest.with_suffix('.tmp')
        with urllib.request.urlopen(base+source,timeout=120) as resp,tmp.open('wb') as f:
            shutil.copyfileobj(resp,f)
        if digest(tmp)!=expected:raise ValueError('Download checksum failed: '+name)
        tmp.replace(dest)
    print('ChineseCLIP ready')
if __name__=='__main__':setup()
