"""RELEASE-06 regression proofs on synthetic local files only."""
from pathlib import Path
import json
import os
import tempfile
import unittest
from unittest.mock import patch

import boundary as b
import custody as c
import synology as m


class Release06(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.umask,os.umask(0o077))
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve()
        self.old=self.root/'legacy'
        self.out=self.root/'private'
        self.old.mkdir()
        (self.old/'a').write_bytes(b'test')
        self.spec={'previous':str(self.old),'roles':{'executor':{'base':{'mounts':{
            str(m.CODE):(str(self.old),True),m.HOME:(str(self.root/'home'),True),
            '/etc/ssh/sshd_config':(str(self.old/'a'),True)}}}},
            'history':['2026/04'],'month':'2026/12'}

    def test_trusted_copy_and_source_substitution(self):
        reference=c.snapshot(self.old)
        (self.old/'a').write_bytes(b'fake')
        with self.assertRaises(b.Hold):
            c.verified_copy(self.old,self.out,'input',reference)
        self.assertEqual((self.old/'a').read_bytes(),b'fake')

    def test_seal_detects_config_code_venv_and_ref_drift(self):
        for name in ['.env',m.APP+'/.env',m.APP+'/.venv/bin/console',
                     '.git/refs/heads/main','app.py','PAUSED']:
            f=self.old/name
            f.parent.mkdir(exist_ok=True,parents=True)
            f.write_bytes(b'initial')
            before=c.snapshot(self.old,purpose='seal')
            f.write_bytes(b'changed')
            self.assertNotEqual(before,c.snapshot(self.old,purpose='seal'))
            before=c.snapshot(self.old,purpose='seal')
            f.rename(f.with_name(f.name+'.old'))
            f.write_bytes(b'changed')
            self.assertNotEqual(before,c.snapshot(self.old,purpose='seal'))

    def test_replacing_same_parent_with_identical_files(self):
        c.verified_copy(self.old,self.out,'input')
        digest=c.snapshot(self.out,purpose='seal')
        self.out.rename(self.root/'kept')
        c.verified_copy(self.old,self.out,'input')
        self.assertNotEqual(digest,c.snapshot(self.out,purpose='seal'))

    def test_aliases_fail_before_snapshot(self):
        entry=self.old/'pointer'
        entry.symlink_to(self.old/'a')
        with self.assertRaises(b.Hold):
            c.snapshot(self.old)
        with self.assertRaises(b.Hold):
            c.snapshot(entry)
        os.link(self.old/'a',self.root/'alias')
        with self.assertRaises(b.Hold):
            c.snapshot(self.old/'a')

    def test_ancestor_and_acl_deny(self):
        # Use fixture ownership for ancestors outside the unit under test.
        with patch.object(c,'no_acl',side_effect=b.Hold('unknown ACL')):
            with self.assertRaisesRegex(b.Hold,'unknown ACL'):
                c.anchor(Path('/'),private=False)
        self.old.chmod(0o777)
        with self.assertRaises(b.Hold):
            c.anchor(self.old,os.getuid())

    def test_alternate_or_nested_mount_fails(self):
        entries=[('8:1',Path('/'),Path('/'))]
        c.no_redirect(self.old,entries)
        for link in [('8:1',self.old,self.root/'peer'),('8:1',self.root,self.root/'peer'),
                     ('8:2',Path('/'),self.old/'hidden')]:
            with self.assertRaises(b.Hold):
                c.no_redirect(self.old,entries+[link])

    def test_reference_python_links(self):
        v=self.old/'venv'
        (v/'bin').mkdir(parents=True)
        (v/'bin/python').symlink_to('python3')
        (v/'bin/python3').symlink_to('/usr/bin/python3')
        tool=v/'bin/tool'
        tool.write_bytes(b'fixture')
        tool.chmod(0o755)
        c.verified_copy(v,self.out,'venv',c.snapshot(v,purpose='venv'))
        self.assertEqual(os.readlink(self.out/'bin/python3'),'/usr/bin/python3')
        self.assertTrue((self.out/'bin/tool').stat().st_mode & 0o100)
        (v/'redirect').symlink_to('/tmp')
        with self.assertRaises(b.Hold):
            c.snapshot(v,purpose='venv')

    def test_no_protected_target_uses_legacy_source(self):
        for role in b.ROLES:
            mounts=m.bindings(self.spec,role)
            for dst,(src,writable) in mounts.items():
                self.assertTrue(b.nonoverlap(Path(src),self.old))
                if dst!=m.HOME:
                    self.assertIn(m.TREE,Path(src).parents)
                if dst.endswith(('/.env','/.venv','/.git')) or dst==b.ROOT:
                    self.assertFalse(writable)
            actual={dst for dst,(_,rw) in mounts.items() if rw}
            expected={str(m.CODE/p) for p in b.STATE[role]}
            if role=='executor':
                expected.update([m.HOME,str(m.CODE/m.MARKET)])
                self.assertFalse(mounts[str(m.CODE/m.MARKET/'2026/04')][1])
                for path in (b.STATE[role][1],b.STATE[role][3]):
                    self.assertFalse(mounts[str(m.CODE/Path(path).parent)][1])
            self.assertEqual(actual,expected)
        target=str(m.CODE/b.STATE[b.ROLES[2]][0])
        self.assertEqual(m.bindings(self.spec,'admin')[target][0],m.bindings(self.spec,b.ROLES[2])[target][0])
        self.assertFalse(m.bindings(self.spec,'admin')[target][1])

    def test_stopped_peer_and_parent_alias_are_blocked(self):
        identifier='f'*64
        for path in (m.TREE,m.TREE.parent,m.TREE/'private','/run/docker.sock'):
            raw='false|'+json.dumps([{'Source':str(path),'Destination':'/other','RW':True,'Type':'bind'}])
            with patch.object(m,'engine',side_effect=[identifier,raw]):
                with self.assertRaises(b.Hold):
                    c.audit_engine({})

    def test_writer_cannot_start_after_transfer_failure(self):
        spec={'old':'a'*64,'image':'sha256:'+'1'*64}
        self.spec['roles']['admin']=spec
        with patch.object(m,'engine') as engine,patch.object(m,'compare'), \
                patch.object(m,'inspect',return_value={'state':'exited','policy':'no'}), \
                patch.object(m,'pinned_id',return_value='c'*64),patch.object(c,'migrate',side_effect=b.Hold('source changed')):
            with self.assertRaisesRegex(b.Hold,'source changed'):
                m.protected_call(self.spec,'admin','switch','start','c'*64)
            engine.assert_not_called()

    def test_state_stays_in_bound_directory_and_never_overwrites(self):
        self.out.mkdir()
        inode=self.out.stat().st_ino
        c.verified_copy(self.old,self.out,'state')
        self.assertEqual(self.out.stat().st_ino,inode)
        self.assertEqual((self.out/'a').read_bytes(),b'test')
        with self.assertRaises(b.Hold):
            c.verified_copy(self.old,self.out,'state')

    def test_markers_copied_independently_of_logs(self):
        with patch.object(m,'TREE',self.out):
            for src,_ in c.markers(self.spec):
                (src/'logs').mkdir(parents=True)
                (src/'PAUSED').touch()
                (src/'logs'/'fixture').touch()
            expected={str(a.relative_to(self.old)):c.snapshot(a,purpose='flag',skip=('logs',))
                      for a,_ in c.markers(self.spec)}
            with patch.object(c,'approval',return_value=expected):
                c.copy_flags(self.spec)
            c.same_flags(self.spec)
            for src,dst in c.markers(self.spec):
                self.assertFalse(any((dst/'logs').iterdir()))
                self.assertTrue((dst/'PAUSED').is_file())
            (src/'PAUSED').write_bytes(b'changed')
            with self.assertRaises(b.Hold):
                c.same_flags(self.spec)


    def test_complete_private_chain_without_executing_candidate(self):
        import kit
        import subprocess
        import sys
        folder=self.root/'offline'
        env=folder/m.APP/'.venv'
        (env/'bin').mkdir(parents=True)
        for link,dest in [('python','python3'),('python3','/usr/bin/python3')]:
            (env/'bin'/link).symlink_to(dest)
        script=env/'bin'/m.APP.split('/')[-1]
        script.write_text('#!'+b.ROOT+'/'+m.APP+'/.venv/bin/python\n')
        script.chmod(0o700)
        for d in ('paho/mqtt','psycopg','sqlalchemy','dotenv'):
            (env/'lib/python3.12/site-packages'/d).mkdir(parents=True)
        config=folder/'identity/etc/ssh/sshd_config'
        config.parent.mkdir(parents=True)
        for leaf in [folder/'.env',folder/m.APP/'.env',folder/'engine.env',config]:
            leaf.write_bytes(b'local-fixture')
        for src,_ in c.markers({'previous':str(folder)}):
            src.mkdir(parents=True)
        package=self.root/'offline.py'
        package.write_bytes(kit.render({}))
        tool=subprocess.run([sys.executable,'-IBS',str(package),'reference',str(folder)],
                            stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=8)
        self.assertEqual(tool.returncode,0,tool.stderr)
        expected=json.loads((folder/'approved.json').read_text())
        self.assertNotIn(b'local-fixture',tool.stdout+tool.stderr)
        self.assertEqual(expected['baseline'],m.BASE)
        self.spec['previous']=str(folder)
        self.spec['roles']['executor']['base']['mounts']['/etc/ssh/sshd_config']=(str(config),False)
        with patch.object(c,'approval',return_value=expected['files']),patch.object(m,'TREE',self.out), \
                patch.object(m,'ENVFILE',folder/'engine.env'):
            c.check_inputs(self.spec,copy=True)
            c.validate_python(c.private(m.TREE,m.APP+'/.venv'))
            seal=c.snapshot(self.out/'private',purpose='seal')
            self.assertEqual(len(seal),64)
            (folder/m.APP/'.env').write_bytes(b'drift')
            with self.assertRaisesRegex(b.Hold,'private input'):
                c.check_inputs(self.spec)
            self.assertEqual(c.private(m.TREE,m.APP+'/.env').read_bytes(),b'local-fixture')

    def test_fenced_state_handoff_keeps_source_and_receipts(self):
        role='admin'
        self.spec['month']=m.month_now()
        sub=b.STATE[role][0]
        src=self.old/sub
        dst=self.out/sub
        src.mkdir(parents=True)
        dst.mkdir(parents=True)
        (src/'data').write_bytes(b'fixture')
        self.spec['roles'][role]=dict(old='a'*64,saved='saved')
        row=dict(state='exited',policy='no',id='a'*64,name='saved',clean_exit=True)
        with patch.object(m,'LIVE',self.out),patch.object(m,'CONTROL',self.root), \
                patch.object(m,'inspect',return_value=row),patch.object(m,'compare'):
            row['state']='running'
            with self.assertRaises(b.Hold):
                c.migrate(self.spec,role)
            self.assertFalse(any(dst.iterdir()))
            row['state']='exited'
            c.migrate(self.spec,role)
            c.confirm_transfer(self.spec,role)
            (dst/'data').write_bytes(b'new')
            self.assertEqual((src/'data').read_bytes(),b'fixture')
            with self.assertRaises(b.Hold):
                c.confirm_transfer(self.spec,role)
            with self.assertRaises(b.Hold):
                c.migrate(self.spec,role)

    def test_explicit_approval_cannot_be_forged_by_empty_proof(self):
        for src,_ in c.markers(self.spec):
            src.mkdir(parents=True)
        with patch.object(c,'approval',return_value={}):
            with self.assertRaisesRegex(b.Hold,'inventory'):
                c.check_inputs(self.spec,metadata_only=True)

    def test_operational_writer_does_not_cover_immutable_data(self):
        for role in b.ROLES:
            table=m.bindings(self.spec,role)
            for dst,(source,rw) in table.items():
                if not rw:
                    continue
                for other,(protected,write) in table.items():
                    if write or protected==str(m.CHECKOUT):
                        continue
                    self.assertTrue(b.nonoverlap(Path(source),Path(protected)))


    def test_release_seal_and_parent_replacement(self):
        # Private metadata and identity proofs on a local fixture, no Docker involved.
        code=self.out/'writer/release'
        for node in (code,self.out/'private',self.out/'history',self.out/'markers'):
            node.mkdir(parents=True)
        for role in b.ROLES:
            for leaf in b.STATE[role]:
                (self.out/'state'/leaf).mkdir(parents=True)
        (self.out/'state'/m.MARKET).mkdir(parents=True)
        control=self.out/'rollback'
        control.mkdir()
        (code/'guard').write_bytes(b'code')
        (self.out/'private/engine.env').write_bytes(b'fixture')
        with patch.multiple(m,TREE=self.out,CHECKOUT=code,WRITER_HOME=code.parent,LIVE=self.out/'state',
                            CONTROL=control,ENVFILE=self.out/'private/engine.env'), \
             patch.object(c,'anchor',side_effect=lambda p,*_:p.stat().st_ino), \
             patch.object(c,'validate_mounts'):
            (self.root/'home').mkdir()
            m.save(control/'custody.json',dict(c.immutable(),remote=c.home_proof(self.spec)))
            c.verify(self.spec,inventory=False)
            (self.out/'state'/b.STATE['admin'][0]/'runtime').touch()
            c.verify(self.spec,inventory=False)
            (code/'guard').write_bytes(b'drift')
            with self.assertRaisesRegex(b.Hold,'sealed'):
                c.verify(self.spec,inventory=False)

    def test_untrusted_private_venv_is_not_an_input(self):
        target=self.old/'payload'
        target.write_bytes(b'fixture')
        digest=c.snapshot(self.old,purpose='venv')
        target.chmod(0o700)
        with self.assertRaisesRegex(b.Hold,'reference drift'):
            c.verified_copy(self.old,self.out,'venv',digest)

    def test_owner_manifest_loop_and_changed_ancestor_are_rejected(self):
        link=self.root/'link'
        link.symlink_to(self.old)
        with self.assertRaises(b.Hold):
            c.snapshot(link/'a')
        with self.assertRaises(b.Hold):
            c.no_redirect(link,[('1:1',Path('/'),Path('/'))])

    def test_unknown_state_remains_untouched(self):
        p=self.old/'test-wal'
        p.write_bytes(b'pending')
        with self.assertRaises(b.Hold):
            c.verified_copy(self.old,self.out,'state',budget=1)
        self.assertEqual(p.read_bytes(),b'pending')


    def test_prepared_executor_receives_history_month_and_flags_in_one_scope(self):
        static='2026/04'
        active='2026/12'
        self.spec.update(history=[static],month=active)
        for part in (static,active):
            d=self.old/m.MARKET/part
            d.mkdir(parents=True)
            (d/'example.xml').write_bytes(b'fixture')
        self.spec['roles']['executor'].update(old='a'*64,saved='saved')
        row=dict(id='a'*64,state='exited',policy='no',name='saved',clean_exit=True)
        with patch.object(m,'TREE',self.out),patch.object(m,'LIVE',self.out/'state'), \
             patch.object(m,'CONTROL',self.root),patch.object(m,'month_now',return_value=active), \
             patch.object(m,'inspect',return_value=row),patch.object(m,'compare'):
            for sub in b.STATE['executor']:
                (self.old/sub).mkdir(parents=True)
                (m.LIVE/sub).mkdir(parents=True)
            (m.LIVE/m.MARKET/static).mkdir(parents=True)
            proof={str(a.relative_to(self.old)):c.snapshot(a,purpose='flag',skip=('logs',))
                   for a,_ in c.markers(self.spec)}
            with patch.object(c,'approval',return_value=proof):
                c.copy_flags(self.spec)
            c.archive_copy(self.spec)
            c.migrate(self.spec,'executor')
            c.confirm_transfer(self.spec,'executor')
            self.assertEqual((m.TREE/'history'/m.MARKET/static/'example.xml').read_bytes(),b'fixture')
            self.assertEqual((m.LIVE/m.MARKET/active/'example.xml').read_bytes(),b'fixture')
            self.assertFalse(any((m.LIVE/m.MARKET/static).iterdir()))
            (self.old/m.MARKET/active/'example.xml').write_bytes(b'legacy-drift')
            with self.assertRaisesRegex(b.Hold,'legacy state'):
                with patch.object(c,'check_inputs'):
                    c.rollback_inputs(self.spec,'executor')

    def test_revision_and_inputs_must_match_local_metadata(self):
        with patch.object(c,'approval',return_value={'different': 'a'*64}):
            with self.assertRaisesRegex(b.Hold,'inventory'):
                c.check_inputs(self.spec,metadata_only=True)

    def test_profile_alias_does_not_authorize_another_target(self):
        identifier='a'*64
        raw='false|'+json.dumps([{'Source':str(m.TREE/'private'),'Destination':'/alternate',
                                'RW':False,'Type':'bind'}])
        with patch.object(m,'engine',side_effect=[identifier,raw]):
            with self.assertRaisesRegex(b.Hold,'alternate release access'):
                c.audit_engine({})

    def test_kit_rejects_empty_venv_even_when_folder_exists(self):
        with self.assertRaises(b.Hold):
            c.validate_python(self.old)


    def test_synthetic_three_role_inventory_detects_reverting_to_a_legacy_parent(self):
        checkout=self.out/'writer/release'
        home=self.root/'home'
        home.mkdir()
        (self.out/'rollback').mkdir(parents=True)
        for node in (checkout,self.out/'private',self.out/'history',self.out/'markers'):
            node.mkdir(parents=True)
        with patch.multiple(m,TREE=self.out,CHECKOUT=checkout,WRITER_HOME=checkout.parent,
                            LIVE=self.out/'state',CONTROL=self.out/'rollback'), \
                patch.object(c,'anchor',return_value=[]):
            for role in b.ROLES:
                for dest,(src,writable) in m.bindings(self.spec,role).items():
                    node=Path(src)
                    if node!=home:
                        node.mkdir(mode=0o700,parents=True,exist_ok=True)
            actual=m.bindings
            def wrong_source(plan,role):
                table=actual(plan,role)
                table[str(m.CODE/'.env')]=(str(self.old/'a'),False)
                return table
            with patch.object(m,'bindings',side_effect=wrong_source):
                with self.assertRaisesRegex(b.Hold,'unprotected bind'):
                    c.validate_mounts(self.spec)


    def test_remote_home_may_change_children_but_not_its_bind_root(self):
        folder=self.root/'home'
        folder.mkdir()
        before=c.home_proof(self.spec)
        (folder/'work').touch()
        self.assertEqual(before,c.home_proof(self.spec))
        folder.rename(self.root/'retained')
        folder.mkdir()
        self.assertNotEqual(before,c.home_proof(self.spec))

    def test_quiet_guard_before_policy_update_and_stop(self):
        self.spec['roles']['executor']['old']='a'*64
        with patch.object(m,'inspect',return_value={'state':'running'}), \
                patch.object(m,'quiet',return_value=False) as quiet,patch.object(m,'engine') as engine:
            for operation in (('update','--restart=no','a'*64),('stop','--time','60','a'*64)):
                with self.assertRaises(b.Hold):
                    m.protected_call(self.spec,'executor','switch',*operation)
            self.assertEqual(quiet.call_count,2)
            engine.assert_not_called()
