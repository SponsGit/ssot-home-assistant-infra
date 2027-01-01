"""Bounded recovery-only tests. No engine, service, network or production tree."""
from pathlib import Path
from unittest.mock import patch, Mock
import unittest
import json
import tempfile
from contextlib import ExitStack
from copy import deepcopy

import recovery10 as r
import synology as m
import evidence as ev
import custody as c
import boundary as b
from test_synology import synthetic


class Recovery(unittest.TestCase):
    def setUp(self):
        stack=ExitStack()
        self.addCleanup(stack.close)
        self.stack=stack
        self.temp=Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(m,'CONTROL',self.temp))
        stack.enter_context(patch.object(m,'LIVE',self.temp/'live'))
        stack.enter_context(patch.object(m,'engine',side_effect=AssertionError))
        stack.enter_context(patch.object(b,'docker',side_effect=AssertionError))
        self.role=b.ROLES[-1]
        self.plan,source=synthetic(self.role)
        self.plan.update(sha=m.BASE,dormant={},month='2026/12')
        self.spec=self.plan['roles'][self.role]
        self.ids=(source['id'],'d'*64,'e'*64)
        self.records={}
        for slot,uid,name,state in zip(('legacy','active','standby'),self.ids,
                  (self.spec['saved'],self.spec['name'],r.profile(self.plan,self.role)['roles'][self.role]['candidate']),
                  ('exited','running','created')):
            self.records[slot]=dict(source,id=uid,name=name,state=state,policy='no' if slot!='active'
                                    else self.spec['restart'],clean_exit=True,restarts=0)
        stack.enter_context(patch.object(m,'LEDGER',self.temp/'fixtures.json'))
        stack.enter_context(patch.object(m,'pinned_id',return_value=self.ids[1]))
        stack.enter_context(patch.object(r,'reserved',return_value=self.ids[2]))
        m.save(m.LEDGER,dict(version=c.VERSION))
        m.save(m.CONTROL/'custody.json',dict(version=c.VERSION))
        self.calls=[]
        self.receipt=self.temp/(self.role+'.transfer.json')
        key=b.STATE[self.role][0]
        self.folder=m.LIVE/key
        self.folder.mkdir(parents=True)
        self.item=self.folder/'record'
        self.item.write_bytes(b'current')
        m.save(self.receipt,dict(version=c.VERSION,hashes={key:c.snapshot(self.folder,purpose='state')}))

    def test_only_python_bind_differs(self):
        for role in b.ROLES:
            plan,old=synthetic(role)
            alt=r.profile(plan,role)
            primary=m.bindings(plan,role)
            standby=m.bindings(alt,role)
            key=str(m.CODE/ev.VENV)
            self.assertEqual(primary.keys(),standby.keys())
            self.assertEqual([x for x in primary if primary[x]!=standby[x]],[key])
            self.assertEqual(standby[key],(str(r.RUNTIME),False))
            self.assertEqual(m.launch(alt,role)[-1],old['image'])
            self.assertNotIn(str(Path(plan['previous'])/ev.VENV),str(standby))

    def test_old_proof_is_never_an_authority(self):
        authority=dict(files={ev.VENV:'x'},provenance={ev.VENV:'independent-build'})
        with patch.object(ev,'private_receipt',return_value=authority), \
             patch.object(ev,'runtime_receipt',return_value='x'), \
             patch.object(ev,'permit_legacy',side_effect=AssertionError):
            self.assertEqual(r.independent(),'x')
            authority['files'][ev.VENV]='y'
            self.assertRaises(b.Hold,r.independent)
            authority['provenance'][ev.VENV]='trusted-prior'
            self.assertRaises(b.Hold,r.independent)

    def test_incomplete_or_duplicate_slot(self):
        r.exclusive(self.plan)
        with patch.object(m,'pinned_id',return_value=self.ids[1]),patch.object(r,'reserved',return_value=self.ids[0]):
            self.assertRaises(b.Hold,r.exclusive,self.plan)

    def simulate(self,replace=None):
        def read(plan,role,slot):
            return deepcopy(self.records[slot])
        def change(op,*args):
            uid=args[0] if op=='rename' else args[-1]
            self.assertNotEqual(uid,self.ids[0])
            self.calls.append((op,uid))
            record=next(x for x in self.records.values() if x['id']==uid)
            if op=='stop':
                self.assertEqual(record['policy'],'no')
                record.update(state='exited',clean_exit=True)
            elif op=='update':
                record['policy']=args[0].split('=',1)[1]
            elif op=='rename':
                self.assertNotEqual(record['state'],'running')
                record['name']=args[1]
            elif op=='start':
                self.assertEqual(uid,self.ids[2])
                self.assertEqual(self.records['legacy']['state'],'exited')
                self.assertIn(self.records['active']['state'],('created','exited'))
                record['state']='running'
            else:
                raise AssertionError
            self.assertLessEqual(sum(x['state']=='running' for x in self.records.values()),1)
        for obj,attr,fn in [(m,'engine',change),(r,'row',read),(r,'peers',lambda *a:None),
                            (r,'verify_runtime',replace or (lambda *a:None))]:
            self.stack.enter_context(patch.object(obj,attr,side_effect=fn))

    def test_stop_then_new_owner_with_latest_files(self):
        self.simulate()
        r.fence(self.plan,self.role)
        self.assertFalse(any(op=='start' for op,_ in self.calls))
        before=self.item.stat().st_ino
        r.recover(self.plan,self.role)
        self.assertEqual(self.item.stat().st_ino,before)
        self.assertEqual(self.item.read_bytes(),b'current')
        self.assertEqual([cid for op,cid in self.calls if op=='start'],[self.ids[2]])
        self.assertEqual(self.records['legacy']['state'],'exited')
        self.assertRaises(b.Hold,r.recover,self.plan,self.role)

    def test_drift_between_rename_and_start(self):
        self.simulate(lambda plan:self.item.write_bytes(b'competing write'))
        r.fence(self.plan,self.role)
        self.assertRaises(b.Hold,r.recover,self.plan,self.role)
        self.assertFalse(any(op=='start' for op,_ in self.calls))

    def test_unsettled_or_modified_state(self):
        self.simulate()
        r.fence(self.plan,self.role)
        self.item.write_bytes(b'newer state')
        self.assertRaises(b.Hold,r.recover,self.plan,self.role)
        self.assertFalse(any(op=='start' for op,_ in self.calls))
        self.assertEqual(self.item.read_bytes(),b'newer state')

    def test_simultaneous_writer_refused(self):
        self.simulate()
        self.records['legacy']['state']='running'
        self.assertRaises(b.Hold,r.fence,self.plan,self.role)
        self.assertEqual(self.calls,[])

    def test_never_start_legacy(self):
        self.assertRaises(b.Hold,m.perform,self.plan,'rollback',self.role)
        with patch.object(m,'pinned_id',return_value=self.ids[1]):
            self.assertRaises(b.Hold,m.protected_call,self.plan,self.role,'switch','start',self.ids[0])
        m.engine.assert_not_called()

    def test_created_after_transfer_and_health_before_policy(self):
        self.simulate()
        self.records['active'].update(state='created',policy='no')
        r.fence(self.plan,self.role)
        r.recover(self.plan,self.role)
        self.assertEqual(self.records['standby']['policy'],'no')
        self.records['standby']['health']='unhealthy'
        with patch.object(r,'reserved',return_value=self.ids[2]),patch.object(m,'ready') as verified:
            self.assertRaises(b.Hold,r.activate,self.plan,self.role)
            verified.assert_not_called()
            self.records['standby']['health']='healthy'
            r.activate(self.plan,self.role)
            self.assertEqual(verified.call_count,2)
            self.assertEqual(self.records['standby']['policy'],self.spec['restart'])
            self.assertRaises(b.Hold,r.activate,self.plan,self.role)

    def test_image_mismatch_prevents_recovery(self):
        with patch.object(m,'inspect',return_value=dict(self.records['standby'],image='other')), \
             patch.object(r,'reserved',return_value=self.ids[2]),patch.object(m,'compare') as reviewed:
            self.assertRaises(b.Hold,r.row,self.plan,self.role,'standby')
            reviewed.assert_not_called()

    def test_reserve_required_and_forward_gate_never_reopens(self):
        with patch.object(r,'verify_runtime'),patch.object(r,'exclusive'),patch.object(r,'cold',side_effect=b.Hold) as reserve:
            self.assertRaises(b.Hold,r.armed,self.plan)
            reserve.assert_called_once()
            m.save(m.CONTROL/'recovery.started',dict(sha=m.BASE))
            self.assertRaises(b.Hold,r.armed,self.plan)
            reserve.assert_called_once()

    def test_pending_journal_cannot_be_authorized_by_state_hash(self):
        (self.folder/'fixture-wal').write_bytes(b'pending')
        with patch.object(c,'confirm_transfer'):
            self.assertRaises(b.Hold,r.data_gate,self.plan,self.role)

    def test_stop_without_clean_exit_is_not_a_fence(self):
        self.simulate()
        self.records['active'].update(state='exited',clean_exit=False,policy='no')
        self.assertRaises(b.Hold,r.fence,self.plan,self.role)
        self.assertFalse(any(op=='start' for op,_ in self.calls))

    def test_recovery_requires_transfer_and_fence(self):
        self.simulate()
        self.assertRaises(FileNotFoundError,r.recover,self.plan,self.role)
        self.assertFalse(self.calls)

    def test_latest_state_needs_independent_receipt_and_must_not_move(self):
        self.simulate()
        self.item.write_bytes(b'validated business update')
        r.fence(self.plan,self.role)
        self.assertRaises(b.Hold,r.data_gate,self.plan,self.role)
        folder=self.temp/'external'
        folder.mkdir()
        # The fixture has no host approvals. Supply a separate synthetic authority.
        with patch.object(ev,'locations',return_value=(folder,None)),patch.object(c,'anchor'), \
             patch.object(c,'no_redirect'),patch.object(c,'mount_roots',return_value=[]):
            self.assertRaises(FileNotFoundError,r.data_gate,self.plan,self.role,True)
            proof=m.seal(m.CONTROL/(self.role+'.frozen.json'))
            m.save(folder/(self.role+'.reviewed-live.json'),dict(proof=proof,transaction='CLEAN',
                   writers='FENCED',external='RECONCILED',permission='REUSE_CURRENT'))
            r.data_gate(self.plan,self.role,True)
            self.item.write_bytes(b'late conflicting writer')
            self.assertRaises(b.Hold,r.data_gate,self.plan,self.role,True)
            self.assertFalse(any(op=='start' for op,_ in self.calls))

    def test_proof_scope_never_includes_legacy_or_forged_profiles(self):
        self.plan['cold_slot']=True
        self.assertRaises(b.Hold,r.verify_runtime,self.plan)
        self.assertRaises(b.Hold,m.perform,self.plan,'switch',self.role)
        self.assertRaises(b.Hold,m.authorize,'recover',self.role,'switch-'+self.role)
        self.assertRaises(b.Hold,m.authorize,'recover-current',self.role,'recover-'+self.role)

    def test_approval_substitution_fails_before_interpreter_is_loaded(self):
        with patch.object(ev,'private_receipt',return_value=dict(provenance={ev.VENV:'trusted-prior'})), \
             patch.object(ev,'runtime_receipt',side_effect=AssertionError):
            self.assertRaises(b.Hold,r.independent)

    def test_offline_artifact_disallows_service_mode(self):
        with patch.object(r.os,'geteuid',return_value=0):
            self.assertRaises(b.Hold,r.reference,self.temp)

    def test_unauthorized_forward_phase_never_creates_spare(self):
        plan=self.plan
        with patch.object(r,'verify_runtime'),patch.object(r,'row',return_value=self.records['legacy']):
            self.assertRaises(b.Hold,r.reserve,plan,self.role)
        m.engine.assert_not_called()

    def test_runtime_corruption_on_only_the_secondary_stops_handoff(self):
        first=self.temp/'primary'
        spare=self.temp/'secondary'
        for node in (first,spare):
            node.mkdir()
            (node/'fixture').write_bytes(b'validated build')
        proof=c.snapshot(first,purpose='venv')
        with patch.object(r,'RUNTIME',spare),patch.object(c,'private',return_value=first), \
             patch.object(r,'independent',return_value=proof),patch.object(c,'verify'), \
             patch.object(c,'validate_python'),patch.object(m,'month_ready'), \
             patch.object(ev,'check_markers'),patch.object(ev,'private_receipt',return_value={}), \
             patch.object(c,'same_flags'):
            r.verify_runtime(self.plan)
            (spare/'fixture').write_bytes(b'drift')
            self.assertRaises(b.Hold,r.verify_runtime,self.plan)
            self.assertEqual((first/'fixture').read_bytes(),b'validated build')
