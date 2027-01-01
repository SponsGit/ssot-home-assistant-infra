"""Synthetic mount namespace and disposable, engine-free receipt fixtures."""
import io
import os
import unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack, redirect_stdout
from tempfile import TemporaryDirectory

import boundary as b
import custody as c
import evidence as ev
import synology as m


class ShareProof(unittest.TestCase):
    def setUp(self):
        stack=ExitStack()
        self.addCleanup(stack.close)
        self.stack=stack
        self.base=Path(stack.enter_context(TemporaryDirectory())).resolve()
        self.vol=self.base/'volume1'
        self.alias=self.vol/c._SHARES.relative_to(c._VOLUME)
        self.device=b'0:42'
        self.volume=(self.device,c._ORIGIN,self.vol,b'15',frozenset([b'rw']),b'btrfs',b'fixture',b'rw')
        self.rows=[self.volume]
        for share in ('docker','HomeAssistant'):
            self.rows.append((self.device,c._ORIGIN/share,self.alias/share,
                              b'16' if share=='docker' else b'17',*self.volume[4:]))
            for root in (self.vol/share,self.alias/share):
                (root/'source').mkdir(parents=True)
                (root/'source'/'entry').write_bytes(b'synthetic')
        stack.enter_context(patch.object(c,'_VOLUME',self.vol))
        stack.enter_context(patch.object(c,'_SHARES',self.alias))
        stack.enter_context(patch.object(m,'TREE',self.vol/'protected'))
        self.input=self.vol/'docker/source/entry'
        self.login=self.alias/'HomeAssistant/source/entry'
        self.special='identity/run/secrets/ha_root_ed25519'
        self.real=c._mount_object
        self.objects=stack.enter_context(patch.object(c,'_mount_object',side_effect=self.view))

    def view(self,path,oid,directory):
        # Model only the bind. Real inode, owner, mode and filesystem flags on disk.
        if self.alias in path.parents:
            rel=path.relative_to(self.alias)
            self.assertEqual(oid,b'16' if rel.parts[0]=='docker' else b'17')
            path=self.vol/rel
        else:
            self.assertEqual(oid,b'15')
        return tuple(c.fingerprint(path.lstat())),os.statvfs(path).f_flag

    def prove(self,name,path,rows=None,kind='input'):
        return c._legacy_input(name,kind,path,rows or self.rows)

    def test_exact_docker_forward_and_integration_reverse(self):
        for name,path in (('.env',self.input),(self.special,self.login)):
            self.assertEqual(len(self.prove(name,path)),3)
            self.assertRaises(b.Hold,c.no_redirect,path,[r[:3] for r in self.rows])
        self.assertRaises(b.Hold,self.prove,self.special,self.vol/'HomeAssistant/source/entry')
        self.assertRaises(b.Hold,self.prove,'.env',self.alias/'docker/source/entry')

    def test_wrong_device_root_options_hidden_layer_and_third_alias(self):
        vol,docker,ha=self.rows
        for change in ({0:b'1:9'},{1:c._ORIGIN/'docker2'},{3:vol[3]},
                       {4:frozenset([b'ro'])},{5:b'other'},{6:b'unexpected'}):
            alt=tuple(change.get(k,v) for k,v in enumerate(docker))
            self.assertRaises(b.Hold,self.prove,'.env',self.input,[vol,alt,ha])
        for extra in (docker,vol,(self.device,docker[1],self.base/'extra',b'81',*vol[4:]),
                      (self.device,c._ORIGIN,self.base/'volume-copy',b'90',*vol[4:])):
            self.assertRaises(b.Hold,self.prove,'.env',self.input,self.rows+[extra])

    def test_nested_or_covering_mount_on_either_view(self):
        for key,input_ in (('.env',self.input),(self.special,self.login)):
            share='docker' if key=='.env' else 'HomeAssistant'
            for root in (self.alias/share,self.vol/share):
                for sub in ('source','source/entry','source/entry/hidden'):
                    foreign=(b'1:2',Path('/'),root/sub,b'99',*self.volume[4:])
                    self.assertRaises(b.Hold,self.prove,key,input_,self.rows+[foreign])

    def test_identical_bytes_do_not_establish_identity(self):
        def separate(path,oid,directory):
            return tuple(c.fingerprint(path.lstat())),os.statvfs(path).f_flag
        self.objects.side_effect=separate
        self.assertRaises(b.Hold,self.prove,'.env',self.input)
        for adverse in ('device','inode','access'):
            def tamper(path,oid,directory):
                fp,flags=self.view(path,oid,directory)
                if oid!=b'15' and not directory:
                    if adverse=='access':
                        return fp,flags^1
                    fp=list(fp)
                    fp[int(adverse=='inode')]+=1
                return tuple(fp),flags
            self.objects.side_effect=tamper
            self.assertRaises(b.Hold,self.prove,self.special,self.login)

    def test_real_descriptor_mount_symlink_and_replacement(self):
        fd=os.open(self.input,os.O_PATH|os.O_NOFOLLOW)
        try:
            with open('/proc/self/fdinfo/'+str(fd),'rb') as f:
                mid,=[row.split()[1] for row in f if row.startswith(b'mnt_id:')]
        finally:
            os.close(fd)
        self.real(self.input,mid,False)
        self.assertRaises(b.Hold,self.real,self.input,b'0',False)
        link=self.base/'redirect'
        link.symlink_to(self.input)
        self.assertRaises(b.Hold,self.real,link,mid,False)
        other=self.base/'other'
        other.write_bytes(b'synthetic')
        with patch.object(Path,'lstat',return_value=other.stat()):
            self.assertRaises(b.Hold,self.real,self.input,mid,False)

    def test_unrelated_bind_venv_protected_destinations_stay_strict(self):
        for name,kind in (('identity/unexpected','input'),(ev.VENV,'venv'),('new-env','input'),
                          ('identity'+b.SSH_AUTH,'input'),('state','state'),('runtime','venv')):
            self.assertRaises(b.Hold,self.prove,name,self.input,None,kind)
        for name in ('production','approval','runtime','state','logs'):
            path=self.vol/name
            path.mkdir()
            extra=(self.device,c._ORIGIN/name,self.base/('alias-'+name))
            self.assertRaises(b.Hold,c.no_redirect,path,[x[:3] for x in self.rows]+[extra])
        self.assertRaises(b.Hold,c.no_redirect,self.input,[x[:3] for x in self.rows])


    def test_exact_input_scope_and_non_production_slot(self):
        for slot in ('.env',m.APP+'/.env','engine.env','identity/etc/ssh/sshd_config',
                     'identity/etc/ssh/ssh_host_ed25519_key','identity/etc/ssh/ssh_host_rsa_key.pub'):
            self.assertTrue(self.prove(slot,self.input))
        for slot in ('env2','identity/etc/ssh/ssh_host_ed25519_key.old','identity/run/secrets/other'):
            self.assertRaises(b.Hold,self.prove,slot,self.input)
        with patch.object(m,'TREE',self.vol/'docker'/'source'):
            self.assertRaises(b.Hold,self.prove,'.env',self.input)

    def test_authorization_directory_and_exact_user_have_the_same_peer(self):
        name='identity'+b.SSH_AUTH
        folder=self.input.parent
        with patch.object(m,'HOME','/home/entry'):
            self.assertTrue(self.prove(name,folder,None,'authorization'))
            nested=(b'5:2',Path('/'),self.alias/'docker/source/entry',b'62',*self.volume[4:])
            self.assertRaises(b.Hold,self.prove,name,folder,self.rows+[nested],'authorization')

    def test_approval_scope_fail_closed_when_peer_origin_or_ancestry_is_ambiguous(self):
        ordinary,docker,home=self.rows
        for suspect in (self.alias/'Docker',self.vol/'elsewhere',self.alias/'docker2'):
            fake=(*docker[:2],suspect,*docker[3:])
            self.assertRaises(b.Hold,self.prove,'.env',self.input,[ordinary,fake,home])
        self.assertRaises(b.Hold,self.prove,self.special,self.login,[ordinary,docker])
        self.assertRaises(b.Hold,self.prove,self.special,self.login,[ordinary,docker,(*home[:1],docker[1],*home[2:])])
        self.assertRaises(b.Hold,self.prove,self.special,self.login,[ordinary,docker,home,home])
        self.assertRaises(b.Hold,self.prove,'.env',self.input,[ordinary,docker,home,(*home[:2],self.alias,*home[3:])])

    def test_metadata_profile_and_linux_inventory_are_separate(self):
        with patch('builtins.open',return_value=io.BytesIO(
                b'15 1 0:42 /@syno /volume1 rw shared:2 - btrfs fixture rw\n'
                b'16 15 0:42 /@syno/docker /volume1/bind rw - btrfs fixture rw\n')):
            rows=list(c.mount_roots(detailed=True))
        self.assertEqual(rows[1][3],b'16')
        self.assertEqual(rows[1][4:],rows[0][4:])
        self.assertTrue(all(len(item)==3 for item in c.mount_roots()))

    def test_final_input_drift_or_redirect_prevents_success(self):
        source={'.env':(self.input,'input')}
        proof={'.env':c.snapshot(self.input)}
        with patch.object(c,'approval',return_value=proof),patch.object(c,'sources',return_value=source), \
             patch.object(ev,'check_receipt_and_drift',return_value=source),patch.object(c,'markers',return_value=[]), \
             patch.object(c,'mount_roots',side_effect=[self.rows,self.rows+[self.rows[-1]]]):
            self.assertRaises(b.Hold,c.check_inputs,{'previous':str(self.input.parent)})


    def test_receipt_snapshot_rechecks_peers_before_return(self):
        source={'.env':(self.input,'input')}
        proof={'.env':c.snapshot(self.input)}
        with patch.object(c,'approval',return_value=proof),patch.object(c,'sources',return_value=source), \
             patch.object(ev,'check_receipt_and_drift',return_value=source),patch.object(c,'markers',return_value=[]), \
             patch.object(c,'mount_roots',return_value=self.rows):
            self.assertEqual(c.check_inputs({'previous':str(self.input.parent)}),proof)
            def change(*args,**kwargs):
                original=self.view(*args,**kwargs)
                if self.objects.call_count>6:
                    return (original[0]+(1,),original[1])
                return original
            self.objects.reset_mock()
            self.objects.side_effect=change
            self.assertRaises(b.Hold,c.check_inputs,{'previous':str(self.input.parent)})

    def test_synthetic_realpath_both_views_use_procfs(self):
        # Validate all descriptor code against the local kernel. No bind or namespace change.
        actual=max((row for row in c.mount_roots(detailed=True) if row[2] in self.input.parents),
                   key=lambda row:len(row[2].parts))
        def view(path,oid,directory):
            source=self.vol/path.relative_to(self.alias) if self.alias in path.parents else path
            return self.real(source,actual[3],directory)
        self.objects.side_effect=view
        self.assertTrue(self.prove('.env',self.input))
        self.assertTrue(self.prove(self.special,self.login))

