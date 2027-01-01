"""DSM07.2 read-only diagnostics on disposable fixtures."""
import base64
import hashlib
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import boundary as b
import evidence as ev
import runtime07 as rt
import synology as m
from test_release07 import synthetic


class Diagnose(unittest.TestCase):
    def setUp(self):
        target=tempfile.TemporaryDirectory()
        self.addCleanup(target.cleanup)
        self.root=Path(target.name).resolve()
        self.work={'previous':str(self.root)}
        self.out=io.StringIO()
        out=redirect_stdout(self.out)
        out.__enter__()
        self.addCleanup(out.__exit__,None,None,None)

    def test_exact_mode_line_content_and_alias(self):
        entries=[]
        for i,raw in enumerate((b'a\n',b'a\n',b'a\r\n',b'b\n',None)):
            if raw:
                (self.root/str(i)).write_bytes(raw)
            entries.append((str(i),('X' if i==1 else 'F')+hashlib.sha256(b'a\n').hexdigest()))
        with patch.object(ev,'wrappers',return_value=entries):
            self.assertFalse(ev.report('jobs',lambda:ev.wrapper_detail(self.work,{})))
        for key in ('exact','mode_only','crlf','content','unreadable'):
            self.assertIn("'"+key+"': 1",self.out.getvalue())

    def test_marker_sibling_does_not_change_live_state_or_bypass_guard(self):
        first=self.root/'one'
        second=self.root/'two'
        first.mkdir()
        second.mkdir()
        (second/ev.SPECIAL[1]).touch()
        (first/'private-name').touch()
        with patch.object(ev.c,'markers',return_value=[(first,None),(second,None)]):
            self.assertFalse(ev.report('flags',lambda:ev.marker_detail(self.work)))
        self.assertIn('task10_pause ABSENT',self.out.getvalue())
        self.assertIn('task13_live REGULAR',self.out.getvalue())
        self.assertNotIn('private-name',self.out.getvalue())

    def test_config_aggregates_multiple_errors(self):
        rows=synthetic()
        ev.contracts(rows)
        rows[ev.ENVIRONMENTS[1]].update(RAW_ARCHIVE_ROOT='/private-name',MQTT_HOST='hidden.invalid')
        files={}
        for i,(section,row) in enumerate(rows.items()):
            path=self.root/str(i)
            path.write_text(''.join(k+'='+v+'\n' for k,v in row.items()))
            files[section]=(path,None)
        self.assertFalse(ev.report('cfg',lambda:ev.config_detail(files)))
        self.assertIn('field_rule 2 RAW_ARCHIVE_ROOT',self.out.getvalue())
        self.assertIn('broker_conflict',self.out.getvalue())
        for secret in ('private-name','hidden.invalid','fixture-password','test-only'):
            self.assertNotIn(secret,self.out.getvalue())

    def test_receipt_shape_never_authorizes(self):
        (self.root/'private-name.json').write_text('[{"Config":{},"HostConfig":{},"Mounts":[]}]')
        (self.root/'candidate.receipt').write_text('{"version":"X","baseline":"Y","files":{}}')
        (self.root/'linked.json').symlink_to(self.root/'private-name.json')
        (self.root/'other.json').write_text('{"field":"private-name","field":0}')
        ev.receipt_shapes(self.root)
        log=self.out.getvalue()
        self.assertIn("'engine_metadata': 1",log)
        self.assertIn("'envelope': 1",log)
        self.assertIn("'unknown': 1",log)
        self.assertNotIn('private-name',log)
        self.assertIn('UNVERIFIED',log)

    def test_ssh_login_pass_server_drift(self):
        folder=self.root/'owner'
        folder.mkdir()
        auth=folder/Path(m.HOME).name
        blob=bytes([0,0,0,11])+b'ssh-ed25519'+bytes([0,0,0,32])+b'A'*32
        auth.write_bytes(b'ssh-ed25519 '+base64.b64encode(blob)+b' private-name')
        policy=self.root/'server'
        policy.write_bytes(b'private-name\r\n')
        files={'identity'+b.SSH_AUTH:(folder,None),'identity/etc/ssh/sshd_config':(policy,None)}
        pins={'login':hashlib.sha256(blob).hexdigest(),'server':hashlib.sha256(b'private-name\n').hexdigest()}
        other=blob[:-1]+b'B'
        auth.write_bytes(auth.read_bytes()+bytes([10])+b'ssh-ed25519 '+base64.b64encode(other)+bytes([10]))
        pins.update(roster=ev.roster_reference((blob,other)),workstation='SECOND')
        with patch.object(b,'authorization',return_value=(folder,auth)):
            self.assertFalse(ev.report('ssh',lambda:ev.ssh_detail(files,pins)))
        self.assertIn('login_policy PASS',self.out.getvalue())
        self.assertIn('CRLF_ONLY',self.out.getvalue())
        self.assertNotIn('private-name',self.out.getvalue())

    def test_lock_output_uses_only_trusted_names(self):
        site=self.root/rt.ENV
        site.mkdir(parents=True)
        (site/'trusted-private_version.dist-info').mkdir()
        (site/'private_name-0.dist-info').mkdir()
        (self.root/'one').touch()
        with patch.object(rt,'LOCK',{'trusted==1':None}):
            self.assertFalse(rt.inventory(self.root,{m.APP+'/.venv/one':'F'+'0'*64},detail=True))
        self.assertIn('lock_rule trusted VERSION_DIFF',self.out.getvalue())
        self.assertNotIn('private',self.out.getvalue())

    def test_only_exact_command_and_no_mutation(self):
        with patch.object(m,'ENGINE','fixture'),patch.object(ev,'GITHUB',{},create=True), \
             patch.object(ev,'diagnose') as probe,patch.object(ev,'certify') as certify:
            m.dispatch(['diagnose'],{})
            probe.assert_called_once_with({},{})
            certify.assert_not_called()

    def test_timeout_propagates(self):
        with self.assertRaises(TimeoutError):
            ev.report('test',lambda:(_ for _ in ()).throw(TimeoutError('private-name')))
        self.assertEqual(self.out.getvalue(),'')
