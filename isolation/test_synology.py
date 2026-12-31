"""Only RELEASE-05 additions. Synthetic Docker metadata and private disposable fixtures."""
import contextlib
import datetime
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import boundary as b
import synology as m
import seed
import kit


def synthetic(role):
    idx=b.ROLES.index(role)
    prior='/private/legacy'
    root={'/ssot':(prior,True)}
    if role=='executor':
        root[m.HOME]=('/private/development',True)
        root['/etc/ssh/sshd_config']=('/private/ssh/config',True)
    key='22' if idx==0 else '18081'
    ports={key+'/tcp':[dict(HostIp='127.0.0.1',HostPort=key)]} if idx!=2 else {}
    row=dict(id=str(idx+1)*64,state='running',health='healthy' if idx==1 else 'none',
             name=m.SERVICES[role],image='sha256:'+str(idx+1)*64,network='bridge',
             network_id='b'*64,aliases=[],workdir='',ports=ports,user='',pid=321,
             policy='always' if idx==0 else 'unless-stopped',restarts=0,clean_exit=True,
             env_names=['PATH'],security=[],logger='json-file',mounts=root)
    plan=dict(previous=prior,history=['2026/04'],roles={role:m.pin(role,row)})
    return plan,row


class Dsm05(unittest.TestCase):
    def test_running_services_and_exact_published_ports_are_required(self):
        for role in b.ROLES:
            _,old=synthetic(role)
            for change in (dict(state='exited'),dict(ports={'81/tcp':[]}),
                           dict(network='host'),dict(health='unhealthy')):
                with self.assertRaises(b.Hold):
                    m.pin(role,dict(old,**change))
            if role!='executor':
                continue
            with self.assertRaises(b.Hold):
                m.pin(role,dict(old,ports={}))
            with self.assertRaises(b.Hold):
                m.pin(role,dict(old,ports={'22/tcp':[dict(HostIp='',HostPort='0')]}))

    def test_public_recovery_contract_omits_session_data(self):
        for role in b.ROLES:
            plan,old=synthetic(role)
            service=plan['roles'][role]
            self.assertEqual(service['old'],old['id'])
            self.assertNotEqual(service['saved'],service['candidate'])
            self.assertEqual(service['restart'],old['policy'])
            self.assertEqual(service['image'],old['image'])
            self.assertFalse(any(k in service['base'] for k in ('pid','state','health','restarts')))
            self.assertNotIn('private-value',json.dumps(service))

    def test_missing_manifest_never_enters_preparation(self):
        with patch.object(m,'plan_now') as capture,patch.object(m,'engine') as engine_call:
            with self.assertRaises(b.Hold):
                m.prepare({})
            capture.assert_not_called()
            engine_call.assert_not_called()

    def test_month_drift_cannot_touch_state(self):
        with patch.object(m,'month_now',return_value='2027/01'),patch.object(m,'active_size') as size:
            with self.assertRaises(b.Hold):
                m.copy_month({'month':'2026/12'})
            size.assert_not_called()

    def test_no_candidate_uses_the_previous_checkout_as_code(self):
        for role in b.ROLES:
            plan,old=synthetic(role)
            mounts=m.bindings(plan,role)
            self.assertEqual(mounts[b.ROOT],(str(m.CHECKOUT),False))
            self.assertFalse(any(dst.startswith(b.ROOT+'/.git') for dst in mounts))
            self.assertEqual(mounts[str(m.CODE/m.APP/'.venv')],(plan['previous']+'/'+m.APP+'/.venv',False))
            self.assertTrue(all(not rw for target,(_,rw) in mounts.items() if target.endswith('/.env')))
            if role!='executor':
                self.assertEqual(mounts[str(m.CODE/m.APP/'runtime-data')][1],role==b.ROLES[2])

    def test_foreign_image_never_reaches_engine(self):
        plan,old=synthetic('admin')
        with patch.object(m,'engine') as cli:
            with self.assertRaises(b.Hold):
                m.protected_call(plan,'admin','prepare','create','--name',
                                 plan['roles']['admin']['candidate'],'--restart=no','sha256:'+'0'*64)
            cli.assert_not_called()

    def test_profile_preserves_image_ports_and_approved_start(self):
        for role in b.ROLES:
            plan,old=synthetic(role)
            m.compare(plan,role,old,True)
            cmd=m.launch(plan,role)
            self.assertEqual(cmd[-1],old['image'])
            self.assertNotIn('--entrypoint',cmd)
            self.assertNotIn('--workdir',cmd)
            self.assertIn('--restart=no',cmd)
            self.assertEqual('--env-file' in cmd,role==b.ROLES[2])
            self.assertEqual('--health-cmd' in cmd,role=='admin')
            self.assertEqual(cmd.count('--publish'),len(old['ports']))
            new=dict(old,mounts=m.bindings(plan,role),security=['no-new-privileges:true'],
                     env_names=sorted(['PATH','PYTHONDONTWRITEBYTECODE','GIT_OPTIONAL_LOCKS']))
            m.compare(plan,role,new,False)
            for attr,val in [('network','host'),('image','moved'),('env_names',['PATH']),('security',[])]:
                with self.assertRaises(b.Hold):
                    m.compare(plan,role,dict(new,**{attr:val}),False)

    def test_real_calendar_and_private_runtime_only(self):
        p,old=synthetic('executor')
        mount=m.bindings(p,'executor')
        for leaf in [m.APP+'/.venv','.env',m.APP+'/.env',m.TRACKED,m.ARCHIVE]:
            self.assertFalse(mount[str(m.CODE/leaf)][1])
        self.assertTrue(mount[str(m.CODE/m.MARKET)][1])
        self.assertFalse(mount['/etc/ssh/sshd_config'][1])
        self.assertTrue(all(mount[str(m.CODE/d)]==(str(m.LIVE/d),True) for d in b.STATE['executor']))
        self.assertFalse(any(k.startswith('/ssot/.git') for k in mount))
        self.assertFalse(any(x[1] and x[0].startswith(p['previous']) for x in mount.values()))
        self.assertEqual(mount[str(m.CODE/m.TRACKED)][0],p['previous']+'/'+m.TRACKED)

    def test_private_rollover_and_drift(self):
        with tempfile.TemporaryDirectory() as d:
            old=Path(d)/'kept'
            new=Path(d)/'private'
            month='2026/12'
            (old/m.TRACKED).mkdir(parents=True)
            active=old/m.MARKET/month
            active.mkdir()
            (active/'sample.xml').write_bytes(b'synthetic')
            with patch.object(m,'LIVE',new),patch.object(m,'TREE',Path(d)):
                plan=dict(previous=str(old),month=month)
                m.copy_month(plan)
                m.copy_month(plan)
                self.assertEqual((new/m.MARKET/month/'sample.xml').read_bytes(),b'synthetic')
                self.assertFalse((new/m.TRACKED).exists())
                (active/'sample.xml').write_bytes(b'drift')
                with self.assertRaises(b.Hold):
                    m.copy_month(plan)
                self.assertEqual((new/m.MARKET/month/'sample.xml').read_bytes(),b'synthetic')

    def test_release_input_digest_blocks_changes(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            source=base/'upstream'
            source.mkdir()
            (source/'example').write_bytes(b'synthetic')
            key=seed.transfer(source,Path('example'))
            (source/'example').write_bytes(b'changed')
            with self.assertRaises(b.Hold):
                seed.materialize(source,base/'fresh',{'example':key})
            with self.assertRaises(b.Hold):
                seed.materialize(source,base/'fresh',{})

    def test_preflight_engine_errors_redacted(self):
        from subprocess import CompletedProcess
        with patch.object(m,'ENGINE','/unused'),patch.object(m.subprocess,'run',
                return_value=CompletedProcess([],1,b'private',b'private')) as run:
            with self.assertRaises(b.Hold) as e:
                m.engine('inspect','fixture')
            self.assertNotIn('private',str(e.exception))
            self.assertLessEqual(run.call_args.kwargs['timeout'],15)

    def test_preflight_reads_no_production_payloads(self):
        with patch.object(m,'ENGINE','/mock/engine'), patch.object(m,'report') as r, patch.object(m,'prepare') as make, \
             patch.object(os,'geteuid',return_value=0):
            m.dispatch(['probe'],{})
            r.assert_called_once_with()
            make.assert_not_called()
        for phase in ('stage','prepare','switch','rollback'):
            with self.assertRaises(b.Hold):
                m.authorize(phase,'executor',None)

    def test_approval_is_specific_to_phase_and_role(self):
        m.authorize('switch','executor','switch-executor')
        for p,r in [('rollback','executor'),('switch','admin'),('prepare','admin')]:
            with self.assertRaises(b.Hold):
                m.authorize(p,r,'switch-executor')

    def test_kit_has_no_docker_access_at_import(self):
        code=kit.render({'marker':'a'*64})
        self.assertLess(len(code),512*1024)
        self.assertNotIn(b'BEGIN PRIVATE KEY',code)
        compile(code,'host-only','exec')


class HandoffSafety(unittest.TestCase):
    def test_refuse_second_writer_and_cross_phase_creation(self):
        role='admin'
        plan,old=synthetic(role)
        new=dict(old,mounts=m.bindings(plan,role),security=['no-new-privileges:true'],
                 env_names=sorted(['PATH','PYTHONDONTWRITEBYTECODE','GIT_OPTIONAL_LOCKS']))
        with patch.object(m,'inspect',side_effect=[new,dict(state='running',policy='no')]), \
                patch.object(m,'engine') as engine_call:
            with self.assertRaises(b.Hold):
                m.protected_call(plan,'admin','switch','start','a'*64)
            with self.assertRaises(b.Hold):
                m.protected_call(plan,'admin','verify','create','fixture')
            engine_call.assert_not_called()

    def test_reject_approval_for_wrong_role_or_mixed_window(self):
        with patch.object(m,'report') as survey,patch.object(m.os,'geteuid',return_value=0):
            with self.assertRaises(b.Hold):
                m.dispatch(['probe','executor'],{})
            with self.assertRaises(b.Hold):
                m.dispatch(['stage','--approve','switch-admin'],{})
            survey.assert_not_called()

    def test_aliases_do_not_bypass_release_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'approved'
            src.mkdir()
            (src/'test').write_bytes(b'example')
            digest=seed.transfer(src,Path('test'))
            (src/'alias').symlink_to('test')
            with self.assertRaises(b.Hold):
                seed.transfer(src,Path('alias'))
            self.assertTrue(digest.startswith('F'))

    def test_phase_commands_do_not_remove_anything(self):
        for verb in ('rm','restart','kill','prune','volume','commit','pull','build'):
            with self.assertRaises(b.Hold):
                m.engine(verb,'offline')


if __name__=='__main__':
    unittest.main()
