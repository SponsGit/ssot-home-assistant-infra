"""DSM07.5: an independently predicted inventory cannot be replaced by a self-consistent receipt."""
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import boundary as b
import custody as c
import evidence as ev
import runtime_reference as ref


class PythonReference(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name).resolve()
        self.paths=[(Path('bin/python3'),'/usr/bin/python3',None),
                    (Path('lib64'),'lib',None),(Path('bin/python'),'python3',None),
                    (Path('bin/reader'),b'# interpreter-only fixture\n',True),
                    (Path('lib/data/entry'),b'data',False),
                    (Path('lib/data/empty'),b'',False)]

    def test_exact_on_disk_equivalence_includes_parent_modes_and_link_targets(self):
        for path,body,execute in self.paths:
            dest=self.root/path
            dest.parent.mkdir(parents=True,exist_ok=True)
            if execute is None:
                dest.symlink_to(body)
            else:
                fd=os.open(dest,os.O_EXCL|os.O_CREAT|os.O_WRONLY,0o700 if execute else 0o600)
                with os.fdopen(fd,'wb') as stream:
                    stream.write(body)
        abstract,leaves,dirs=ref.projection(reversed(self.paths))
        self.assertEqual(leaves,6)
        self.assertEqual(dirs,4)
        self.assertEqual(abstract,c.snapshot(self.root,purpose='venv'))
        (self.root/'bin/reader').write_bytes(b'drift')
        self.assertNotEqual(abstract,c.snapshot(self.root,purpose='venv'))

    def test_recipe_change_visibility(self):
        known=ref.projection(self.paths)
        self.assertEqual(ref.projection(self.paths[::-1]),known)
        for attack in [(Path('bin/reader'),b'drift',True),(Path('bin/reader'),self.paths[3][1],False),
                       (Path('bin/new'),self.paths[3][1],True)]:
            parts=list(self.paths)
            parts[3]=attack
            self.assertNotEqual(ref.projection(parts),known)
        self.assertNotEqual(ref.projection(self.paths[:-1]),known)

    def test_no_alias_and_no_parent_file(self):
        for extra in [self.paths[0],(Path('lib/data'),b'unsafe',False),
                      (Path('bin/python3/file'),b'unsafe',False),
                      (Path('lib/data/hook'),'../../../host',None),
                      (Path('/tmp/unapproved'),b'bad',True),
                      (Path('../hidden'),b'bad',False)]:
            self.assertRaises(b.Hold,ref.projection,self.paths+[extra])
        self.assertRaises(b.Hold,ref.projection,[])

    def test_private_receipt_alone_never_confers_authority(self):
        output=io.StringIO()
        with patch.object(ev,'GITHUB',{'projection':'a'*64},create=True),redirect_stdout(output):
            self.assertEqual(ev.require_reference('a'*64),'a'*64)
            for wrong in ('b'*64,'',None,'0'*64):
                self.assertRaises(b.Hold,ev.require_reference,wrong)
        for policy in ({},{'projection':'0'*64},{'projection':'short'}):
            with patch.object(ev,'GITHUB',policy,create=True):
                self.assertRaises(b.Hold,ev.require_reference,'0'*64)
        self.assertEqual(output.getvalue(),'')

    def test_production_worker_cannot_build_or_accept_an_archive(self):
        import synology as m
        with patch.object(os.path,'lexists',return_value=True), \
             patch.object(ev.rt,'rebuild',side_effect=AssertionError), \
             patch.object(m,'save',side_effect=AssertionError):
            self.assertRaises(b.Hold,ev.offline,['rebuild','wheels','git','output'],{})