class ReceiptOnly(unittest.TestCase):
    def test_existing_receipt_never_written_or_renewed(self):
        with ExitStack() as stack:
            folder=Path(stack.enter_context(TemporaryDirectory()))
            path=folder/ev.CERTIFICATE
            with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as proof_file:
                proof_file.write('fixture')
            initial=c.fingerprint(path.lstat())
            row=dict.fromkeys(('id','pid','mounts','state'),7)
            proof={'files':{'fixture':'value'}}
            def stub(obj,member,value):
                return stack.enter_context(patch.object(obj,member,return_value=value))
            stub(os,'geteuid',0)
            stub(b,'private_file',None)  # DSM uid zero is simulated, never change the fixture owner.
            stack.enter_context(patch.object(m,'ENGINE','stub'))
            stack.enter_context(patch.object(m,'TREE',folder/'empty'))
            stack.enter_context(patch.object(ev,'GITHUB',{'workstation':'SECOND'},create=True))
            for obj,function in ((m,'save'),(m,'engine'),(ev,'certify'),(m,'prepare')):
                stub(obj,function,None).side_effect=AssertionError
            stub(ev,'locations',(folder,None))
            reader=stub(ev,'private_receipt',proof)
            stub(c,'audit_engine',None)
            stub(ev,'read_plan',({},row))
            stub(ev,'abi_probe',None)
            verify=stub(c,'check_inputs',proof['files'])
            again=stub(m,'inspect',row)
            def read():
                with redirect_stdout(io.StringIO()):
                    m.dispatch(['validate-receipt'],{})
            read()
            verify.assert_called_once_with({})
            again.return_value=dict(row,pid=8)
            self.assertRaises(b.Hold,read)
            again.return_value=row
            verify.return_value={'changed':1}
            self.assertRaises(b.Hold,read)
            verify.return_value=proof['files']
            reader.side_effect=[proof,{'files':{}}]
            self.assertRaises(b.Hold,read)
            self.assertEqual(initial,c.fingerprint(path.lstat()))
