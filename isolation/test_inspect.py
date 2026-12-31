"""Bounded fake-engine fixtures for the remaining DSM service inspection."""

import json
import subprocess
import unittest
from unittest.mock import patch

import synology as m
import boundary as b


class InspectMetadata(unittest.TestCase):
    def setUp(self):
        self.role=m.b.ROLES[0]
        self.service=m.SERVICES[self.role]
        self.cmd=['/bin/sh','-c','exec demo | logger']
        self.oid='a'*64
        self.actions=[]


    def execute(self,reply):
        self.assertIn('--format',reply)
        f=reply[reply.index('--format')+1]
        self.assertNotIn('{{json .}}',f)
        self.assertNotIn('{{json .Config.Env}}',f)
        self.assertNotIn('{{json .Config}}',f)
        self.assertNotIn('{{.Config.Env}}',f)
        self.assertLess(len(f),1024)
        self.actions.append(reply[0])
        if reply[0]=='image':
            self.assertIn(reply[-1],['sha256:'+'1'*64])
            return ['null',json.dumps(self.cmd),'null']
        self.assertEqual('inspect',reply[0])
        self.assertIn('--type=container',reply)
        self.assertIn(reply[-1],(self.oid,self.service))
        if '.State.Pid' in f:
            return [self.oid,'/'+self.service,'sha256:'+'1'*64,'running','always','3','0']
        if '.Config.WorkingDir' in f:
            return ['bridge','','[]','{}','','{"bridge":{}}']
        if '.Config.Healthcheck' in f:
            return ['0:false','none','null',json.dumps(self.cmd),'null','']
        if '.HostConfig.Memory' in f:
            return ['0','0','false','json-file']
        if '.HostConfig.AutoRemove' in f:
            return ['false','false','null','','null']
        if '.Config.Env' in f:
            self.assertIn('split . "="' ,f)
            self.assertIn('index (split',f)
            return ['HOME,PATH,']
        if '.HostConfig.Devices' in f:
            return ['null','null','null','null']
        self.fail('unexpected projection')

    def test_projected_cli_only(self):
        def fake(*args):
            payload=self.execute(args)
            return render(args,payload)
        with patch.object(m,'engine',side_effect=fake):
            row=m.inspect(self.service)
        self.assertFalse(any(c in self.actions for c in ('exec','update','start')))
        self.assertIn(self.oid,row['id'])
        self.assertIn('image',self.actions)
        self.assertIn('network',row)

    def test_group_failures_are_reported_without_echoing_raw_payloads(self):
        def fake(*args):
            if args[0]=='inspect' and 'HostConfig.Memory' in args[args.index('--format')+1]:
                raise m.Hold('engine template refusal')
            return render(args,self.execute(args))
        with patch.object(m,'engine',side_effect=fake):
            with self.assertRaises(b.Hold) as err:
                m.inspect(self.service)
        self.assertIn('limits',str(err.exception))
        self.assertIn('engine template refusal',str(err.exception))

    def test_cli_mismatch_diagnostic_without_secret_values(self):
        from subprocess import CompletedProcess
        for reason in ('No such object:','template: rendering error','unknown flag',
                       'permission denied','Error loading config file'):
            ret=CompletedProcess(['inspect'],1,stdout=b'private',stderr=(reason+' private').encode('utf-8'))
            with patch.object(m,'ENGINE','/unused'),patch.object(m.subprocess,'run',return_value=ret):
                with self.assertRaises(b.Hold) as seen:
                    m.engine('inspect','fixture')
                self.assertNotIn('private',str(seen.exception))
                self.assertNotIn(self.service,str(seen.exception))
            self.assertNotEqual(seen.exception.args[0],'raw')

    def test_selectors_cannot_escape_service_scope(self):
        self.assertTrue(callable(m.inspect))
        with patch.object(m,'engine') as call:
            for name in ('--other','not_a_selector/..','../'):
                with self.assertRaises(b.Hold):
                    m.inspect(name)
            call.assert_not_called()

    def test_image_metadata_must_match(self):
        def template(*args):
            answer=self.execute(args)
            if args[0]=='image' and 'Cmd' in args[args.index('--format')+1]:
                answer[1]=json.dumps(['unexpected'])
            return render(args,answer)
        with patch.object(m,'engine',side_effect=template):
            with self.assertRaises(b.Hold):
                m.inspect(self.service)

    def test_half_metadata_is_not_a_valid_profile(self):
        def packet(*args):
            if 'HostConfig.Memory' in args[args.index('--format')+1]:
                return ''
            return render(args,self.execute(args))
        with patch.object(m,'engine',side_effect=packet):
            with self.assertRaises(b.Hold):
                m.inspect(self.service)

    def test_similar_counter_alternate(self):
        called=[]
        def redirect(*args):
            if 'HostConfig.Memory' in args[args.index('--format')+1]:
                called.append(1)
                if len(called)==1:
                    raise m.Hold('engine inspect field error')
            return render(args,self.execute(args))
        with patch.object(m,'engine',side_effect=redirect):
            m.inspect(self.service)
        self.assertEqual(len(called),2)

    def test_bytes_are_bounded(self):
        from subprocess import CompletedProcess
        cmdreply=CompletedProcess([],0,stdout=b'X'*132000,stderr=b'')
        with patch.object(m,'ENGINE','/unused'),patch.object(m.subprocess,'run',return_value=cmdreply):
            with self.assertRaises(b.Hold):
                m.engine('inspect','fixture')
        self.assertIsNotNone(m.inspect)


