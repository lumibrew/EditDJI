from pathlib import Path
import sys,zipfile,subprocess as sp,tempfile,json,os,re
from PIL import Image
from bundle import ASSETS, locate
root=Path(__file__).resolve().parents[1]
os.chdir(root)
os.environ['PYTHONUTF8']='1'
files=['AGENTS.md','docs/editing.md','docs/island.md','README.md','.gitignore','requirements.txt','Start EditDJI.cmd','Import Folder.cmd']
files+=['scripts/'+name for name in 'app.js brief.js route_suggest.py edit_tools.py package_source.py workspace.js import_job.py index.html style.css catalog.py chinese_clip.py editorial.py enrich.py frames.py import_media.py motion.py semantic.py server.py setup_model.py verify.py'.split()]
files+=['scripts/live.py', 'docs/start.md', 'docs/live.md', 'docs/assets/cover.jpg', 'docs/assets/desk.jpg', 'docs/assets/live.jpg', 'docs/assets/looks.jpg', 'docs/assets/review.jpg', 'docs/assets/workflow.jpg']
files += ['CLAUDE.md','GEMINI.md','docs/assistants.md','docs/assets/export.jpg',
          'scripts/launch.py','scripts/delivery.js','scripts/delivery.py']
files += ['scripts/assets.json', 'scripts/bundle.py', *ASSETS]
files += ['README.zh-CN.md', 'docs/guide.en.md', 'scripts/locale.js', 'docs/assets/cover-en.jpg', 'docs/assets/desk-en.jpg']
files += ['README.en.md', 'docs/assets/storyboard.jpg', 'docs/assets/handdrawn.jpg']
files += ['docs/assets/workflow-en.jpg', 'docs/assets/looks-en.jpg', 'docs/assets/storyboard-en.jpg', 'docs/assets/handdrawn-en.jpg', 'docs/assets/live-en.jpg', 'docs/assets/export-en.jpg']
files += ['scripts/shortlist.py', 'scripts/storyboard.py', 'scripts/storyboard.html', 'scripts/test_storyboard.py']
files += ['scripts/test_catalog.py','scripts/location_audio.py', 'scripts/director.py', 'scripts/director.html', 'scripts/studio.py', 'scripts/test_director.py', 'docs/director.md', 'docs/resources.md']
files += ['scripts/storage.py','scripts/test_storage.py']
files += ["CHANGELOG.md","CHANGELOG.en.md","docs/assets/board.jpg","docs/assets/board-en.jpg","docs/assets/batch.jpg","docs/assets/batch-en.jpg","docs/assets/style.jpg","docs/assets/style-en.jpg"]
assert all(n.isascii() for n in files)
assert len(files)==len(set(files))
name='EditDJI-source.tmp.zip'
with zipfile.ZipFile(name,'w',compression=zipfile.ZIP_DEFLATED) as z:
 for n in files:
  if n in ASSETS:
   z.write(locate(n),n)
   continue
  if n.endswith('.jpg'):
   with Image.open(n) as image:
    assert not image.getexif()
    image.verify()
   z.write(n,n)
   continue
  s=Path(n).read_text(encoding='utf8')
  assert str(root).lower() not in s.lower(),n
  if n.endswith('.md'):
   for link in re.findall(r'\]\(([^)]+)\)',s):
    target=link.split('#')[0]
    if target and '://' not in target:
     assert (Path(n).parent/target).resolve().relative_to(root).as_posix() in files,(n,link)
  z.write(n,n)
