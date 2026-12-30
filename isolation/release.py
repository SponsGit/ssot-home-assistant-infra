"""Only prepare a NEW disconnected release directory. Never fetch inside a live tree."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time

from boundary import PROJECT, STATE, HEX, absolute, check, contract, paths, pinned

UPSTREAM = 'https://github.com/SponsGit/ssot-home-assistant.git'


def git(cwd, *args):
    env = dict(PATH='/usr/bin:/bin', HOME='/nonexistent', GIT_CONFIG_NOSYSTEM='1',
               GIT_CONFIG_GLOBAL='/dev/null', GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0',
               GIT_ALLOW_PROTOCOL='https', GIT_NO_REPLACE_OBJECTS='1', LC_ALL='C')
    cmd = ['/usr/bin/git', '-c', 'core.hooksPath=/dev/null', '-c', 'core.fsmonitor=false',
           '-c', 'maintenance.auto=false', '-c', 'gc.auto=0', *args]
    # Optional site helper must use an existing non-interactive read-only broker.
    broker=Path('/usr/local/libexec/ssot-github-reader')
    if broker.exists():
        check(broker.resolve(strict=True)==broker and broker.is_file() and broker.stat().st_uid==0
              and not broker.stat().st_mode & 0o022, 'untrusted broker')
        cmd[1:1]=['-c','credential.helper='+str(broker)]
    p = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, timeout=300)
    check(p.returncode == 0, 'release Git gate')
    return p.stdout.decode().strip()


def verify(root, sha, invoke=git):
    check(root.resolve(strict=True)==root and (root/'.git').is_dir(), 'physical checkout')
    check((root/'.git').resolve()==root/'.git', 'gitdir alias')
    for item in ('worktrees','commondir','objects/info/alternates','objects/info/http-alternates',
                 'info/grafts','modules','refs/replace','shallow','config.worktree'):
        check(not os.path.lexists(root/'.git'/item), 'shared history')
    check(invoke(root,'rev-parse','--path-format=absolute','--git-common-dir')==str(root/'.git'),
          'shared metadata')
    check(invoke(root,'remote')=='origin' and invoke(root,'remote','get-url','--all','origin')==UPSTREAM,
          'origin drift')
    keys=invoke(root,'config','--local','--no-includes','--name-only','--list').splitlines()
    allowed={'core.repositoryformatversion','core.filemode','core.bare','core.logallrefupdates',
             'remote.origin.url','remote.origin.fetch','remote.origin.tagopt','branch.main.remote','branch.main.merge'}
    check(set(keys)<=allowed and len(keys)==len(set(keys)), 'unreviewed Git setting')
    check(invoke(root,'config','--local','--get','remote.origin.fetch')==
          '+refs/heads/main:refs/remotes/origin/main', 'unexpected refspec')
    check(invoke(root,'config','--local','--get','remote.origin.tagopt')=='--no-tags', 'tag drift')
    check(invoke(root,'symbolic-ref','HEAD')=='refs/heads/main', 'branch drift')
    for ref in ('HEAD','refs/remotes/origin/main'):
        check(invoke(root,'rev-parse','--verify',ref)==sha, 'unapproved commit')
    check(not invoke(root,'status','--porcelain','--untracked-files=normal'), 'dirty release')
    check(not any(line.startswith('160000 ') for line in invoke(root,'ls-files','--stage').splitlines()) and
          all(mode=='H' for mode in (s[:1] for s in invoke(root,'ls-files','-v').splitlines())),
          'nonstandard index')
    mounts=[sub for dirs in STATE.values() for sub in dirs]
    mounts.extend(['.env',PROJECT+'/.env','runtime-data/energy_registration','runtime-data/live_charging_registration'])
    check(not invoke(root,'ls-files','--',*mounts), 'tracked state')


def stage(plan, invoke=git):
    root=absolute(plan['release'])
    parent=root.parent
    check(os.geteuid()==plan['writer_uid'] and os.geteuid()>0, 'release principal')
    check(parent.resolve(strict=True)==parent and parent.stat().st_uid==os.geteuid()
          and not parent.stat().st_mode & 0o022 and not os.path.lexists(root), 'fresh destination only')
    check(not any(absolute(plan['release'])==p or p in absolute(plan['release']).parents
                  for p in (Path('/ssot'),Path('/home'),Path('/tmp'))), 'unsafe release destination')
    check(invoke(parent,'ls-remote','--exit-code',UPSTREAM,'refs/heads/main').split()==
          [plan['sha'],'refs/heads/main'], 'canonical pin moved')
    root.mkdir(mode=0o755)
    invoke(parent,'clone','--no-local','--single-branch','--branch','main','--no-tags',UPSTREAM,str(root))
    verify(root,plan['sha'],invoke)
    for sub in {rel for dirs in STATE.values() for rel in dirs}:
        dest=root/sub
        check(dest.resolve()==dest, 'mount alias')
        dest.mkdir(mode=0o755,parents=True,exist_ok=True)
    for name in ('.env',PROJECT+'/.env'):
        target=root/name
        check(target.resolve()==target,'config alias')
        target.touch(mode=0o600,exist_ok=False)
    verify(root,plan['sha'],invoke)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['stage','audit'])
    parser.add_argument('plan',type=Path)
    parser.add_argument('--pin',required=True)
    parser.add_argument('--permit',type=Path)
    parser.add_argument('--ticket')
    a=parser.parse_args()
    try:
        plan=pinned(a.plan,a.pin)
        contract(plan)
        check(os.geteuid()==plan['writer_uid'], 'writer only')
        if a.action=='stage':
            auth=pinned(a.permit,a.ticket)
            check(auth['plan']==a.pin and auth['scope']=='stage' and
                  auth['not_before']<=time.time()<auth['until']<=auth['not_before']+900 and
                  all(HEX.fullmatch(auth[k]) and auth[k]!='0'*64 for k in ('identity','backup','restore','review')),
                  'owner authorization')
            os.umask(0o022)
            stage(plan)
        else:
            verify(absolute(plan['release']),plan['sha'])
            for role in plan['roles']:
                paths(plan,role)
        print('REVIEW_HOST_ACL_AND_ALIASES')
        return 0
    except Exception:
        print('HOLD',file=sys.stderr)
        return 2


if __name__=='__main__':
    raise SystemExit(main())
