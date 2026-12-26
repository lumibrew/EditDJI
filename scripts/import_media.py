from catalog import *
from enrich import enrich,build
import frames
if __name__=='__main__':
    os.chdir(ROOT)
    if len(sys.argv)<2:raise SystemExit('请将活动目录拖到导入脚本上')
    print('STEP 1 登记原片与查重',flush=True)
    flat=sys.argv[1]=='--flat'
    for arg in sys.argv[2 if flat else 1:]:
        folder=Path(arg)
        if not folder.is_dir():raise SystemExit('目录不存在 '+arg)
        scan(folder,recursive=not flat)
    print('STEP 2 提取关键帧',flush=True)
    sp.run([sys.executable,'-X','utf8',str(ROOT/'scripts/frames.py')],check=True)
    print('STEP 3 分析画面变化',flush=True)
    build(0,30)
    enrich()
    build(85,100)
    print('STEP 4 建立语义索引',flush=True)
    if (MODEL/'clip.onnx').is_file():
        from chinese_clip import index
        index()
    else:
        print('SKIP 4',flush=True)
    from motion import analyze_motion
    from editorial import analyze
    print('STEP 5 分析运动与景别',flush=True)
    analyze_motion()
    analyze()
    print('STEP 6 更新素材清单',flush=True)
    from server import library
    report=library()
    print('PROGRESS 75',flush=True)
    (DB.parent/'素材清单.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf8')
    print('PROGRESS 100',flush=True)
    print('可读',len(report['items']),'异常',len(report['errors']),'采样帧',sum(len(x['frames']) for x in report['items']))