print('source files',len(files))
with tempfile.TemporaryDirectory() as folder:
 d=Path(folder).resolve()
 zipfile.ZipFile(name).extractall(d)
 def run(*args):
  return sp.check_output(args,cwd=d,encoding='utf8')
 print(run(sys.executable,'-c','import sys;sys.path.insert(0,"scripts");from server import library;print(library())'))
 for key in ASSETS:
  if key.endswith('.cube'):
   run('ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=128x72:d=0.1','-vf',f"lut3d=file='{key}'",'-frames:v','1','-f','null','-')
  else:
   with Image.open(d/key) as logo:
    assert logo.convert('RGBA').getextrema()[3] == (0,255)

 print('validated assets',len(ASSETS))
 demo=d/'Demo'
 demo.mkdir()
 run('ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=320x180:r=30:d=4','-f','lavfi','-i','sine=frequency=510:duration=4','-c:a','aac','-c:v','libx264','-movflags','use_metadata_tags','-metadata','model=DJI Osmo Pocket 4P',str(demo/'sample.mp4'))
 print(run(sys.executable,'scripts/import_media.py',str(demo)))
 data=json.loads((d/'数据库/素材清单.json').read_text(encoding='utf8'))
 f=data['items'][0]['frames'][0]
 assert abs(f['stop']-f['start']-3)<1e-6
 print(run(sys.executable,'scripts/verify.py'))
 run(sys.executable,'scripts/edit_tools.py',str(demo/'sample.mp4'),'steady.mp4','--seconds','1')
 assert run('ffprobe','-v','error','-show_entries','stream=nb_frames','-of','csv=p=0','steady.mp4').strip()=='30'
 run(sys.executable,'-c', '''import sys,numpy as np
sys.path.insert(0,'scripts')
from edit_tools import light_skin,smooth_track
x=np.full((80,120,3),[180,125,102],dtype='uint8')
y=light_skin(x,(30,30),20,.65)
assert (light_skin(x,(30,30),20)==x).all() and (y[30,30]!=x[30,30]).any() and (y[0]==x[0]).all()
assert np.allclose(smooth_track([[4,5]]),[[4,5]])
assert smooth_track([[0,0],[2,0],[0,0]])[1,0]<2''')
 assert json.loads(run(sys.executable,'scripts/route_suggest.py','Demo'))['stops'][0]['clips']==['sample.mp4']
 manifest=d/'selection.json'
 manifest.write_text(json.dumps({'clips':[{'id':data['items'][0]['id'],'start':0.4}]*3}),encoding='utf8')
 Image.new('RGBA',(64,64),'orange').save(d/'sample.png')
 for mode,rows in [('island',['1']), ('look01',['1','2','3'])]:
  run(sys.executable,'scripts/live.py',manifest,mode+'.mp4','--rows',*rows,'--assume-709','--look',mode,'--sticker','sample.png','--watermarks')
  run('ffmpeg','-v','error','-xerror','-i',mode+'.mp4','-f','null','-')
 def audio_info(path):
  return json.loads(run('ffprobe','-v','error','-select_streams','a','-show_streams','-of','json',path))['streams']
 sound=audio_info('island.mp4')
 assert len(sound)==1 and abs(float(sound[0]['duration'])-3)<.025,sound
 assert not audio_info('look01.mp4')
 run(sys.executable,'scripts/live.py',manifest,'silent.mp4','--rows','1','--assume-709','--mute')
 assert not audio_info('silent.mp4')
 run('ffmpeg','-v','error','-i','island.mp4','-vf','scale=160:90','-c:a','copy','small.mp4')
 run(sys.executable,'-c', '''import sys
from pathlib import Path
sys.path.insert(0,'scripts')
from live import portrait_pass
portrait_pass(Path('small.mp4'),Path('portrait.mp4'),[{'face':[None]*90}])''')
 assert audio_info('portrait.mp4')
 print('Live single, portrait audio, mute and triptych verified')
 run(sys.executable, '-c', """import sys,json,io
sys.path.insert(0,'scripts')
from delivery import handoff,export
from PIL import Image
from pathlib import Path
row=json.loads(Path('selection.json').read_text())['clips'][0]
data=dict(clips=[row],brief='test',sdr=True,mark=True,look='natural',jpg=True)
assert Image.open(io.BytesIO(export(data)[0])).size==(1920,1080)
assert json.loads(Path(handoff(data)['file']).read_text())['clips']==[row]
""")
 print('Browser export and AI handoff verified')
 run(sys.executable,'-c', '''import sys,json
sys.path.insert(0,'scripts')
from delivery import handoff
from pathlib import Path
row=json.loads(Path('selection.json').read_text())['clips'][0]
data=dict(brief='Batch',sound='smart',clips=[row],task='first-cut',output=dict(kind='live',count=1,seconds=3),
          live=dict(look='smart',steady='auto',mark=False,skin=False,sdr=True,mute=False))
saved=json.loads(Path(handoff(data)['file']).read_text())
assert saved['output']==data['output'] and saved['live']==data['live']
Path('batch.json').write_text(json.dumps(saved))
for count in (0,2,1.5,True):
    data['output']['count']=count
    try:handoff(data)
    except ValueError:continue
    raise AssertionError(count)
''')
 summary=run(sys.executable,'scripts/shortlist.py','batch.json','--sheet')
 info=json.loads(summary.splitlines()[0])
 assert info['groups']==[[1]] and (d/info['sheet']).is_file()
 run(sys.executable,'scripts/live.py','batch.json','batch','--batch','--picks','1')
 assert list((d/'batch').iterdir())==[d/'batch/Live-001.mp4']
 assert audio_info('batch/Live-001.mp4')
 report=json.loads(run(sys.executable,'scripts/location_audio.py','batch.json','1','0.4','3','--wav','review.wav'))
 assert report['status']=='acoustic-only' and audio_info('review.wav')
 muted=json.loads((d/'batch.json').read_text())
 muted['sound']='mute'
 muted['live']['mute']=True
 (d/'quiet.json').write_text(json.dumps(muted))
 run(sys.executable,'scripts/live.py','quiet.json','quiet','--batch','--picks','1')
 assert not audio_info('quiet/Live-001.mp4')
 print('Batch Live audio and mute verified')
 run(sys.executable,'-c','''import sys,json
sys.path.insert(0,'scripts')
from unittest.mock import patch
import shortlist
items=[dict(id=str(i),album='Demo',date=f'2026-01-01 10:{i:02}:00',w=640,h=360,skip=i==0,
            mode='Rec.709',duration=5,group=i//2,
            frames=[dict(t=2,start=.5,live=85-i//4,beauty=75,steady=80,quality=88,subject=str(i%3),shot='wide')])
       for i in range(51)]
rows=[dict(id=x['id'],start=.5,stop=3.5,manual=True) for x in items[:-1]]
with patch.object(shortlist,'library',return_value=dict(items=items)), patch('subprocess.run',side_effect=AssertionError):
    for kind,amount,expected in [('live',9,18),('triptych',3,15),('video',60,24)]:
        data=dict(clips=rows,output=dict(kind=kind,count=amount,seconds=amount))
        first,details=shortlist.review(data)
        second,_=shortlist.review(data,2)
        a=sum(first['groups'],[])
        assert len(set(a))==expected and 1 not in a and 51 not in a
        assert not set(a).intersection(sum(second['groups'],[]))
        assert all(details[n][2]['start']==.5 for n in a)
        if kind=='video':assert min(a)<10 and max(a)>40
    assert len(set(x[0]['id'] for x in details.values()))==49
''')
 print('Cached shortlist coverage, scope and paging verified')
 run(sys.executable,'scripts/test_storyboard.py')
 print('Storyboard and narration verified')
 run(sys.executable,'scripts/test_storage.py')
 run(sys.executable,'scripts/test_catalog.py')
 run(sys.executable,'scripts/test_director.py')
 print('Director and studio verified')
 run('git','init','-q')
 tracked=run('git','-c','core.quotepath=false','ls-files','--others','--exclude-standard').splitlines()
 assert sorted(files)==sorted(tracked),tracked
 print('allowlist matched',len(tracked))

Path(name).replace('EditDJI-source.zip')

