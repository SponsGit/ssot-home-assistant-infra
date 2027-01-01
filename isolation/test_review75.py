"""DSM07.5: workstation comparison is distinct from authorization or an operational handoff."""
import base64
import hashlib
import io
import tempfile
import unittest
from contextlib import redirect_stdout,redirect_stderr
from pathlib import Path
from unittest.mock import patch

import boundary as b
import custody as c
import synology as m
import evidence as ev
import kit


def synthetic(n):
    return len(b'ssh-ed25519').to_bytes(4,'big')+b'ssh-ed25519'+(32).to_bytes(4,'big')+bytes([n])*32


def record(data):
    return b'ssh-ed25519 '+base64.b64encode(data)+bytes([10])


class Workstation(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name).resolve()
        self.input=self.root/'old'
        self.input.mkdir()
        self.entry=self.input/Path(m.HOME).name
        self.one,self.two,self.three=map(synthetic,(1,2,3))
        self.rows=record(self.one)+record(self.two)
        self.entry.write_bytes(self.rows)
        self.entry_authority='identity'+b.SSH_AUTH
        self.cfg=self.root/'cfg'
        self.cfg.write_bytes(b'approved')
        self.files={self.entry_authority:(self.input,'authorization'),
                    'identity/etc/ssh/sshd_config':(self.cfg,'input')}
        ctx=patch.object(b,'authorization',side_effect=lambda folder:(folder,folder/Path(m.HOME).name))
        ctx.start()
        self.addCleanup(ctx.stop)
        self.canonical=dict(login=hashlib.sha256(self.one).hexdigest(),
                            server=hashlib.sha256(b'approved').hexdigest())
        self.first=dict(self.canonical,roster=ev.roster_reference((self.one,self.two)),workstation='FIRST')
        self.second=dict(self.first,workstation='SECOND')

    def test_pending_never_emits_a_target(self):
        for state in ('PENDING','HOLD',None,'','second',True,2,'UNKNOWN','FIRST,SECOND'):
            policy=dict(self.first,workstation=state)
            with patch.object(ev,'known_identity',side_effect=AssertionError), \
                 patch.object(ev,'read_credential',side_effect=AssertionError):
                self.assertRaises(b.Hold,ev.projected_login,self.files,policy)
                self.assertRaises(b.Hold,ev.public_ssh,self.files,policy,True)
                self.assertRaises(b.Hold,ev.verify_projection,record(self.one),policy)
        self.assertRaises(b.Hold,ev.projected_login,self.files,self.canonical)
        self.assertRaises(b.Hold,ev.public_ssh,self.files,dict(self.first,roster=''))
        self.assertEqual(self.entry.read_bytes(),self.rows)

    def test_source_has_no_enrollment_power(self):
        original=self.rows
        for data in (record(self.two)+record(self.one),record(self.one)*2,record(self.one),
                     self.rows+record(self.three),record(self.one)+record(self.three),
                     b'from=incorrect '+self.rows, record(self.one)+b'restrict '+record(self.two),
                     record(self.one)+b'ssh-ed25519\n', self.rows+b'bad\n'):
            self.entry.write_bytes(data)
            for policy in (self.first,self.second):
                self.assertRaises(b.Hold,ev.projected_login,self.files,policy)
            self.assertEqual(self.entry.read_bytes(),data)
        self.entry.write_bytes(original)
        self.cfg.write_bytes(b'drift')
        self.assertRaises(b.Hold,ev.projected_login,self.files,self.second)

    def test_projection_preserves_known_primary_and_matching_windows_login(self):
        self.entry.write_bytes(record(self.one).rstrip()+b' second-label\n'+record(self.two).rstrip()+b' first-label\n')
        self.assertEqual(ev.projected_login(self.files,self.first),record(self.one))
        self.assertEqual(ev.projected_login(self.files,self.second),self.rows)
        self.assertNotEqual(ev.scope(self.first),ev.scope(self.second))
        self.assertTrue(self.entry.read_bytes().endswith(b' first-label\n'))

    def test_no_candidate_can_drop_or_replace_the_confirmed_owner(self):
        ev.verify_projection(record(self.one),self.first)
        ev.verify_projection(self.rows,self.second)
        for source in (record(self.one),record(self.two),record(self.one)+record(self.three),self.rows[::-1],
                       self.rows+record(self.three),self.rows[:-1],self.rows+b' \n',self.rows.replace(b' ',b'  '),
                       record(self.two)+record(self.one),record(self.one)*2):
            self.assertRaises(b.Hold,ev.verify_projection,source,self.second)
        self.assertRaises(b.Hold,ev.verify_projection,self.rows,self.first)
        self.assertRaises(b.Hold,ev.verify_projection,self.rows,dict(self.second,login='0'*64))

    def test_independent_comparison_is_for_actual_owner_position(self):
        def proof(blob):
            return 'SHA256:'+base64.b64encode(hashlib.sha256(blob).digest()).decode('ascii').rstrip('=')
        output=io.StringIO()
        with redirect_stdout(output),redirect_stderr(output):
            for policy,right,wrong in [(self.first,self.one,self.two),(self.second,self.two,self.one)]:
                with patch.object(ev,'known_identity',return_value=proof(wrong)), \
                     patch.object(ev,'read_credential',side_effect=AssertionError):
                    self.assertRaises(b.Hold,ev.owner_gate,self.files,policy)
                with patch.object(ev,'known_identity',return_value=proof(right)), \
                     patch.object(ev,'read_credential',return_value='DENIED'):
                    self.assertRaises(b.Hold,ev.owner_gate,self.files,policy)
                with patch.object(ev,'known_identity',return_value=proof(right)), \
                     patch.object(ev,'read_credential',return_value='OWNER-'+policy['workstation']):
                    ev.owner_gate(self.files,policy)
        self.assertEqual(output.getvalue(),'')
        self.assertEqual(self.entry.read_bytes(),self.rows)

    def test_later_private_copy_rechecks_mount_and_preserves_original(self):
        protected=self.root/'new'
        (protected/'private').mkdir(parents=True)
        proof=c.snapshot(self.input,purpose='authorization')
        with patch.object(m,'TREE',protected),patch.object(ev,'GITHUB',self.second,create=True):
            target=c.private(protected,self.entry_authority)
            c.copy_owner_access({},self.files,target,proof)
            self.assertEqual(self.entry.read_bytes(),self.rows)
            c.verify_owner_mount(target,self.second)
            safe=target/self.entry.name
            self.assertEqual(safe.read_bytes(),self.rows)
            self.assertFalse(safe.samefile(self.entry))
            safe.write_bytes(record(self.one))
            self.assertRaises(b.Hold,c.verify_owner_mount,target,self.second)
            self.assertRaises(b.Hold,c.copy_owner_access,{},self.files,target,proof)
            self.assertEqual(self.entry.read_bytes(),self.rows)

    def test_kit_role_is_private_and_never_derived_from_the_comment(self):
        with patch.object(kit,'github_policy',return_value=self.canonical):
            pair=(self.one,self.two)
            review=kit.review_scope(pair)
            self.assertEqual(review['workstation'],'PENDING')
            self.assertRaises(b.Hold,kit.review_scope,pair,'SECOND')
            self.assertRaises(b.Hold,kit.review_scope,pair,'FIRST','0'*64)
            self.assertRaises(b.Hold,ev.scope,review)
            self.assertEqual(kit.review_scope(pair,'SECOND','1'*64),dict(self.second,projection='1'*64))
            self.assertRaises(b.Hold,kit.review_scope,pair[::-1],'SECOND','1'*64)
            self.assertRaises(b.Hold,kit.review_scope,pair,'approve')
            self.assertRaises(b.Hold,kit.review_scope,(self.one,self.one),'FIRST','1'*64)
            self.assertRaises(b.Hold,kit.review_scope,(self.one,self.two,self.three),'SECOND','1'*64)

    def test_no_admission_by_extra_cli_argument(self):
        with patch.object(ev,'certify',side_effect=AssertionError),patch.object(m,'save',side_effect=AssertionError):
            for args in (['SECOND'],['authorize-second'],['certify','--approve','SECOND'],
                         ['diagnose','--workstation','SECOND']):
                with self.assertRaises((b.Hold,SystemExit)),redirect_stderr(io.StringIO()):
                    m.dispatch(args,{})