if __name__=='__main__':
    unittest.main()


def render(args, payload):
    # Docker copies the literal text after each Go action verbatim.
    template=args[args.index('--format')+1]
    suffix=template.rsplit('}}',1)[1]
    assert suffix.endswith('END05')
    sep=suffix[:-len('END05')]
    assert len(template.split(sep))==len(payload)+1
    return sep.join(payload+['END05'])


class DsmLiteralFrame(unittest.TestCase):
    def test_literal_template(self):
        fixture=InspectMetadata()
        fixture.setUp()
        def fake(*args):
            return render(args,fixture.execute(args))
        with patch.object(m,'engine',side_effect=fake):
            self.assertEqual(m.inspect(fixture.service)['id'],fixture.oid)

    def test_empty_and_escaped(self):
        data=['',json.dumps(['a\nb | c']),'']
        with patch.object(m,'engine',side_effect=lambda *a: render(a,data)):
            self.assertEqual(m.fields('container','demo','identity',['{{.Id}}']*3),data)

    def test_reject_ambiguous_or_partial(self):
        for value in ('private'+m.FIELD_SEP+'extra','private'):
            def fake(*args):
                result=render(args,[value])
                return result if 'extra' in value else result[:-1]
            with patch.object(m,'engine',side_effect=fake):
                with self.assertRaisesRegex(m.Hold,'^identity framing'):
                    m.fields('container','demo','identity',['{{.Id}}'])


