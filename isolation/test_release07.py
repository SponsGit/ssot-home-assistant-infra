"""RELEASE-07. Independent local synthetic inputs only. No engine, service, network or owner prompt."""
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch
import unittest
import io
import os
import tempfile
import stat
import zipfile
import json
import base64
import hashlib

import boundary as b
import custody as c
import synology as m
import evidence as e
import runtime07 as rt


def synthetic():
    return {
        '.env':dict(HA_BASE_URL='https://local.invalid',HA_TOKEN='fake-token-value'),
        e.ENVIRONMENTS[1]:dict(DATABASE_URL='postgresql://test:test@local.invalid/app',
                              RAW_ARCHIVE_ROOT=str(m.CODE/m.ARCHIVE),ENTSOE_API_TOKEN='test-only'),
        'engine.env':dict(MQTT_HOST='broker.invalid',MQTT_USERNAME='fixture',MQTT_PASSWORD='fixture-password')
    }


class PerSource(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve()
        self.plan={'previous':str(self.root)}
        self.files={}
        for name,rows in synthetic().items():
            f=self.root/name
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(''.join(k+'='+v+'\n' for k,v in rows.items()).encode())
            self.files[name]=(f,'input')
        for path,_ in c.markers(self.plan):
            (path/'logs').mkdir(parents=True)
        self.pause,self.live=[path/e.SPECIAL[i] for i,(path,_) in enumerate(c.markers(self.plan))]
        self.live.touch()

    def adoption_fixture(self):
        # The production profile includes both logins, ten reviewed siblings and 13 old mode deltas.
        from contextlib import ExitStack
        ctx=ExitStack()
        self.addCleanup(ctx.close)
        self.files['identity'+b.SSH_AUTH]=(self.root/'fixture-auth','authorization')
        (self.root/'fixture-auth').write_bytes(b'approval-fixture')
        ctx.enter_context(patch.object(e,'projected_login',return_value=b'fixture'))
        ctx.enter_context(patch.object(e,'verify_projection'))
        ctx.enter_context(patch.object(e,'scope',return_value='approved-pair'))
        ctx.enter_context(patch.object(e,'live_contract',return_value={role:[1] for role in b.ROLES}))
        ctx.enter_context(patch.object(e,'source_modes',return_value='reviewed-python-exec'))
        ctx.enter_context(patch.object(e,'legacy_pin',return_value={}))
        ctx.enter_context(patch.object(c,'neighbor_inventory',return_value='b'*64))
        ctx.enter_context(patch.object(c,'projected_pause',return_value='a'*64))
        return {'workstation':'SECOND'}

    def test_owner_policy_is_separate_from_semantic_checks(self):
        e.config_files(self.files,synthetic())
        prior=synthetic()
        prior['engine.env']['MQTT_PASSWORD']='independent-change'
        with self.assertRaises(b.Hold):
            e.config_files(self.files,prior)

    def test_targeted_review_reuses_only_supported_fields(self):
        supported={name:c.snapshot(record[0]) for name,record in self.files.items() if name!='.env'}
        row=synthetic()['.env']
        with patch.object(e,'read_credential',side_effect=[row[k] for k in sorted(row)]) as ask:
            e.verify_config_by_source(self.files,{'files':supported})
            self.assertEqual(len(row),ask.call_count)

    def test_routing_and_path_are_checked_before_operator(self):
        for slot,k,v in [(1,'RAW_ARCHIVE_ROOT','/tmp/raw'),(1,'DATABASE_URL','sqlite:///tmp/db'),
                         (0,'HA_BASE_URL','ftp://foreign.invalid'),(2,'MQTT_PORT','65536'),
                         (2,'MQTT_HOST','https://malformed/'),(2,'MYSQL_USER','any')]:
            data=synthetic()
            data[e.ENVIRONMENTS[slot]][k]=v
            with self.assertRaises(b.Hold):
                e.contracts(data)

    def test_private_parser_never_runs_shell_or_returns_the_input_in_errors(self):
        for value in (b'PATH=fixture',b'PYTHONPATH=fixture',b'A=fixture\nA=second',
                      b'UPPER=$(fixture)',b'A="fixture"; false',b'X=fixture|cat',
                      b'Y=\x00fixture',b'A=fixture\nexport ENV=fixture',b'FOO=fixture\rdata'):
            with self.assertRaises(b.Hold) as err:
                e.parse_env(value)
            self.assertNotIn('fixture',str(err.exception))
        self.assertEqual(e.parse_env(b"export TOKEN='literal#data'\n"),{'TOKEN':'literal#data'})
        with self.assertRaises(b.Hold):
            e.parse_env(b"A='ambiguous'",True)

    def test_real_documented_locations_and_missing_marker(self):
        self.assertTrue(e.check_markers(self.plan))
        self.assertFalse(self.pause.exists())
        self.live.rename(self.root/'retained')
        with self.assertRaises(b.Hold):
            e.check_markers(self.plan)
        self.assertFalse(self.live.exists())

    def test_pause_unknown_and_symlink_are_never_corrected(self):
        self.pause.touch()
        with self.assertRaises(b.Hold):
            e.check_markers(self.plan)
        self.assertTrue(self.pause.exists())

    def test_redirected_marker_is_not_a_flag(self):
        self.live.rename(self.root/'old')
        self.live.symlink_to(self.root/'old')
        with self.assertRaises(b.Hold):
            e.check_markers(self.plan)
        self.assertTrue(self.live.is_symlink())

    def test_fingerprint_must_be_external_and_local(self):
        t=b'ssh-ed25519'
        pub=len(t).to_bytes(4,'big')+t+(32).to_bytes(4,'big')+b'Z'*32
        row=t+b' '+base64.b64encode(pub)
        path=self.root/'synthetic'
        path.write_bytes(b'fake')
        answer=m.subprocess.CompletedProcess([],0,row+b'\n',None)
        with patch.object(e.os,'access',return_value=True),patch.object(e.subprocess,'run',return_value=answer) as run:
            with self.assertRaises(b.Hold):
                e.key_matches(path,'identity','wrong')
            proof='SHA256:'+base64.b64encode(hashlib.sha256(pub).digest()).decode().rstrip('=')
            self.assertEqual(e.key_matches(path,'identity',proof),pub)
            self.assertNotIn(str(path),run.call_args[0][0])
            self.assertEqual(run.call_args.kwargs['stdin'],e.subprocess.DEVNULL)

    def test_canonical_identity_and_config_have_different_authorities(self):
        folder=self.root/'auth'
        folder.mkdir()
        folder.chmod(0o755)
        t=b'ssh-ed25519'
        blob=len(t).to_bytes(4,'big')+t+(32).to_bytes(4,'big')+b'A'*32
        user=folder/Path(m.HOME).name
        user.write_bytes(t+b' '+base64.b64encode(blob)+b' fixture\n')
        user.chmod(0o600)
        cfg=self.root/'cfg'
        cfg.write_bytes(b'fixture')
        sources={'identity'+b.SSH_AUTH:(folder,'authorization'),'identity/etc/ssh/sshd_config':(cfg,'input')}
        proof=dict(login=hashlib.sha256(blob).hexdigest(),server=hashlib.sha256(cfg.read_bytes()).hexdigest())
        self.assertRaises(b.Hold,e.public_ssh,sources,proof)
        other=blob[:-1]+b'B'
        user.write_bytes(user.read_bytes()+t+b' '+base64.b64encode(other)+bytes([10]))
        proof.update(roster=e.roster_reference((blob,other)),workstation='FIRST')
        e.public_ssh(sources,proof)
        cfg.write_bytes(b'different')
        with self.assertRaises(b.Hold):
            e.public_ssh(sources,proof)
        with self.assertRaises(b.Hold):
            e.public_ssh(sources,dict(proof,login='b'*64))

    def test_no_current_copy_can_approve_itself(self):
        canonical=self.adoption_fixture()
        with patch.object(c,'sources',return_value=self.files),patch.object(e,'legacy_proof',return_value=None), \
             patch.object(e,'public_ssh'),patch.object(e,'verify_config_by_source'),patch.object(e,'verify_keys'), \
             patch.object(e,'protected_python',side_effect=b.Hold('needs independent recipe')):
            self.files[e.VENV]=(self.root/'untrusted','venv')
            with self.assertRaisesRegex(b.Hold,'needs independent'):
                e.approve_set(self.plan,canonical,{'fixed':True})

    def test_no_runtime_replacement_reauthorizes_legacy(self):
        with patch.object(e,'private_receipt',return_value={'provenance':{e.VENV:'independent-build'}}):
            with self.assertRaises(b.Hold):
                e.permit_legacy()

    def test_embedded_anchor_disallows_old_reference_without_root(self):
        with patch.object(e,'legacy_proof',return_value=None),patch.object(e,'private_receipt',
               side_effect=b.Hold('no authority')):
            with self.assertRaises(b.Hold):
                c.check_inputs(self.plan)

    def test_readonly_dispatch_has_no_writes_or_approval(self):
        with patch.object(e,'evidence') as scan,patch.object(m,'ENGINE','/mock'), \
             patch.object(m,'engine') as engine,patch.object(m,'prepare') as prepare, \
             patch.object(e,'certify') as certify,patch.object(m,'save') as save, \
             patch.object(e,'GITHUB',{},create=True):
            m.dispatch(['evidence'],{})
            scan.assert_called_once_with({},{})
            for op in (engine,prepare,certify,save):
                op.assert_not_called()


    def test_inventory_read_has_no_engine_lifecycle_or_secret_disclosure(self):
        import synology as m
        plan={'previous':str(self.root)}
        row=dict(id='executor',pid=101,mounts={})
        files=dict(self.files)
        files[e.VENV]=(self.root/'synthetic','venv')
        output=io.StringIO()
        from contextlib import ExitStack
        with ExitStack() as context:
            for host,name,value in ((e.os,'geteuid',0),(e,'review_areas',None),(e,'read_plan',(plan,row)),
                                    (c,'sources',files),(e,'public_ssh',None),(e,'check_markers',True),
                                    (e,'tracked_guard',None),(e,'locations',(self.root,None)),
                                    (e,'legacy_proof',None),(rt,'inventory',False),(c,'anchor',None),
                                    (c,'assert_area',None),(c,'audit_engine',None),(e,'abi_probe',None),
                                    (m,'inspect',row)):
                context.enter_context(patch.object(host,name,return_value=value))
            guards=[context.enter_context(patch.object(host,key)) for host,key in (
                (m,'engine'),(m,'save'),(e,'verify_keys'),(e,'certify'),(e,'read_credential'))]
            with redirect_stdout(output),redirect_stderr(output):
                e.evidence({}, {})
            for call in guards:
                call.assert_not_called()
        report=output.getvalue()
        self.assertIn('READ_ONLY_EVIDENCE_COMPLETE',report)
        self.assertIn('RELEASE_HOLD',report)
        self.assertIn('PRIOR_OR_INDEPENDENT_REBUILD',report)
        for group in synthetic().values():
            for value in group.values():
                self.assertNotIn(value,report)
        self.assertNotIn(str(self.root),report)

    def test_known_prior_path_does_not_read_current_credential_for_confirmation(self):
        proof={'files':{name:c.snapshot(row[0]) for name,row in self.files.items()}}
        with patch.object(e,'read_credential',side_effect=AssertionError):
            e.verify_config_by_source(self.files,proof)

    def test_source_can_change_during_review_but_never_get_a_receipt(self):
        canonical=self.adoption_fixture()
        self.files[e.VENV]=(self.root/'runtime','venv')
        def change(*_):
            self.files['engine.env'][0].write_bytes(b'changed')
        with patch.object(c,'sources',return_value=self.files),patch.object(e,'legacy_proof',return_value=None), \
             patch.object(e,'protected_python',return_value=self.root/'verified'), \
             patch.object(e,'runtime_receipt',return_value='f'*64),patch.object(e,'tracked_guard'), \
             patch.object(e,'public_ssh'),patch.object(e,'verify_keys'), \
             patch.object(e,'owner_decision',side_effect=change):
            with self.assertRaisesRegex(b.Hold,'private input changed'):
                e.approve_set(self.plan,canonical,{'fixed':True})

    def test_approval_scope_is_explicit_and_never_implicit(self):
        with patch.object(e,'certify') as action,patch.object(e,'GITHUB',{},create=True), \
             patch.object(m,'prepare') as prepare,patch.object(m,'engine') as engine:
            m.dispatch(['certify','--approve','certify'],{})
            action.assert_called_once_with({},{})
            for cmd in (['certify'],['certify','--approve','stage'],['evidence','--approve','certify']):
                with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
                    m.dispatch(cmd,{})
            prepare.assert_not_called()
            engine.assert_not_called()

    def test_service_identity_cannot_be_substituted_by_same_local_pub(self):
        files={'identity/etc/ssh/ssh_host_ed25519_key':(self.root/'fixture','input')}
        with self.assertRaises(b.Hold):
            e.verify_keys(files,lambda key:None)

    def test_generated_kit_contains_no_import_from_workstation_path(self):
        import kit
        import subprocess
        import sys
        command=self.root/'candidate.py'
        command.write_bytes(kit.render({}))
        with (self.root/'evidence.py').open('w') as stream:
            stream.write('raise Exception("external interception")')
        run=subprocess.run([sys.executable,'-IBS',str(command),'--help'],stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=8)
        self.assertEqual(run.returncode,0,run.stderr[:120])

    def test_metadata_cannot_satisfy_received_runtime(self):
        receipt={'provenance':{e.VENV:'independent-build'},'files':{e.VENV:'c'*64}}
        with patch.object(e,'private_receipt',return_value=receipt),patch.object(e,'protected_python',
                 return_value=self.root),patch.object(e,'runtime_receipt',return_value='a'*64):
            with self.assertRaises(b.Hold):
                e.effective(self.files)

    def test_kitrefuses_unknown_current_business_file(self):
        (self.pause.parent/'UNAPPROVED').touch()
        with self.assertRaises(b.Hold):
            e.check_markers(self.plan)

    def test_trust_selection_never_accepts_root_snapshot_as_history(self):
        with patch.object(m.os,'geteuid',return_value=0),patch.object(m,'save') as save:
            with self.assertRaises(b.Hold):
                m.dispatch(['reference',str(self.root)],{})
            save.assert_not_called()



    def test_partial_inputs_are_prior_only_for_the_exact_scope(self):
        before={k:c.snapshot(f[0]) for k,f in self.files.items()}
        prior={'files':before}
        with patch.object(e,'read_credential',side_effect=AssertionError):
            e.verify_config_by_source(self.files,prior)
        key='engine.env'
        path=self.files[key][0]
        path.write_bytes(path.read_bytes().replace(b'broker.invalid',b'other.invalid'))
        with patch.object(e,'read_credential',return_value='no-match'):
            with self.assertRaisesRegex(b.Hold,'independent local field drift'):
                e.verify_config_by_source(self.files,prior)

    def test_verified_owner_set_bound_to_source_drift_and_no_stage(self):
        canonical=self.adoption_fixture()
        env=self.root/'old-python'
        env.mkdir()
        (env/'a').write_bytes(b'simulated')
        self.files[e.VENV]=(env,'venv')
        trusted={k:c.snapshot(p,purpose=t) for k,(p,t) in self.files.items()}
        with patch.object(c,'sources',return_value=self.files),patch.object(e,'tracked_guard'), \
             patch.object(e,'public_ssh'),patch.object(e,'verify_keys'), \
             patch.object(c,'validate_python'),patch.object(e,'owner_decision',return_value=None), \
             patch.object(e,'legacy_proof',return_value={'files':trusted}), \
             patch.object(e,'protected_python',return_value=self.root/'offline'), \
             patch.object(e,'runtime_receipt',return_value='e'*64),patch.object(m,'engine') as engine:
            proof=e.approve_set(self.plan,canonical,{'fixed':True})
            self.assertEqual(proof['provenance'][e.VENV],'independent-build')
            self.assertEqual(proof['files'][e.VENV],'e'*64)
            self.assertNotEqual(proof['files'][e.VENV],trusted[e.VENV])
            self.assertEqual(len(proof['files']),len(trusted)+2)
            engine.assert_not_called()
            self.pause.touch()
            with self.assertRaises(b.Hold):
                e.approve_set(self.plan,canonical,{'fixed':True})

    def test_effective_runtime_does_not_replace_other_private_paths(self):
        proof={'files':{e.VENV:'c'*64},'provenance':{e.VENV:'independent-build'}}
        local=dict(self.files)
        local[e.VENV]=(self.root/'mutable','venv')
        with patch.object(e,'private_receipt',return_value=proof),patch.object(e,'protected_python',
                      return_value=self.root/'independent'),patch.object(e,'runtime_receipt',return_value='c'*64):
            resolved=e.effective(local)
        self.assertNotEqual(resolved[e.VENV],local[e.VENV])
        self.assertEqual(self.files,{k:v for k,v in resolved.items() if k!=e.VENV})

    def test_operational_reference_ignores_only_logs(self):
        (self.live.parent/'logs'/'fixture').write_bytes(b'noise')
        e.check_markers(self.plan)
        self.live.rename(self.root/'first')
        os.link(self.root/'first',self.live)
        with self.assertRaises(b.Hold):
            e.check_markers(self.plan)

    def test_dsm38_eligible_header_is_not_a_runtime_execution(self):
        cpu=self.root/'usr/bin/python3.12'
        cpu.parent.mkdir(parents=True)
        elf=bytearray(2048)
        elf[:7]=bytes([127,69,76,70,2,1,1])
        elf[18]=62
        cpu.write_bytes(elf)
        cpu.chmod(0o700)
        with patch.object(m,'mapped',return_value=self.root),patch.object(e.subprocess,'run') as cmd, \
                redirect_stdout(io.StringIO()):
            e.abi_probe(dict(pid=33))
            elf[18]=183
            cpu.write_bytes(elf)
            with self.assertRaises(b.Hold):
                e.abi_probe(dict(pid=33))
            cmd.assert_not_called()

    def test_no_reset_of_the_protected_transfer_limit(self):
        row={'health':'none','id':'a'*64,'state':'running','pid':5,'mounts':{}}
        with patch.object(m,'inspect',return_value=dict(row,state='exited')),patch.object(m,'engine') as engine:
            with self.assertRaises(b.Hold):
                e.read_plan()
        engine.assert_not_called()


class WheelTests(unittest.TestCase):
    def archive(self,leaf):
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as archive:
            archive.writestr(leaf,b'fixture')
        return out.getvalue()

    def test_exact_hash_is_required_before_decompression(self):
        with tempfile.TemporaryDirectory() as d:
            raw=self.archive('lib/pkg.py')
            name='fixture.whl'
            p=Path(d)/name
            p.write_bytes(raw)
            spec=(name,hashlib.sha256(raw).hexdigest(),len(raw))
            self.assertEqual(rt.payload(p.parent,name,spec),raw)
            p.write_bytes(raw[:-1]+b'X')
            with self.assertRaises(b.Hold):
                rt.payload(p.parent,name,spec)

    def test_metadata_does_not_authorize_code_injection(self):
        for value in ('../escape','/absolute','inside.pth','p/__pycache__/x.pyc','a//b','data\\x',
                      'p-0.data/purelib/extra.pth'):
            with self.assertRaises(b.Hold):
                list(rt.entries(self.archive(value)))
        self.assertEqual(list(rt.entries(self.archive('lib/f.py')))[0][0],Path(rt.ENV)/'lib/f.py')

    def test_unverified_interpreter_is_never_booted(self):
        with patch.object(rt,'payload',side_effect=AssertionError), \
             patch.object(e.subprocess,'run',side_effect=AssertionError):
            with self.assertRaises(b.Hold):
                c.validate_python(Path('/absent-fixture'))
        self.assertEqual(len(rt.LOCK),22)
        self.assertTrue(all(b.HEX.fullmatch(row[1]) for row in rt.LOCK.values()))
