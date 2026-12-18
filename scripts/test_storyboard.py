"""Local integration tests with synthetic footage and an isolated index."""
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import catalog
import delivery
import storyboard as sb


def sample(d):
    path=d/'test clip.mp4'
    catalog.run('ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=640x360:r=30:d=5',
                '-c:v','libx264',str(path))
    row=catalog.probe(path)
    with closing(catalog.connect()) as db, db:
        db.execute('insert into files values(?,?,?,?,?)',row)
    uid=row[1]
    manifest=dict(version=1,task='first-cut',brief='Edit',clips=[
        dict(id=uid,manual=True,start=.5,stop=3.5),dict(id='offline')])
    shot=dict(id='S08',start=0,end=3,key=.8,edges=True,profile='709',clipId=uid,
              sourceIn=.5,sourceOut=3.5,purpose='试色与构图',motion='对照同一时刻的运动图形')
    script=dict(project='同帧试色',revision='V02',fps=30,size=[1920,1080],looks=['look01','look02'],
                shots=[shot,dict(shot,id='S09',start=3,end=6,key=3.6,edges=False,looks=['look01']),
                       dict(shot,id='S10',start=6,end=9,key=7,clipId='offline')],
                cues=[dict(id='C01',start=.3,end=4,text='风吹过来，\nI said "hello" <3')])
    return script,manifest


class Review(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        self.enterContext(patch.multiple(catalog,DB=self.d/'db',CACHE=self.d/'cache'))
        self.enterContext(patch.object(delivery,'ROOT',self.d))

    def test_handoff(self):
        data=dict(brief='test',clips=[dict(id=1)])
        def save(**extra):
            return sb.read(self.d/delivery.handoff(dict(data,**extra))['file'])
        self.assertNotIn('narration',save())
        for mode in ('polish','verbatim','auto','off'):
            note=dict(mode=mode, original=' 甲\n“乙” <hello>')
            self.assertEqual(save(narration=note)['narration'],note if mode in ('polish','verbatim') else dict(mode=mode))
        self.assertEqual(save(narration=dict(mode='polish',original=' '))['narration'],dict(mode='auto'))
        for bad in [None,[],{},dict(mode='other'),dict(mode='off',original=3)]:
            with self.assertRaises(ValueError):
                save(narration=bad)

    def test_board(self):
        script,manifest=sample(self.d)
        script['cues'][0]['text']='</script><script>alert(1)</script>\n“旅行”'
        out=self.d/'first review'
        self.assertEqual(sb.generate(script,out,manifest),(4,1))
        html=(out/'index.html').read_text('utf8')
        self.assertNotIn('</script><script>',html)
        self.assertNotIn(str(self.d),html)
        board=sb.read(out/'storyboard.json')
        a,b,c=board['shots']
        key,first,last=a['frames']
        self.assertEqual(len(board['cues']),1)
        self.assertAlmostEqual(last['sourceAt'],3.5-1/30)
        self.assertEqual(first['sourceAt'],.5)
        self.assertTrue(c['error'])
        self.assertNotIn('lookB',b['frames'][0])
        self.assertEqual(len({(out/key[k]).read_bytes() for k in ('base','lookA','lookB')}),3)
        with Image.open(out/key['base']) as im:
            self.assertEqual(im.size,(640,360))
        script['cues'][0]['text']='new'
        self.assertEqual(sb.generate(script,self.d/'v2',manifest,reuse=out),(0,1))
        with self.assertRaises(ValueError):
            sb.prepare(script,manifest,board)
        manifest['narration']=dict(mode='verbatim',original='new!')
        with self.assertRaises(ValueError):
            sb.prepare(script,manifest)
        manifest['narration']=dict(mode='off')
        self.assertEqual(sb.prepare(script,manifest)['cues'],[])
        for change in [dict(sourceIn=.4,sourceOut=3.4),dict(clipId='other'),dict(key=3),dict(speed=2)]:
            with self.assertRaises(ValueError):
                sb.prepare(dict(script,shots=[dict(script['shots'][0],**change)]),manifest)
        self.assertFalse(sb.baseline(dict(mode='D-Log',camera='Unknown'),'709',None)[2])
        self.assertFalse(sb.baseline(dict(mode='Normal'),'graded',None)[2])


if __name__=='__main__':
    unittest.main()