class DsmSources(unittest.TestCase):
    def setUp(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.row={'mounts':{str(m.CODE):(str(self.root),True)}}

    def test_executor_input_failure_does_not_invent_mismatch(self):
        prior=m.shared_checkout('executor',self.row,None)
        with self.assertRaisesRegex(m.Hold,'^developer home expected file$'):
            m.physical(prior,False,'developer home')
        for role in m.SERVICES:
            self.assertEqual(m.shared_checkout(role,self.row,prior),prior)

    def test_unknown_and_different_are_distinct(self):
        with self.assertRaisesRegex(m.Hold,'executor checkout unavailable'):
            m.shared_checkout('admin',self.row,None)
        with self.assertRaisesRegex(m.Hold,'legacy source mismatch'):
            m.shared_checkout('admin',self.row,self.root.parent)

    def test_alias_and_missing_are_redacted(self):
        alias=self.root/'private-marker'
        alias.symlink_to(self.root)
        (self.root/'child').mkdir()
        for path,reason in [(alias,'symlink'),(alias/'missing','ENOENT'),(alias/'private-marker','symlink')]:
            with self.assertRaisesRegex(m.Hold,'^checkout '+reason+'$'):
                m.physical(path,label='checkout')
        with self.assertRaisesRegex(m.Hold,'^checkout parent alias$'):
            m.physical(alias/'child',label='checkout')


class DsmAuthorization(unittest.TestCase):
    def setUp(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.folder=self.root/b.SSH_AUTH.lstrip('/')
        self.folder.mkdir(parents=True)
        self.folder.chmod(0o755)
        self.child=self.folder/'dev'
        self.child.write_bytes(b'fixture')
        self.child.chmod(0o600)

    def test_metadata_only_and_mount_identity(self):
        mounts={str(m.CODE):(str(self.root),True),m.HOME:(str(self.root),True),
                b.SSH_AUTH:(str(self.folder),True)}
        for dst in ('/etc/ssh/sshd_config','/etc/ssh/ssh_host_ed25519_key','/run/secrets/ha_root_ed25519'):
            mounts[dst]=(str(self.child),False)
        self.root.chmod(0o755)
        (self.root/'dev').write_bytes(b'fixture')
        (self.root/'dev').chmod(0o600)
        with patch.object(m,'mapped',return_value=self.root),patch('pathlib.Path.open',side_effect=AssertionError):
            m.private_mounts('executor',dict(pid=1,mounts=mounts))
            mounts[b.SSH_AUTH]=(str(self.root),True)
            with self.assertRaisesRegex(b.Hold,'mount drift'):
                m.private_mounts('executor',dict(pid=1,mounts=mounts))

    def test_wrong_modes(self):
        for path,mode in ((self.folder,0o777),(self.child,0o644)):
            original=path.stat().st_mode & 0o777
            path.chmod(mode)
            with self.assertRaisesRegex(b.Hold,'mode'):
                b.authorization(self.folder)
            path.chmod(original)

    def test_missing_and_linked_user_file(self):
        import os
        moved=self.child.rename(self.root/'fixture')
        with self.assertRaisesRegex(b.Hold,'metadata unavailable'):
            b.authorization(self.folder)
        self.child.symlink_to(moved)
        with self.assertRaisesRegex(b.Hold,'user file'):
            b.authorization(self.folder)
        self.root.chmod(0o755)
        os.link(moved,self.root/'dev')
        with self.assertRaisesRegex(b.Hold,'user file'):
            b.authorization(self.root)

    def test_file_as_directory(self):
        with self.assertRaisesRegex(b.Hold,'authorization directory'):
            b.authorization(self.child)


class ExecutorProcessSample(unittest.TestCase):
    def setUp(self):
        import os
        from pathlib import Path
        from tempfile import TemporaryDirectory
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.proc=self.root/'proc'
        self.ns=self.root/'42/ns/pid'
        self.ns.parent.mkdir(parents=True)
        self.ns.touch()
        (self.proc/'1/ns').mkdir(parents=True)
        os.link(self.ns,self.proc/'1/ns/pid')
        (self.proc/'1/comm').write_bytes(b'sshd\n')
        (self.root/'host').touch()

    def sample(self,host='host'):
        from pathlib import Path
        def redirect(path):
            return self.root if path=='/proc' else self.root/host
        with patch.object(m,'mapped',return_value=self.root),patch.object(m,'Path',side_effect=redirect), \
                patch.object(m,'engine',side_effect=AssertionError):
            return m.process_sample(42)

    def test_idle_then_writer(self):
        self.assertTrue(self.sample())
        (self.proc/'7').mkdir()
        (self.proc/'7/comm').write_bytes(b'python3.12\n')
        self.assertFalse(self.sample())

    def test_host_or_other_namespace_stops(self):
        with self.assertRaisesRegex(b.Hold,'shared host'):
            self.sample('42/ns/pid')
        self.ns.rename(self.root/'old')
        self.ns.touch()
        with self.assertRaisesRegex(b.Hold,'proc scope'):
            self.sample()

    def test_incomplete_sample_stops_without_payload(self):
        (self.proc/'1/comm').write_bytes(b'private\nextra\n')
        with self.assertRaisesRegex(b.Hold,'^process name framing$'):
            self.sample()
        (self.proc/'1/comm').write_bytes(b'sshd\n')
        (self.proc/'7').mkdir()
        with self.assertRaisesRegex(b.Hold,'^process metadata ENOENT$'):
            self.sample()

    def test_limit_is_fail_closed(self):
        from pathlib import Path
        with patch.object(Path,'iterdir',return_value=iter([self.proc/'net']*1025)):
            with self.assertRaisesRegex(b.Hold,'metadata limit'):
                self.sample()
