"""Synthetic tests. No daemon, scheduler, NAS, HA or production endpoint."""
import copy
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import boundary as b
from fixture import example, observed
import vault


class Engine:
    """A fixed-name service has at most one running instance after every operation."""
    def __init__(self,role):
        self.role=role
        self.plan=example()
        self.spec=self.plan['roles'][role]
        self.old=observed(self.plan,role,True)
        self.new=observed(self.plan,role,False)
        self.ops=[]
        self.fail=0

    def inspect(self,oid):
        assert oid in (self.old['id'],self.new['id'])
        return copy.deepcopy(self.old if oid==self.old['id'] else self.new)

    def cli(self,action,*args):
        self.ops.append(action)
        assert action in ('create','rename','stop','start','update')
        if self.fail==len(self.ops):
            raise OSError('synthetic interruption')
        if action=='create':
            assert '--restart=no' in args
            return self.new['id']
        oid=args[-2] if action=='rename' else args[-1]
        assert oid in (self.old['id'],self.new['id'])
        row=self.old if oid==self.old['id'] else self.new
        if action=='rename':
            assert args[-1] not in (self.old['name'],self.new['name'])
            row['name']=args[-1]
        elif action=='update':
            row['policy']=args[0].split('=',1)[1]
        elif action=='start':
            assert row['state']!='running' and row['name']==self.spec['name']
            row['state']='running'
        elif action=='stop':
            assert row['state']=='running' and row['policy']=='no'
            row['state']='exited'
        assert sum(c['state']=='running' for c in (self.old,self.new))<=1
        return ''

    def step(self,action,new=True):
        return b.transition(self.plan,self.role,action,self.new['id'] if new else None,
                            call=self.cli,read=self.inspect,verify_paths=lambda *_:None)


