"""Targeted release-12 fixtures. No production input, network, Docker or actual key generation."""
import os
import unittest
import io
from contextlib import ExitStack, redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import tempfile
import json

import boundary as b
import evidence as e
import custody as c
import synology as m
from test_release07 import synthetic


def inputs():
    rows=synthetic()
    for box in rows.values():
        for key in box:
            box[key]=box[key].replace('.invalid','.lan')
    return rows


class Adoption(unittest.TestCase):
    def test_owner_consent_requires_actual_text(self):
        for phrase in ('','YES','ADOPT-CURRENT ','ADOPT-CURRENT'):
            with patch.object(e.sys.stderr,'isatty',return_value=True),patch.object(e.os.path,'exists',return_value=True),patch('getpass.getpass',return_value=phrase):
                if phrase=='ADOPT-CURRENT':
                    e.owner_decision()
                else:
                    self.assertRaises(b.Hold,e.owner_decision)

    def test_conflict_absolute_without_historical_requirement(self):
        identity={'workstation':'SECOND'}
        sample={'fixture':'c'*64}
        self.assertEqual(e.adoption_scope(sample,None,identity),{'fixture':'owner-adopted-current-state'})
        for pinned in ({'fixture':'b'*64},{'removed':'e'*64}):
            self.assertRaises(b.Hold,e.adoption_scope,sample,{'files':pinned},identity)
        self.assertRaises(b.Hold,e.adoption_scope,sample,None,{'workstation':'FIRST'})

    def test_local_routes_and_distinct_accounts(self):
        data=inputs()
        worker=data[e.ENVIRONMENTS[1]]
        device=data[e.ENVIRONMENTS[2]]
        worker.update(MQTT_USERNAME='independent',MQTT_PASSWORD='synthetic-other')
        e.route_contract(data)
        worker.update(MQTT_PASSWORD=device['MQTT_PASSWORD'])
        self.assertRaises(b.Hold,e.route_contract,data)
        for key in ('https://example.org','https://8.8.8.8','http://[::1]','https://user@site.local'):
            data=inputs()
            data['.env']['HA_BASE_URL']=key
            self.assertRaises(b.Hold,e.route_contract,data)

    def test_wrong_local_pair_still_blocks(self):
        records={'identity/etc/ssh/ssh_host_ed25519_key':(Path('/fake'),'input'),
                 'identity/etc/ssh/ssh_host_ed25519_key.pub':(Path('/fake.pub'),'input'),
                 'identity/run/secrets/integration':(Path('/other'),'input')}
        with patch.object(e,'key_matches',return_value=b'fixture'),patch.object(e,'bounded',return_value=b'x'), \
             patch.object(e,'public_blob',return_value=b'changed'):
            self.assertRaises(b.Hold,e.verify_keys,records,lambda _:None)

    def test_passive_link_no_connect(self):
        broker={'MQTT_HOST':'192.168.10.5','MQTT_PORT':'1883'}
        with patch.object(Path,'is_file',return_value=True),patch.object(Path,'open',
                side_effect=lambda *a,**kw:io.StringIO('0: 00000000:00 050AA8C0:075B 01\n')):
            self.assertTrue(e.passive_broker(5,broker))
            self.assertFalse(e.passive_broker(5,dict(broker,MQTT_PORT='8883')))
            self.assertFalse(e.passive_broker(5,dict(broker,MQTT_HOST='192.168.10.6')))

    def test_health_and_binding_must_stay_operational(self):
        data=inputs()
        views=[]
        for i,k in enumerate(b.ROLES):
            row=dict.fromkeys(('id','image','pid','state','health','restarts','mounts','env_names'),0)
            row.update(id='container',pid=35,state='running',health='healthy',
                       image='image',mounts={str(m.CODE):['/fixture',True]},env_names=list(data[e.ENVIRONMENTS[-1]]))
            views.append((k,row))
        with patch.object(m,'rehearsal',side_effect=lambda:iter(views)),patch.object(m,'public_contract',return_value={}), \
             patch.object(e,'same_engine_input') as check_local,patch.object(e,'passive_broker',return_value=True):
            plan=dict(previous='/fixture',roles={key:dict(base={}) for key in b.ROLES})
            expected=e.binding(e.live_contract(plan,data))
            check_local.assert_called_once()
            views[2][1]['pid']=999
            self.assertNotEqual(e.binding(e.live_contract(plan,data)),expected)
            views[1][1]['health']='unhealthy'
            self.assertRaises(b.Hold,e.live_contract,plan,data)

    def test_owner_ceremony_matches_existing_reviews(self):
        with ExitStack() as context:
            root=Path(context.enter_context(tempfile.TemporaryDirectory()))
            previous=root/'old'
            previous.mkdir()
            plan={'previous':str(previous)}
            canonical={'workstation':'SECOND'}
            files={name:(previous/name,'input') for name in (*e.ENVIRONMENTS,'identity'+b.SSH_AUTH,'identity/host_key',e.VENV)}
            def fake(module,label,result):
                return context.enter_context(patch.object(module,label,return_value=result))
            fake(c,'sources',files)
            fake(c,'markers',[])
            fake(c,'neighbor_inventory','1'*64)
            fake(e,'source_modes','reviewed-python-exec')
            fake(e,'legacy_pin',{})
            fake(e,'tracked_guard',None)
            fake(e,'legacy_proof',None)
            fake(e,'protected_python',root/'offline')
            fake(e,'runtime_receipt','e'*64)
            fake(e,'projected_login',b'fixture')
            fake(e,'public_ssh',None)
            fake(e,'verify_projection',None)
            fake(e,'scope','approved')
            fake(e,'verify_keys',None)
            fake(e,'config_files',inputs())
            fake(e,'check_markers',True)
            fake(e,'live_contract',{k:[1] for k in b.ROLES})
            fake(c,'snapshot','d'*64)
            action=fake(e,'owner_decision',None)
            never=fake(e,'read_credential',None)
            never.side_effect=AssertionError
            never_key=fake(e,'known_identity',None)
            never_key.side_effect=AssertionError
            with patch.object(m,'engine',side_effect=AssertionError):
                doc=e.approve_set(plan,canonical,{'pinned':True})
            action.assert_called_once()
            never.assert_not_called()
            self.assertEqual(doc['basis'],e.ADOPTION)
            self.assertEqual(doc['provenance'][e.VENV],'independent-build')
            self.assertEqual(doc['provenance']['identity'+b.SSH_AUTH],'approved')
            self.assertTrue(all(doc['provenance'][k]==e.ADOPTION for k in e.ENVIRONMENTS))
            self.assertEqual(doc['historical_authenticity'],'not-fully-proven')
            e.admission(doc)
            self.assertRaises(b.Hold,e.admission,dict(doc,basis='trusted-prior'))
            action.side_effect=b.Hold('cancelled')
            with self.assertRaises(b.Hold):
                e.approve_set(plan,canonical,{'pinned':True})
            action.side_effect=None
            drift=fake(c,'snapshot','d'*64)
            action.side_effect=lambda:setattr(drift,'return_value','a'*64)
            self.assertRaises(b.Hold,e.approve_set,plan,canonical,{'pinned':True})

    def test_occupied_receipt_before_any_service_sample(self):
        with tempfile.TemporaryDirectory() as td, ExitStack() as stack:
            folder=Path(td)
            for mod,method,result in ((e,'locations',(folder,None)),(os,'geteuid',0),(e.sys.stderr,'isatty',True),
                     (c,'anchor',None),(c,'no_redirect',None),(c,'mount_roots',[])):
                stack.enter_context(patch.object(mod,method,return_value=result))
            with patch.object(c,'audit_engine',side_effect=AssertionError),patch.object(m,'save',side_effect=AssertionError):
                for name in ('release07.json',e.CERTIFICATE):
                    with tempfile.TemporaryDirectory(dir=folder) as child:
                        other=Path(child)
                        (other/name).write_text('sealed')
                        with patch.object(e,'locations',return_value=(other,None)):
                            self.assertRaises(b.Hold,e.certify,{}, {})
                            self.assertEqual((other/name).read_text(),'sealed')

    def test_engine_link_is_bounded_redacted_and_exact(self):
        import contextlib
        from unittest.mock import mock_open
        tag=b'test-only-noncredential'
        for data,linked in ((b'EXTRA=unchanged\0SAMPLE='+tag+b'\0',True),
                            (b'SAMPLE=wrong\0',False),(b'SAMPLE='+tag,False),
                            (b'SAMPLE='+tag+b'\0SAMPLE='+tag+b'\0',False),
                            (b'NOTHING=present\0',False),(b'a'*131074,False)):
            out=io.StringIO()
            with patch.object(e.os,'open',return_value=9), patch.object(e.os,'fdopen',
                    side_effect=lambda *args:io.BytesIO(data)),contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(out):
                if linked:
                    e.same_engine_input(36,dict(SAMPLE=tag.decode()))
                else:
                    with self.assertRaises(b.Hold) as held:
                        e.same_engine_input(36,dict(SAMPLE=tag.decode()))
                    self.assertNotIn(tag.decode(),str(held.exception))
            self.assertEqual(out.getvalue(),'')

    def test_owner_policy_rejects_routing_and_unknown_env_extensions(self):
        for name,value in [('MQTT_USERNAME','partial'),('MQTT_HOST','broker.public'),
                           ('LD_PRELOAD','ignored'),('HA_URL','http://another.local')]:
            rows=inputs()
            rows['.env'][name]=value
            self.assertRaises(b.Hold,e.route_contract,rows)

    def test_cannot_invent_acceptance_metadata(self):
        self.assertRaises(b.Hold,e.admission,{})
        self.assertRaises(b.Hold,e.admission,dict(certification=e.APPROVED,basis=e.ADOPTION,
                                                decision='IMPLICIT',historical_authenticity='proven'))

    def test_conflicting_account_roles_and_database_require_hold(self):
        rows=inputs()
        root,app,broker=(rows[name] for name in e.ENVIRONMENTS)
        broker['MQTT_PORT']='0'
        self.assertRaises(b.Hold,e.route_contract,rows)
        rows=inputs()
        rows['.env']['DATABASE_URL']='postgresql://role:stub@other.local/db'
        self.assertRaises(b.Hold,e.route_contract,rows)

    def test_prior_identity_conflict_with_owner_scope(self):
        name='identity/etc/ssh/ssh_host_ed25519_key'
        for ref in ('0'*64,'a'*64):
            self.assertRaises(b.Hold,e.adoption_scope,{name:'b'*64},{'files':{name:ref}},
                              {"workstation":'SECOND'})
