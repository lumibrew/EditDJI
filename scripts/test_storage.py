import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import storage as s


class StorageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        root = patch.object(s, 'ROOT', self.root)
        root.start()
        self.addCleanup(root.stop)
        self.output = self.root / '剪辑项目/demo/final.mp4'
        self.output.parent.mkdir(parents=True)
        self.output.write_bytes(b'approved')
        self.folder = s.begin()
        self.layer = self.folder / 'layer.mov'
        self.layer.write_bytes(b'layer')
        self.keep = self.folder / 'keep.mp4'
        self.keep.write_bytes(b'keep')
        self.job = self.folder.name

    def register(self):
        s.accept(self.job, self.output, [self.layer.name])

    def test_manual(self):
        self.assertFalse(s.manage()['jobs'])
        self.register()
        self.assertEqual(s.manage()['jobs'][0]['size'], 5)
        self.assertEqual(s.manage({'jobs':['../']})['freed'], 0)
        self.assertEqual(s.manage({'jobs':[self.job]})['freed'], 5)
        self.assertFalse(self.layer.exists())
        self.assertTrue(self.keep.exists() and self.output.exists())

    def test_retention(self):
        self.register()
        with patch('storage.time.time', return_value=s.time.time()+8*86400):
            self.assertEqual(s.cleanup(), 0)
            s.manage({'days':30})
            self.assertEqual(s.cleanup(), 0)
            s.manage({'days':7})
            self.assertTrue(self.layer.exists())
            self.assertEqual(s.cleanup(), 5)

    def test_changed(self):
        self.register()
        self.layer.write_bytes(b'new content')
        self.assertFalse(s.manage()['jobs'])
        self.assertEqual(s.cleanup([self.job]), 0)

    def test_export(self):
        self.register()
        self.output.write_bytes(b'replaced')
        self.assertEqual(s.cleanup([self.job]), 0)
        self.output.unlink()
        self.assertEqual(s.cleanup([self.job]), 0)

    def test_shared(self):
        self.register()
        os.link(self.layer, self.root / 'copy.mov')
        self.assertEqual(s.cleanup([self.job]), 0)
        self.assertEqual(sum(s.usage()[0].values()), sum(p.stat().st_size for p in
            (self.layer,self.keep,self.output,s.base()/(self.job+'.json'))))

    def test_library(self):
        self.register()
        (self.root/'数据库').mkdir()
        db = sqlite3.connect(self.root/'数据库/media.db')
        db.execute('CREATE TABLE files(path TEXT)')
        db.execute('INSERT INTO files VALUES (?)', (str(self.layer),))
        db.commit()
        db.close()
        self.assertEqual(s.cleanup([self.job]), 0)

    def test_scope(self):
        for name in ('../layer.mov', str(self.output), 'script.py'):
            with self.assertRaises(ValueError):
                s.accept(self.job, self.output, [name])
        with self.assertRaises(ValueError):
            s.accept(self.job, self.keep, [self.layer.name])
        with self.assertRaises(ValueError):
            s.manage({'days':1})


if __name__ == '__main__':
    unittest.main()