class Contracts(unittest.TestCase):
    def test_isolation(self):
        for role in b.ROLES:
            e=Engine(role)
            b.contract(e.plan)
            b.profile(e.plan,role,e.new,False)
            mounts=b.layout(e.plan,role)
            self.assertFalse(mounts[b.ROOT][1])
            for k in ('/.git','/tools','/scripts','/.git/refs','/.venv'):
                self.assertNotIn(b.ROOT+k,mounts)
            self.assertEqual({d for d,(_,rw) in mounts.items() if rw and d.startswith(b.ROOT+'/')},
                             {b.ROOT+'/'+sub for sub in b.STATE[role]})
            args=b.create_args(e.plan,role)
            self.assertIn('GIT_OPTIONAL_LOCKS=0',args)
            self.assertIn('PYTHONDONTWRITEBYTECODE=1',args)
            self.assertTrue(all('readonly' in m for m in args if 'dst=/etc/ssh/' in m or 'dst=/run/secrets/' in m))
            self.assertNotIn('--privileged',args)

    def test_reject_unknown_aliases_and_drift(self):
        for issue in ('root','nested','scope','alias','environment','image','port','network','different_id','two'):
            e=Engine('executor')
            if issue=='root':
                e.new['mounts'][0]['RW']=True
            elif issue=='nested':
                e.new['mounts'].append(dict(Type='bind',Source='/extra',RW=True,Destination='/ssot/.git'))
            elif issue=='scope':
                e.spec['binds'][0]['target']='/ssot'
            elif issue=='alias':
                e.spec['binds'][0]['source']=e.plan['release']+'/private'
            elif issue=='environment':
                e.new['env'].append('NEW')
            elif issue=='image':
                e.new['image']='drift'
            elif issue=='port':
                e.new['ports']={}
            elif issue=='network':
                e.new['network']='host'
            elif issue=='different_id':
                e.old['id']='f'*64
            else:
                e.new['state']='running'
            with self.assertRaises((b.Hold, AssertionError),msg=issue):
                e.step('switch')
            self.assertFalse(e.ops)

    def test_switch_twice_then_restore_same_original(self):
        for role in b.ROLES:
            e=Engine(role)
            original=copy.deepcopy(e.old)
            self.assertEqual(e.step('prepare',False),e.new['id'])
            self.assertEqual(e.step('verify'),'PREPARED')
            self.assertEqual(e.step('switch'),'VALIDATE')
            before=list(e.ops)
            e.step('switch')
            self.assertEqual(before,e.ops)
            e.step('rollback')
            e.step('rollback')
            self.assertEqual(e.old,original)
            self.assertEqual(e.new['state'],'exited')
            self.assertEqual(e.new['policy'],'no')

    def test_interruption_each_step(self):
        for role in b.ROLES:
            for n in range(1,7):
                e=Engine(role)
                before=copy.deepcopy(e.old)
                e.fail=n
                with self.assertRaises(OSError):
                    e.step('switch')
                e.fail=0
                e.step('rollback')
                self.assertEqual(e.old,before)
                self.assertNotEqual(e.new['state'],'running')

    def test_guard_validation(self):
        e=Engine('executor')
        e.step('switch')
        seen=[]
        b.validate(e.plan,e.role,e.new['id'],read=e.inspect,map_flags=lambda _:{k:v[1] for k,v in b.layout(e.plan,e.role).items()},probe=lambda *args:seen.append(args))
        self.assertEqual(seen,[(e.new['id'],e.plan['sha'])])
        e.new['mounts'][0]['RW']=True
        with self.assertRaises(b.Hold):
            b.validate(e.plan,e.role,e.new['id'],read=e.inspect,map_flags=lambda _:{k:v[1] for k,v in b.layout(e.plan,e.role).items()},probe=lambda *_:self.fail())

    def test_missing_approval_and_wrong_phase(self):
        permit=dict(scope='switch',role='admin',candidate='8'*64,plan='a'*64,not_before=1,until=200,
                    evidence={key:'c'*64 for key in b.PINS})
        b.permit(permit,'switch','admin','8'*64,'a'*64,30)
        for override in (dict(scope='rollback'),dict(role='executor'),dict(evidence={}),
                         dict(candidate=None),dict(until=29),dict(plan='b'*64),dict(until=3000)):
            with self.assertRaises(b.Hold):
                b.permit(dict(permit,**override),'switch','admin','8'*64,'a'*64,30)

    def test_private_backups_budget_and_unknown(self):
        meta=dict(files=2,reserve=5000)
        plan=dict(coverage=dict(vault.REQUIRED),destination='/copy',restore='/recovery',margin=2000,
                  free_quota={'/copy':9000,'/recovery':9000},
                  units={'system':dict(covers=sorted(vault.SCOPE),sealed='/cold',expected=meta)})
        def free(p):
            return str(p),15000
        self.assertEqual(vault.capacity(plan,lambda p:meta,free),7000)
        for edit in (dict(coverage=dict(vault.REQUIRED,inactive=4)),dict(units={}),
                     dict(margin=0),dict(restore='/cold/nested'),dict(margin=9999)):
            with self.assertRaises(b.Hold):
                vault.capacity(dict(plan,**edit),lambda p:meta,free)
        with self.assertRaises(b.Hold):
            vault.capacity(plan,lambda p:meta,lambda p:(1,999999))
        plan['units']['system']['covers'].remove('evidence')
        plan['units']['prior']=dict(covers=['evidence'],external_pin='1'*64,independent_restore='2'*64)
        self.assertEqual(vault.capacity(plan,lambda p:meta,free),7000)
        plan['units']['prior']['external_pin']=''
        with self.assertRaises(b.Hold):
            vault.capacity(plan,lambda p:meta,free)

    def test_torn_contract(self):
        with self.assertRaises(b.Hold):
            b.unique([('a',1),('a',2)])
        for field in ('identity','dsm','writers','restore','backup'):
            self.assertIn(field,b.PINS)


if __name__=='__main__':
    unittest.main()
