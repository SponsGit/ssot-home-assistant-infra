"""Only tiny private fixtures. No live sources or service engine."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import boundary as b
from fixture import example
import release
import vault


class Recovery(unittest.TestCase):
    def test_registration_counts_and_missing_index(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            root=Path(tmp)
            db=root/'.git'
            for i in range(20):
                for leaf in ('HEAD','index','logs/HEAD','commondir','gitdir'):
                    file=db/'worktrees'/str(i)/leaf
                    file.parent.mkdir(parents=True,exist_ok=True)
                    file.write_text('fixture')
            stash=db/'logs/refs/stash'
            stash.parent.mkdir(parents=True)
            stash.write_text('one\ntwo\n')
            vault.registrations(root)
            stash.write_text('one\n')
            with self.assertRaises(b.Hold):
                vault.registrations(root)
            stash.write_text('one\ntwo\n')
            (db/'worktrees/7/index').write_bytes(b'')
            with self.assertRaises(b.Hold):
                vault.registrations(root)

    def test_synthetic_archive_and_corruption(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            base=Path(tmp)
            source=base/'source'
            target=base/'trial'
            archive=base/'unit.tar'
            source.mkdir()
            target.mkdir()
            (source/'record').write_bytes(b'example')
            (source/'alias').symlink_to('record')
            with archive.open('xb') as f:
                vault.tar('--create','--file=-','--directory',str(source),'.',output=f)
            witness=vault.digest(archive)
            vault.tar('--extract','--file',str(archive),'--directory',str(target))
            vault.tar('--compare','--file',str(archive),'--directory',str(target))
            self.assertEqual(vault.inventory(source),vault.inventory(target))
            self.assertTrue((target/'alias').is_symlink())
            with archive.open('ab') as out:
                out.write(b'drift')
            self.assertNotEqual(vault.digest(archive),witness)
            with self.assertRaises(FileExistsError):
                vault.receipt(archive,{})

    def test_no_live_sync(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            folder=Path(tmp)
            plan=example()
            plan['release']=str(folder/'new')
            calls=[]

            def stub(cwd,*args):
                calls.append((cwd,args))
                return plan['sha']+' refs/heads/main'

            with patch('release.os.geteuid',return_value=plan['writer_uid']), \
                 patch.object(Path,'stat',return_value=type('Stat',(),dict(st_uid=plan['writer_uid'],st_mode=0o40755))()), \
                 patch.object(Path,'resolve',lambda p,**kw:p), patch('release.os.path.lexists',return_value=True):
                with self.assertRaises(b.Hold):
                    release.stage(plan,stub)
                self.assertEqual(calls,[])

    def test_pinned_input(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            f=Path(tmp)/'permit'
            f.write_bytes(b'{}')
            f.chmod(0o600)
            self.assertEqual(b.pinned(f,vault.digest(f)),{})
            with self.assertRaises(b.Hold):
                b.pinned(f,'0'*64)
            f.chmod(0o644)
            with self.assertRaises(b.Hold):
                b.pinned(f,vault.digest(f))

    def test_writer_boundaries(self):
        for role in b.ROLES:
            plan=example()
            mounts=b.layout(plan,role)
            self.assertEqual(mounts[b.ROOT],(plan['release'],False))
            for dest,(src,rw) in mounts.items():
                if dest.endswith('/.env'):
                    self.assertFalse(rw)
                if rw and dest.startswith(b.ROOT+'/'):
                    self.assertIn(dest[len(b.ROOT)+1:],b.STATE[role])
                    self.assertTrue(src.startswith(plan['previous']+'/'))
            if role=='executor':
                self.assertTrue(mounts['/var/lib/ssot/raw'][1])
                self.assertNotIn(b.ROOT+'/runtime-data',mounts)
                self.assertFalse(mounts[b.ROOT+'/runtime-data/live_charging_registration'][1])
                self.assertFalse(mounts[b.ROOT+'/runtime-data/energy_registration'][1])
            with self.assertRaises(b.Hold):
                b.contract(dict(plan,release=plan['previous']+'/alias'))

    def test_effective_mount_drift(self):
        from test_isolation import Engine
        e=Engine('executor')
        e.step('switch')
        with self.assertRaises(b.Hold):
            b.validate(e.plan,e.role,e.new['id'],read=e.inspect,probe=lambda *_:self.fail(),
                       map_flags=lambda _: {b.ROOT:True})

    def test_guard_does_not_run_business_commands(self):
        with patch.object(b,'docker') as cli:
            b.guard_probe('fixture','b'*40)
            args=cli.call_args.args
            cmd=args[args.index('-c')+1]
            self.assertIn('bash -n',cmd)
            self.assertIn('GIT_OPTIONAL_LOCKS',cmd)
            self.assertIn('ssot_require_canonical_production_checkout',cmd)
            for verb in ('--apply','--publish','git fetch','git pull','git config','pip install'):
                self.assertNotIn(verb,cmd)


class ReleaseFixture(unittest.TestCase):
    def test_isolated_git_and_origin_config(self):
        import subprocess
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            root=Path(tmp)
            def run(*cmd):
                return subprocess.run(['git',*cmd],cwd=root,stdout=subprocess.PIPE,check=True,
                                      env={'PATH':'/usr/bin:/bin','HOME':tmp,'GIT_CONFIG_NOSYSTEM':'1'},
                                      stderr=subprocess.DEVNULL).stdout.decode().strip()

            run('init','--initial-branch=main')
            (root/'program').write_text('fixture')
            run('add','program')
            run('-c','user.name=Synthetic','-c','user.email=test@example.invalid','commit','-qm','base')
            sha=run('rev-parse','HEAD')
            run('remote','add','--no-tags','-t','main','origin',release.UPSTREAM)
            run('config','branch.main.remote','origin')
            run('config','branch.main.merge','refs/heads/main')
            run('update-ref','refs/remotes/origin/main',sha)
            release.verify(root,sha)
            b.refs(root,sha)
            with self.assertRaises(b.Hold):
                release.verify(root,'0'*40)
            run('config','core.hooksPath','/tmp/ignored')
            with self.assertRaises(b.Hold):
                release.verify(root,sha)
            (root/'.git/objects/info/alternates').touch()
            with self.assertRaises(b.Hold):
                release.verify(root,sha,lambda *_: self.fail('consulted aliased Git storage'))


class ColdRoundTrip(unittest.TestCase):
    def test_receipts_and_recovered_bytes_with_simulated_devices(self):
        # The unit test models three devices and the cold read-only flag.
        # GNU tar, SHA-256, corruption checks, creation and restore all run for real.
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            root=Path(tmp)
            cold=root/'source'
            out=root/'copy'
            trial=root/'test'
            for folder in (cold,out,trial):
                folder.mkdir(mode=0o700)
            for i in range(20):
                for leaf in ('HEAD','index','gitdir','commondir','logs/HEAD'):
                    p=cold/'.git/worktrees'/str(i)/leaf
                    p.parent.mkdir(parents=True,exist_ok=True)
                    p.write_bytes(b'fixture')
            stash=cold/'.git/logs/refs/stash'
            stash.parent.mkdir(parents=True)
            stash.write_text('fixture\nfixture\n')
            (cold/'scripts').mkdir()
            (cold/'scripts/task').write_text('fixture\n')

            original=Path.stat
            def synthetic_stat(path,*args,**kw):
                result=original(path,*args,**kw)
                if path in (trial,out):
                    info=list(result)
                    info[2]=result.st_dev+(1 if path==trial else 2)
                    return os.stat_result(info)
                return result

            def volume(path):
                return SimpleNamespace(f_flag=os.ST_RDONLY if path==cold else 0,
                                       f_bavail=50000,f_frsize=4096)
            mode=os.umask(0o077)
            self.addCleanup(os.umask,mode)
            with patch.object(Path,'stat',synthetic_stat),patch.object(os,'statvfs',volume):
                size=vault.inventory(cold)
                plan=dict(destination=str(out),restore=str(trial),margin=1024,coverage=vault.REQUIRED,
                          free_quota={str(out):32000000,str(trial):32000000},
                          units=dict(sample=dict(sealed=str(cold),expected=size,covers=sorted(vault.SCOPE))))
                witness=vault.backup(plan,'a'*64)
                assert vault.restore(plan,'a'*64,witness)
                assert vault.inventory(trial/'sample')==size
                self.assertEqual((trial/'sample/scripts/task').read_text(),'fixture\n')
                with self.assertRaises(b.Hold):
                    vault.restore(plan,'a'*64,witness)


if __name__=='__main__':
    unittest.main()
