"""DSM07.4: original state, marker projection and owner trust boundaries."""
from pathlib import Path
from contextlib import redirect_stderr
import base64
import hashlib
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr, ExitStack
from unittest.mock import patch

import boundary as b
import custody as c
import evidence as ev
import seed
import synology as m


class OwnerReview(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.work={'previous':str(self.root/'old')}
        target=patch.object(m,'TREE',self.root/'fresh')
        target.start()
        self.addCleanup(target.stop)
        (self.jobs,_),(self.live,_)=c.markers(self.work)
        for folder in (self.jobs,self.live):
            (folder/'logs').mkdir(parents=True)
        (self.live/ev.SPECIAL[1]).write_bytes(b'current')
        self.extra=[]
        for n in range(10):
            node=self.jobs/((ev.SPECIAL[0]+'.' if n<5 else 'neighbor-')+str(n))
            if n<6:
                node.write_bytes(b'never-import')
            else:
                node.mkdir()
            self.extra.append(node)

    def test_inventory_alone_cannot_bypass_strict_policy(self):
        self.assertRaises(b.Hold,ev.check_markers,self.work)
        token=c.neighbor_inventory(self.work)
        self.assertTrue(ev.check_markers(self.work,token))
        self.assertRaises(b.Hold,ev.check_markers,self.work,'1'*64)
        self.assertRaises(b.Hold,c.projected_pause,self.work,None)

    def test_no_copy_of_retained_neighbor_and_no_new_writer(self):
        token=c.neighbor_inventory(self.work)
        expected={}
        for src,dst in c.markers(self.work):
            name=str(src.relative_to(Path(self.work['previous'])))
            expected[name]=c.projected_pause(self.work,token) if src==self.jobs else c.snapshot(
                          src,purpose='flag',skip=('logs',))
        with patch.object(c,'approval',return_value=expected),patch.object(c,'projection',return_value=token):
            c.copy_flags(self.work)
            c.same_flags(self.work)
            (_,a),(_,d)=list(c.markers(self.work))
            self.assertEqual({'logs'},{p.name for p in a.iterdir()})
            self.assertEqual((d/ev.SPECIAL[1]).read_bytes(),b'current')
            self.assertEqual(self.extra[0].read_bytes(),b'never-import')
            (a/'unexpected').touch()
            self.assertRaises(b.Hold,c.same_flags,self.work)

    def test_marker_creation_or_sibling_replacement_blocks(self):
        token=c.neighbor_inventory(self.work)
        self.extra[0].write_bytes(b'replacement')
        self.assertRaises(b.Hold,c.projected_pause,self.work,token)
        token=c.neighbor_inventory(self.work)
        (self.jobs/ev.SPECIAL[0]).touch()
        self.assertRaises(b.Hold,ev.check_markers,self.work,token)
        self.assertTrue((self.jobs/ev.SPECIAL[0]).exists())

    def test_link_or_extra_record_is_blocked(self):
        (self.jobs/'unreviewed').symlink_to(self.live)
        self.assertRaises(b.Hold,c.neighbor_inventory,self.work)

    def test_hardlinked_neighbor_is_blocked(self):
        os.link(self.extra[2],self.root/'alias')
        self.assertRaises(b.Hold,c.neighbor_inventory,self.work)

    def test_unknown_task13_entry_cannot_hide_behind_task10(self):
        (self.live/'extra').touch()
        self.assertRaises(b.Hold,ev.check_markers,self.work,c.neighbor_inventory(self.work))

    def test_exact_fallback_is_distinct_from_canonical(self):
        names=[m.APP+'/ops/runtime/%03d.py'%k for k in range(1,115)]
        raw='F'+hashlib.sha256(b'fixed').hexdigest()
        tree={name:raw for name in names}
        original=dict(tree)
        pins=ev.legacy_pin(tree,'reviewed-python-exec')
        self.assertEqual(tree,original)
        self.assertEqual(len([v for v in pins.values() if v.startswith('X')]),13)
        self.assertTrue(all(v[1:]==original[k][1:] for k,v in pins.items()))
        for name in names:
            node=Path(self.work['previous'])/name
            node.parent.mkdir(exist_ok=True,parents=True)
            node.write_bytes(b'fixed')
        with patch.object(seed,'transfer',side_effect=lambda folder,key:pins[str(key)]):
            self.assertEqual(ev.source_modes(self.work,tree),'reviewed-python-exec')
        for bad in (dict(pins,**{names[23]:raw}),dict(pins,**{names[1]:'X'+raw[1:]}),
                    dict(pins,**{names[23]:'X'+'0'*64})):
            with patch.object(seed,'transfer',side_effect=lambda folder,key:bad[str(key)]):
                self.assertRaises(b.Hold,ev.source_modes,self.work,tree)
        self.assertRaises(b.Hold,ev.legacy_pin,tree,'arbitrary')
        tree[names[23]]='X'+raw[1:]
        self.assertRaises(b.Hold,ev.legacy_pin,tree,'reviewed-python-exec')

    def test_single_owner_entry_and_original_directory_is_untouched(self):
        folder=self.root/'authority'
        folder.mkdir()
        user=folder/Path(m.HOME).name
        config=self.root/'policy'
        config.write_bytes(b'server')
        key='identity'+b.SSH_AUTH
        files={key:(folder,'authorization'),'identity/etc/ssh/sshd_config':(config,'input')}
        def line(token):
            tag=b'ssh-ed25519'
            blob=len(tag).to_bytes(4,'big')+tag+(32).to_bytes(4,'big')+token*32
            return tag+b' '+base64.b64encode(blob)+b' redacted\n',hashlib.sha256(blob).digest()
        first,one=line(b'0')
        second,two=line(b'1')
        third,_=line(b'2')
        user.write_bytes(first+second)
        pins=dict(login=one.hex(),server=hashlib.sha256(b'server').hexdigest())
        text=io.StringIO()
        with patch.object(b,'authorization',return_value=(folder,user)),redirect_stdout(text):
            original=user.read_bytes()
            first_pin=dict(pins,roster=ev.roster_reference((ev.public_blob(first.decode()),ev.public_blob(second.decode()))),
                           workstation='FIRST')
            self.assertRaises(b.Hold,ev.projected_login,files,pins)
            selected=ev.projected_login(files,first_pin)
            self.assertEqual(selected,first.split(b' redacted')[0]+bytes([10]))
            self.assertEqual(user.read_bytes(),original)
            self.assertRaises(b.Hold,ev.public_ssh,files,pins)
            for changed in (first+first,second+first,first+second+third,first+b'bad'+bytes([10]),
                            b'restrict '+first+second,second,first+b'command=invalid '+second):
                user.write_bytes(changed)
                self.assertRaises(b.Hold,ev.projected_login,files,first_pin)
            user.write_bytes(original)
            with patch.object(ev,'known_identity',return_value='unverified'), \
                 patch.object(ev,'read_credential',side_effect=AssertionError):
                self.assertRaises(b.Hold,ev.owner_gate,files,first_pin)
            with patch.object(ev,'known_identity',return_value='SHA256:'+base64.b64encode(one).decode().rstrip('=')), \
                 patch.object(ev,'read_credential',return_value='DENIED'):
                self.assertRaises(b.Hold,ev.owner_gate,files,first_pin)
            self.assertEqual(user.read_bytes(),original)
        self.assertEqual(text.getvalue(),'')

    def test_new_private_area_uses_no_authorization_tree_copy(self):
        old=self.root/'access-input'
        old.mkdir()
        rel=Path(m.HOME).name
        leaf=old/rel
        blob=bytes([0,0,0,11])+b'ssh-ed25519'+bytes([0,0,0,32])+b'P'*32
        alt=blob[:-1]+b'Q'
        desired=b'ssh-ed25519 '+base64.b64encode(blob)+bytes([10])
        history=desired.rstrip()+b' fixture'+bytes([10])+b'ssh-ed25519 '+base64.b64encode(alt)+bytes([10])
        leaf.write_bytes(history)
        config=self.root/'config'
        config.write_bytes(b'original')
        policy=dict(login=hashlib.sha256(blob).hexdigest(),server=hashlib.sha256(b'original').hexdigest())
        label='identity'+b.SSH_AUTH
        data={label:(old,'authorization'),'identity/etc/ssh/sshd_config':(config,'input')}
        proof=c.snapshot(old,purpose='authorization')
        dest=c.private(m.TREE,label)
        (m.TREE/'private').mkdir(parents=True)
        policy.update(workstation='FIRST',roster=ev.roster_reference((blob,alt)))
        with patch.object(ev,'GITHUB',policy,create=True), \
             patch.object(b,'authorization',side_effect=lambda folder:(folder,folder/rel)), \
             patch.object(c,'verified_copy',side_effect=AssertionError):
            self.assertRaises(b.Hold,c.copy_owner_access,self.work,data,dest,'invalid')
            self.assertFalse(dest.exists())
            c.copy_owner_access(self.work,data,dest,proof)
            self.assertEqual((dest/rel).read_bytes(),desired)
            c.verify_owner_mount(dest,policy)
            self.assertEqual(leaf.read_bytes(),history)
            self.assertEqual(c.snapshot(old,purpose='authorization'),proof)
            self.assertRaises(b.Hold,c.copy_owner_access,self.work,data,dest,proof)
            self.assertEqual(leaf.read_bytes(),history)

    def test_verifier_rejects_extra_login_in_new_directory(self):
        path=self.root/'candidate'
        path.mkdir()
        user=path/Path(m.HOME).name
        payload=b'\0\0\0\x0bssh-ed25519'+bytes((0,0,0,32))+b'Z'*32
        raw=b'ssh-ed25519 '+base64.b64encode(payload)+b'\n'
        proof={'login':hashlib.sha256(payload).hexdigest(),'workstation':'FIRST',
               'roster':ev.roster_reference((payload,payload[:-1]+b'0'))}
        with patch.object(b,'authorization',return_value=(path,user)):
            user.write_bytes(raw)
            c.verify_owner_mount(path,proof)
            for bad in (raw+raw,raw+b'# unreviewed',b'command=unexpected '+raw,raw.rstrip()+b' tag\n'):
                user.write_bytes(bad)
                self.assertRaises(b.Hold,c.verify_owner_mount,path,proof)

    def test_original_cannot_be_a_projection_target(self):
        tag='identity'+b.SSH_AUTH
        records={tag:(self.root,'authorization')}
        self.assertRaises(b.Hold,c.copy_owner_access,self.work,records,self.root,'invalid')

    def test_secondary_record_has_no_approval_command(self):
        with patch.object(ev,'certify',side_effect=AssertionError),patch.object(m,'save',side_effect=AssertionError):
            for args in (['review'],['authorize-second'],['diagnose','--approve','second']):
                with self.assertRaises((b.Hold,SystemExit)),redirect_stderr(io.StringIO()):
                    m.dispatch(args,{})
