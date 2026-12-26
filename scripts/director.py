"""Build reference-only inspiration pages. Never decode or display personal media."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def label(obj,key,limit=120):
    v = obj[key]
    if not isinstance(v,str) or not v.strip() or len(v)>limit:
        raise ValueError(key)
    return v.strip()


def link(obj,key):
    value = label(obj,key,1500)
    u = urlsplit(value)
    if (u.scheme!='https' or not u.hostname or '.' not in u.hostname or u.username is not None
            or u.port not in (443,None) or '\\' in value or any(ord(c)<32 for c in value)):
        raise ValueError('Expected public HTTPS URL for '+key)
    return value


def normalized(value):
    return ''.join(c for c in value.casefold() if c.isalnum())


def compose(manifest,spec,previous=None):
    output = manifest['output']
    if (manifest.get('task')!='plan' or output['kind'] not in ('video','live','triptych')
            or manifest.get('creative',{}).get('inspiration') is not True):
        raise ValueError('Inspiration must be requested')
    project = hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()
    if previous and previous['manifest']!=project:
        raise ValueError('Use a previous board from this selection')
    seen = set(previous['seen'] if previous else [])
    stage = spec.get('stage','visual')
    if stage not in ('visual','music'):
        raise ValueError('Invalid stage')
    skip_music=output['kind']!='triptych' and manifest.get('sound') in ('original','mute')
    if skip_music and stage=='music':
        raise ValueError('Respect the no-music selection')
    data = dict(skipMusic=skip_music,en=manifest.get('language')=='en',kind=output['kind'],stage=stage,
                mute=manifest.get('sound')=='mute' or output['kind']=='triptych' or (manifest.get('live') or {}).get('mute') is True,
                checked=date.fromisoformat(spec['checked']).isoformat())
    def unique(key):
        if key in seen:
            raise ValueError('Repeated direction or source: '+key)
        seen.add(key)

    def groups(batches,music):
        count = 3 if music else 4
        if not isinstance(batches,list) or not batches:
            raise ValueError('Supply at least one set')
        result = []
        for batch in batches:
            if not isinstance(batch,list) or len(batch)!=count:
                raise ValueError(f'Expected {count} choices')
            cards = []
            for obj in batch:
                item = {k:label(obj,k) for k in ('title','author','evidence')}
                item['source'] = link(obj,'source')
                if 'proof' in obj:
                    item['proof'] = link(obj,'proof')
                unique(item['source'].split('#')[0])
                if music:
                    unique('song/'+normalized(item['author']+item['title']))
                    if 'preview' in obj:
                        item['preview'] = link(obj,'preview')
                else:
                    item['image'] = link(obj,'image')
                    item['style'] = label(obj,'style',48)
                    unique('style/'+normalized(item['style']))
                    unique(item['image'].split('?')[0])
                    if 'music' in obj and not skip_music:
                        item['music'] = groups(obj['music'],True)
                        item['terms'] = terms(obj)
                cards.append(item)
            result.append(cards)
        return result

    def terms(obj):
        words = obj['terms']
        if not isinstance(words,list) or not 1<=len(words)<=4:
            raise ValueError('Provide 1–4 search terms')
        return [label(words,i,42) for i in range(len(words))]

    data.update(terms=terms(spec),sets=groups(spec['sets'],stage=='music'))
    if stage=='music':
        data['direction'] = label(spec,'direction')
    data['id'] = hashlib.sha256((project+json.dumps(data,sort_keys=True)).encode()).hexdigest()[:8]
    return data,dict(manifest=project,seen=sorted(seen),**data)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('manifest',type=Path)
    ap.add_argument('spec',type=Path)
    ap.add_argument('dest',type=Path)
    ap.add_argument('--previous',type=Path)
    args = ap.parse_args()
    data,record = compose(read(args.manifest),read(args.spec),read(args.previous) if args.previous else None)
    template = Path(__file__).with_suffix('.html').read_text(encoding='utf8')
    html = template.replace('__DATA__',json.dumps(data,ensure_ascii=False).replace('<',r'\u003c'))
    args.dest.mkdir(parents=True)
    (args.dest/'board.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
    (args.dest/'index.html').write_text(html,encoding='utf8')
    print(args.dest/'index.html',data['id'])


if __name__=='__main__':
    main()
