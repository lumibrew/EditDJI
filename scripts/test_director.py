"""Offline creative workflow regression tests in the clean package."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

import numpy as np
from PIL import Image

import director
import studio
import location_audio as sound
import delivery


class Creative(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.frame = self.root/'sample.jpg'
        Image.new('RGB',(64,40),(162,115,77)).save(self.frame)
        self.manifest = dict(output=dict(kind='video',seconds=30),brief='test',task='plan',
                             creative=dict(inspiration=True),clips=[dict(id=1)])
        self.spec = dict(checked='2026-12-19',terms=['city'],sets=[[
            dict(title=str(i),style='style'+str(i),source=f'https://example.org/{i}',
                 image=f'https://example.org/{i}.jpg',author='author',evidence='editorial')
            for i in range(4)]])

    def test_board(self):
        for kind in ('video','live','triptych'):
            self.manifest['output'] = dict(kind=kind,seconds=3,count=1)
            self.manifest['clips'] = [dict(id=i,name='private.mov') for i in range(3)]
            data,record = director.compose(self.manifest,self.spec)
            self.assertNotIn('private.mov',json.dumps(record))
            self.assertEqual(len(data['sets'][0]),4)
            with self.assertRaises(ValueError):
                director.compose(self.manifest,self.spec,record)
            with patch.object(delivery,'ROOT',self.root):
                stored = director.read(self.root/delivery.handoff(self.manifest)['file'])
                self.assertTrue(stored['creative']['inspiration'])
        first=self.spec['sets'][0][0]
        first['image']='file:///private.jpg'
        with self.assertRaises(ValueError):
            director.compose(self.manifest,self.spec)
        self.manifest['task']='first-cut'
        with patch.object(delivery,'ROOT',self.root),self.assertRaises(ValueError):
            delivery.handoff(self.manifest)

    def test_music(self):
        spec = self.spec
        spec.update(stage='music',direction='abstract')
        with self.assertRaises(ValueError):
            director.compose(self.manifest,spec)
        spec['sets'][0].pop()
        data,previous = director.compose(self.manifest,spec)
        self.assertEqual(data['stage'],'music')
        self.assertNotIn('image',data['sets'][0][0])
        for item in spec['sets'][0]:
            item['source']+='x'
        with self.assertRaises(ValueError):
            director.compose(self.manifest,spec,previous)

    def test_chart(self):
        with patch('urllib.request.urlopen') as request:
            payload = dict(feed=dict(updated='today',results=[dict(id='12',name='Song',artistName='Artist')]))
            request.return_value.__enter__.return_value.read.return_value = json.dumps(payload).encode()
            self.assertEqual(studio.chart('JP')['tracks'][0]['source'],'https://music.apple.com/jp/song/12')
            with self.assertRaises(ValueError):
                studio.chart('private/path')
            request.assert_called_once_with('https://rss.marketingtools.apple.com/api/v2/jp/music/most-played/100/songs.json',timeout=12)

    def test_location(self):
        self.assertTrue(sound.announcement('各位游客，请注意安全。'))
        self.assertFalse(sound.announcement('我听到游客在说话。'))
        self.assertEqual(sound.classify(np.zeros(16000),None),'quiet')
        wave_data=np.sin(2*np.pi*45*np.arange(16000)/16000)
        self.assertEqual(sound.classify(wave_data,None),'rumble')
        self.assertEqual(sound.mode({'live':{'mute':True},'sound':'smart'}),'mute')
        self.assertEqual(sound.mode({}),'original')
        self.manifest.update(sound='original')
        data,_=director.compose(self.manifest,self.spec)
        self.assertTrue(data['skipMusic'])
        self.manifest.update(sound='invalid')
        with self.assertRaises(ValueError):
            delivery.handoff(self.manifest)

    def test_audio(self):
        sample = self.root/'test.wav'
        data = np.zeros(12000*10,dtype='<i2')
        for silent in (True,False):
            if not silent:
                data[::6000] = 28000
            with wave.open(str(sample),'wb') as f:
                f.setparams((1,2,12000,0,'NONE','NONE'))
                f.writeframes(data.tobytes())
            result = studio.audio(sample)
            self.assertEqual(result['bpmEstimate'],None if silent else 120)

    def test_index_and_edges(self):
        with patch.object(studio,'LIB',self.root):
            studio.register(self.frame,'art','test','own','test only','warm')
            self.assertEqual(len(studio.search('art',['warm'])),1)
            p = self.root/'shots.json'
            shots = [dict(frames=[dict(role=k,base=self.frame.name)]) for k in ('last','first')]
            p.write_text(json.dumps(dict(shots=shots+[dict(frames=[])])),encoding='utf8')
            a,b = studio.cuts(p)
            self.assertEqual(a['lumaStep'],0)
            self.assertEqual(b['check'],'missing edges')
            self.frame.write_bytes(b'changed')
            self.assertFalse(studio.search('art',[]))


if __name__=='__main__':
    unittest.main()
