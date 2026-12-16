"""Local itinerary draft from cached timestamps and scene tags. No network or DB writes."""
import argparse, json, re
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENES = {
    '神社': '神社 鸟居', '街头': '街道 道路 街景 城市',
    '港口': '港口 码头 渔港', '船上': '船上 船头 乘船',
    '海边': '海边 海水 沙滩 海岸 大海', '空中': '机翼 飞机 舷窗',
    '公园': '公园', '林间': '树林 森林 林间', '餐桌': '美食 餐厅 食物'
}

def suggest(items, hints='', anchors=None, gap=12):
    anchors = anchors or {}
    groups = []
    previous = None
    for x in sorted(items, key=lambda x: (x['date'], x['name'])):
        if x.get('skip'):
            continue
        try:
            now = datetime.fromisoformat(x['date'])
        except (TypeError, ValueError):
            now = None
        if (not now or not previous or now.tzinfo != previous.tzinfo or now.date() != previous.date() or
                (now-previous).total_seconds() >= gap*60 or x['name'] in anchors):
            groups.append([])
        groups[-1].append(x)
        previous = now
    stops = []
    for group in groups:
        counts = Counter(t for x in group for t in set(x.get('tags', [])))
        scores = {k:sum(counts[t] for t in v.split()) for k,v in SCENES.items()}
        best = max(scores,key=scores.get)
        if not scores[best]:
            best = '待看图'
        stop = dict(start=group[0]['date'], last_start=group[-1]['date'],
                    clips=[x['name'] for x in group], scene=best,
                    tags=[t for t,_ in counts.most_common(8)],
                    review=[group[i]['name'] for i in sorted({0,len(group)//2,len(group)-1})])
        if group[0]['name'] in anchors:
            stop['anchor'] = anchors[group[0]['name']]
        stops.append(stop)
    return dict(hints=[s.strip() for s in re.split(r'[，,、→>；;\n]+',hints) if s.strip()],
                review_note='按顺序核对行程提示与代表帧。没有提示时，先看路牌、地标和前后交通。无法确定地名时只用场景描述。',
                stops=stops)

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('album')
    p.add_argument('--hints',default='')
    p.add_argument('--anchors',type=Path)
    p.add_argument('--gap',type=float,default=12)
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    data=json.loads((ROOT/'数据库/素材清单.json').read_text(encoding='utf-8-sig'))
    items=[x for x in data['items'] if x['album']==args.album]
    if not items or args.gap<=0:
        p.error('请检查相册名或时间间隔')
    anchors=json.loads(args.anchors.read_text(encoding='utf-8-sig')) if args.anchors else {}
    draft=suggest(items,args.hints,anchors,args.gap)
    result=json.dumps(draft,ensure_ascii=False,indent=2)
    if args.output:
        with args.output.open('x',encoding='utf8') as out:
            out.write(result)
    else:
        print(result)
