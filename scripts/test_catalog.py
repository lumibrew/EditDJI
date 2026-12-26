"""Offline tests for color metadata and incremental folder indexing."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import catalog


def field(n, data):
    return bytes([8*n+2,len(data)])+data


def packet(schema,stream):
    return field(1,field(1,field(1,schema)))+field(2,stream)


class CatalogTests(unittest.TestCase):
    def test_profiles(self):
        for schema in (b'dvtm_PP-101.proto',b'dvtm_ac206.proto'):
            self.assertEqual(catalog.packet_mode(packet(schema,field(4,b'\x08\x13'))),'D-Log M')
            self.assertEqual(catalog.packet_mode(packet(schema,field(4,b''))),'Rec.709')
            self.assertIsNone(catalog.packet_mode(packet(schema,b'')))
        self.assertEqual(catalog.packet_mode(packet(b'dvtm_osmo_pocket_4.proto',field(2,field(3,b'\x08\x09')))),'Rec.2100 HLG')
        for b in [b'',b'\x80'*24,packet(b'unknown',field(4,b'\x08\x13')),b'\x0a\x02\x08']:
            self.assertIsNone(catalog.packet_mode(b))

    def test_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            with patch.object(catalog,'DB',root/'index.db'),patch.object(catalog,'CACHE',root/'cache'):
                folder=root/'album'
                sub=folder/'day'
                sub.mkdir(parents=True)
                video=sub/'DJI_20250202113000_01_D.mp4'
                video.write_bytes(b'test')
                meta=dict(format=dict(duration=4),streams=[dict(codec_type='video',width=2,height=2,
                         avg_frame_rate='30',codec_name='hevc',pix_fmt='yuv420p10le',color_transfer='bt709')])
                with patch.object(catalog,'run',return_value=json.dumps(meta).encode()):
                    catalog.scan(folder)
                db=catalog.connect()
                uid,raw=db.execute('select id,info from files').fetchone()
                self.assertEqual(json.loads(raw)['date'],'2025-02-02 11:30:00')
                self.assertEqual(json.loads(raw)['mode'],'待确认')
                db.execute('insert into notes(id,star) values(?,1)',(uid,))
                db.execute('insert into ranges values(?,250)',(uid,))
                db.commit()
                self.assertEqual(catalog.changes()[0]['token'],'')
                video.write_bytes(b'changed content')
                self.assertEqual(catalog.changes()[0]['changed'],1)
                video.rename(sub/'new.mov')
                report=catalog.changes()[0]
                self.assertEqual((report['added'],report['removed']),(1,1))
                (sub/'new.mov').unlink()
                catalog.scan(folder)
                self.assertEqual(db.execute('select count(*) from files').fetchone()[0],0)
                self.assertEqual(db.execute('select star,start_ms from notes join ranges using(id)').fetchone(),(1,250))
                db.close()
                folder.rename(root/'offline')
                self.assertEqual(catalog.changes(),[])


if __name__=='__main__':
    unittest.main()
