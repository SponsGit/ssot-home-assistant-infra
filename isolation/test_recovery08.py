"""RELEASE-08: in-process lifecycle simulation and a bounded real copy of synthetic state only."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import boundary as b
import custody as c
import synology as m
from test_synology import synthetic


class SimulatedPair:
    """A two-object offline engine model. Never dispatch a daemon or a service command."""
    def __init__(self,role):
        self.role=role
        self.plan,source=synthetic(role)
        self.spec=self.plan['roles'][role]
        self.previous=source['id']
        self.next='d'*64
        self.plan['dormant']={}
        self.rows={self.previous:source,
                   self.next:dict(source,state='created',policy='no',
                                  name=self.spec['candidate'],id=self.next)}
        self.audit=[]
        self.refuse=False
        self.started=[]

    def read(self,cid):
        return deepcopy(self.rows[cid])

    def change(self,op,*args):
        uid=args[0] if op=='rename' else args[-1]
        row=self.rows[uid]
        if op=='update':
            b.check(args[0].startswith('--restart='),'bad fixture restart mode')
            row['policy']=args[0].split('=',1)[1]
        elif op=='stop':
            b.check(row['state']=='running' and row['policy']=='no','unfenced test writer')
            row.update(state='exited',clean_exit=True)
        elif op=='rename':
            b.check(row['state']!='running' and not any(item['name']==args[1]
                    for item in self.rows.values()),'fixture name overlap')
            row['name']=args[1]
        elif op=='start':
            b.check(all(item['state']!='running' for item in self.rows.values()),'overlap')
            if uid==self.previous and self.refuse:
                raise b.Hold('recovery evidence missing')
            self.started.append(uid)
            row.update(state='running')
        else:
            raise AssertionError('unexpected engine command')
        self.audit.append(sum(item['state']=='running' for item in self.rows.values()))
        return ''

    def validate(self,plan,role,row,prior):
        expected=self.previous if prior else self.next
        b.check(row['id']==expected and row['image']==self.spec['image'],'fixture identity drift')

    def request(self,phase):
        return b.handoff(self.plan,self.role,phase,self.next,self.change,self.read,
                         lambda p,r:None,self.validate,lambda *unused:(_ for _ in ()).throw(AssertionError))


class RecoveryTrial(unittest.TestCase):
    def test_isolated_round_trip_entire_scope(self):
        with patch.object(m,'engine',side_effect=AssertionError),patch.object(b,'docker',side_effect=AssertionError):
            for role in b.ROLES:
                pair=SimulatedPair(role)
                self.assertEqual(pair.request('verify'),'PREPARED')
                self.assertEqual(pair.request('switch'),'VALIDATE')
                self.assertEqual(pair.request('switch'),'ALREADY_ACTIVE')
                self.assertEqual(pair.request('rollback'),'ORIGINAL')
                self.assertEqual(pair.request('rollback'),'ORIGINAL')
                self.assertEqual(pair.started,[pair.next,pair.previous])
                self.assertEqual(pair.rows[pair.previous]['policy'],pair.spec['restart'])
                self.assertEqual(pair.rows[pair.previous]['name'],pair.spec['name'])
                self.assertEqual(pair.rows[pair.next]['state'],'exited')
                self.assertEqual(pair.rows[pair.next]['policy'],'no')
                self.assertEqual(pair.rows[pair.next]['name'],pair.spec['candidate'])
                self.assertTrue(all(n<=1 for n in pair.audit))
                self.assertIn(0,pair.audit)

    def test_approval_loss_fails_closed_before_fallback_start(self):
        for role in b.ROLES:
            pair=SimulatedPair(role)
            pair.request('switch')
            pair.refuse=True
            with self.assertRaises(b.Hold):
                pair.request('rollback')
            self.assertEqual(pair.started,[pair.next])
            self.assertEqual(sum(r['state']=='running' for r in pair.rows.values()),0)
            pair.refuse=False
            self.assertEqual(pair.request('rollback'),'ORIGINAL')

    def test_overlap_or_unclean_writer_is_never_reconciled_automatically(self):
        for role in b.ROLES:
            for condition in ('unclean','competing'):
                pair=SimulatedPair(role)
                pair.request('switch')
                if condition=='unclean':
                    pair.rows[pair.next].update(state='exited',clean_exit=False)
                else:
                    pair.rows[pair.previous].update(state='running')
                before=deepcopy(pair.rows)
                with self.assertRaises(b.Hold):
                    pair.request('rollback')
                self.assertEqual(pair.rows,before)

    def test_file_round_trip_and_divergent_writer_refusal(self):
        with tempfile.TemporaryDirectory() as folder:
            scratch=Path(folder).resolve()
            self.assertFalse((scratch/'.git').exists())
            for role in b.ROLES:
                old=scratch/role/'old'
                new=scratch/role/'new'
                recovered=scratch/role/'restored'
                old.mkdir(parents=True)
                payloads=[name for name in b.STATE[role] if not name.endswith('/logs')]
                self.assertTrue(payloads)
                for number,_ in enumerate(payloads):
                    folder=old/str(number)
                    folder.mkdir()
                    (folder/'fixture').write_bytes(b'synthetic'+bytes([number]))
                receipt=c.snapshot(old,purpose='state')
                c.verified_copy(old,new,'state',receipt)
                c.verified_copy(new,recovered,'state',receipt)
                self.assertEqual(c.snapshot(recovered,purpose='state'),receipt)
                (new/'0'/'fixture').write_bytes(b'unreconciled')
                self.assertRaises(b.Hold,c.verified_copy,new,recovered,'state',receipt)
                self.assertNotEqual(c.snapshot(new,purpose='state'),receipt)
                self.assertEqual(c.snapshot(old,purpose='state'),receipt)
                self.assertEqual(c.snapshot(recovered,purpose='state'),receipt)
