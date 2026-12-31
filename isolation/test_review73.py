"""Focused DSM07.3 mode authority, SSH multiplicity and two-client tests."""
import base64
import hashlib
import io
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch,MagicMock

import boundary as b
import evidence as ev
import seed
from test_release07 import synthetic


class Review(unittest.TestCase):
    def tree(self,mode,ref,raw=b'abc',oid=None):
        oid=oid or hashlib.sha1(b'blob 3\0abc').hexdigest().encode()
        record=mode+b' blob '+oid+b'\tjob\0'
        worker=MagicMock()
        worker.stdin=io.BytesIO()
        worker.stdout=io.BytesIO(oid+b' blob 3\n'+raw+b'\n')
        worker.wait.return_value=0
        with patch.object(seed.subprocess,'check_output',return_value=record), \
             patch.object(seed.subprocess,'Popen') as process:
            process.return_value.__enter__.return_value=worker
            return seed.tree_inventory(Path('/synthetic'),'fixture',{'job':ref})

    def test_git_is_authority_in_both_directions(self):
        digest=hashlib.sha256(b'abc').hexdigest()
        self.assertEqual(self.tree(b'100644','X'+digest),{'job':'F'+digest})
        self.assertEqual(self.tree(b'100755','F'+digest),{'job':'X'+digest})

    def test_never_normalize_bad_content_or_fake_object(self):
        digest=hashlib.sha256(b'abc').hexdigest()
        for mode,ref,data in [(b'100644','X'+digest,b'bad'),(b'100755','F'+'0'*64,b'abc'),
                              (b'120000','X'+digest,b'abc'),(b'160000','X'+digest,b'abc')]:
            with self.assertRaises(b.Hold):
                self.tree(mode,ref,data)

    def test_two_accounts_preserve_both_sources_and_require_two_proofs(self):
        rows=synthetic()
        project=rows[ev.ENVIRONMENTS[1]]
        project.update(MQTT_USERNAME='other-user',MQTT_PASSWORD='other-password')
        ev.contracts(rows)
        roles=[]
        def prove(prompt):
            role,field=prompt.split(' / ')
            roles.append((role,field))
            return rows[ev.ENVIRONMENTS[('root','project','normalizer').index(role)]][field]
        files={key:(Path('/synthetic'),None) for key in rows}
        with patch.object(ev,'config_files',return_value=rows),patch.object(ev,'read_credential',side_effect=prove):
            ev.verify_config_by_source(files,None)
        for key in ('MQTT_USERNAME','MQTT_PASSWORD'):
            self.assertIn(('normalizer',key),roles)
            self.assertIn(('project',key),roles)

    def test_service_input_cannot_replace_the_other(self):
        rows=synthetic()
        project=rows[ev.ENVIRONMENTS[1]]
        project.update(MQTT_USERNAME='other-user',MQTT_PASSWORD='other-password')
        files={key:(Path('/synthetic'),None) for key in rows}
        with patch.object(ev,'config_files',return_value=rows), \
             patch.object(ev,'read_credential',side_effect=lambda prompt:rows['engine.env'].get(
                 prompt.split(' / ')[1],'unverified')):
            with self.assertRaises(b.Hold):
                ev.verify_config_by_source(files,None)

    def test_partial_or_mixed_account_and_endpoint_drift_fail(self):
        for delta in [dict(MQTT_USERNAME='other'),dict(MQTT_PASSWORD='other-password'),
                      dict(MQTT_USERNAME='other',MQTT_PASSWORD='fixture-password'),
                      dict(MQTT_HOST='other.invalid'),dict(MQTT_PORT='1999')]:
            rows=synthetic()
            rows[ev.ENVIRONMENTS[1]].update(delta)
            with self.assertRaises(b.Hold):
                ev.contracts(rows)

    def test_recognized_plus_duplicate_or_extra_never_approved(self):
        scheme=b'ssh-ed25519'
        pub=len(scheme).to_bytes(4,'big')+scheme+(32).to_bytes(4,'big')+b'A'*32
        record=scheme+b' '+base64.b64encode(pub)+b' concealed-name\n'
        for second in (record,record.replace(base64.b64encode(pub),base64.b64encode(pub[:-1]+b'B')),
                       b'restricted invalid\n'):
            buf=io.StringIO()
            files={'identity'+b.SSH_AUTH:(Path('/keys'),None),'identity/etc/ssh/sshd_config':(Path('/server'),None)}
            canonical=dict(login=hashlib.sha256(pub).hexdigest(),server=hashlib.sha256(b'cfg').hexdigest())
            with patch.object(b,'authorization',return_value=(Path('/keys'),Path('/keys/dev'))), \
                 patch.object(os,'scandir') as scan,patch.object(ev,'bounded',side_effect=lambda p:
                    record+second if p.name=='dev' else b'cfg'),redirect_stdout(buf):
                scan.return_value.__enter__.return_value=[]
                self.assertFalse(ev.report('auth',lambda:ev.ssh_detail(files,canonical)))
            self.assertIn('pinned_login_positions [1',buf.getvalue())
            self.assertNotIn('concealed-name',buf.getvalue())
            self.assertNotIn(canonical['login'],buf.getvalue())
