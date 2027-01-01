"""Cold evidence verification. Usage on live trees, key vaults and Docker roots is forbidden."""
import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time
from pathlib import Path

from boundary import HEX, Hold, absolute, check, nonoverlap, pinned, private_file

SCOPE = {'checkout','active_worktrees','shared_stashes','temporary_contexts','executor',
         'admin','normalizer','service_volumes','ssh_identity','runtime','config','images',
         'private_restore','dsm','evidence'}
# No exclusion patterns. The archive class can point to an existing independently sealed copy.
REQUIRED = {'registrations':20,'stashes':2,'inactive':5,'active':3,'accessible':8,'deferred':12}


def inventory(root):
    """Metadata-only. Count hardlinks once per unit and refuse to traverse other devices."""
    check(root.is_dir() and root.resolve(strict=True)==root, 'immutable input')
    devices=root.stat().st_dev
    todo=[root]
    files=logical=directories=links=0
    inodes={}
    while todo:
        d=todo.pop()
        directories+=1
        with os.scandir(d) as entries:
            for ent in entries:
                st=ent.stat(follow_symlinks=False)
                check(st.st_dev==devices, 'unlisted child volume')
                if stat.S_ISDIR(st.st_mode):
                    todo.append(Path(ent.path))
                elif stat.S_ISLNK(st.st_mode):
                    links+=1
                else:
                    check(stat.S_ISREG(st.st_mode),'special file requires owner review')
                    files+=1
                    if st.st_nlink!=1:
                        seen=inodes.setdefault(st.st_ino,[0,st.st_nlink])
                        seen[0]+=1
                        if seen[0]>1:
                            continue
                    logical+=st.st_size
    check(all(a==b for a,b in inodes.values()), 'hardlink outside snapshot')
    # Generous metadata floor, no savings assumed from compression or sparse files.
    return dict(files=files,directories=directories,links=links,logical=logical,
                reserve=logical+65536*(files+directories+links)+1048576)


def capacity(contract, measure=inventory, free=None):
    check(set(contract['coverage'])==set(REQUIRED) and contract['coverage']==REQUIRED,'scope drift')
    entries=contract['units']
    check(entries and len(entries)<=64,'invalid count')
    archive=absolute(contract['destination'])
    trial=absolute(contract['restore'])
    check(nonoverlap(archive,trial),'output overlap')
    sets=set()
    roots=[]
    required=0
    for ident,unit in entries.items():
        check(re.fullmatch('[a-z][a-z0-9_]{0,40}',ident),'invalid unit')
        scope=set(unit['covers'])
        check(scope and scope<=SCOPE, 'unclassified')
        sets.update(scope)
        if 'external_pin' in unit:
            check(scope=={'evidence'} and HEX.fullmatch(unit['external_pin']) and
                  HEX.fullmatch(unit['independent_restore']) and unit['external_pin']!='0'*64
                  and unit['independent_restore']!='0'*64, 'archive receipt')
            continue
        p=absolute(unit['sealed'])
        check(all(nonoverlap(p,q) for q in [archive,trial,*roots]),'overlap')
        roots.append(p)
        meta=measure(p)
        check(meta['files']>0 and meta==unit['expected'],'inventory drift')
        required+=meta['reserve']
    check(sets==SCOPE and roots,'missing source')
    reserve=contract['margin']
    check(type(reserve) is int and reserve>0, 'quota margin')
    budget={}
    for dest in (archive,trial):
        if free is None:
            check(dest.resolve(strict=True)==dest and dest.is_dir() and not any(dest.iterdir()), 'fresh private volume')
            check(dest.stat().st_uid==os.geteuid() and not dest.stat().st_mode & 0o077,'target ownership')
            fs=os.statvfs(dest)
            check(not fs.f_flag & os.ST_RDONLY,'readonly destination')
            key=dest.stat().st_dev
            check(all(p.stat().st_dev!=key for p in roots),'source alias')
            avail=fs.f_bavail*fs.f_frsize
        else:
            key,avail=free(dest)
        check(key not in budget, 'targets share storage')
        quota=contract['free_quota'][str(dest)]
        check(type(quota) is int and min(avail,quota)>required+reserve, 'space gate')
        budget[key]=avail
    return required+reserve


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()


def tar(*args, output=None):
    with open(os.devnull,'wb') as sink:
        answer=subprocess.run(['/usr/bin/tar','--numeric-owner','--acls','--xattrs',
                              '--xattrs-include=*',*args],stdout=output if output else sink,
                              stderr=subprocess.DEVNULL,timeout=3600,check=False,
                              env={'PATH':'/usr/bin:/bin','LC_ALL':'C'})
        check(answer.returncode==0,'archive verification failed')


def sources(contract):
    for ident,unit in contract['units'].items():
        if 'sealed' in unit:
            p=absolute(unit['sealed'])
            check(p.resolve(strict=True)==p and os.statvfs(p).f_flag & os.ST_RDONLY,'require cold read-only snapshot')
            yield ident,p


def receipt(path, body):
    with path.open('xb') as f:
        f.write(json.dumps(body,sort_keys=True).encode())
        f.flush()
        os.fsync(f.fileno())
    return digest(path)


def registrations(folder):
    git_dir=folder/'.git'
    work=git_dir/'worktrees'
    check(work.resolve(strict=True)==work, 'Git inventory alias')
    children=list(work.iterdir())
    check(len(children)==REQUIRED['registrations'], 'registration count')
    for subtree in children:
        check(subtree.is_dir() and not subtree.is_symlink(), 'registration alias')
        for leaf in ('HEAD','index','gitdir','commondir','logs/HEAD'):
            item=subtree/leaf
            check(item.resolve(strict=True)==item and item.is_file() and item.stat().st_size>0,
                  'incomplete registration')
    stashes=git_dir/'logs/refs/stash'
    check(stashes.resolve(strict=True)==stashes and stashes.stat().st_size<=1048576,
          'stash inventory')
    with stashes.open('rb') as stream:
        check(sum(1 for _ in stream)==REQUIRED['stashes'], 'stash count')


def backup(plan, pin):
    required=capacity(plan)
    target=absolute(plan['destination'])
    check(sum('checkout' in u['covers'] for u in plan['units'].values())==1,'one Git unit')
    hashes={}
    for ident,p in sources(plan):
        if 'checkout' in plan['units'][ident]['covers']:
            registrations(p)
        archive=target/(ident+'.tar')
        with archive.open('xb') as out:
            tar('--create','--one-file-system','--sparse','--file=-','--directory',str(p),'.',output=out)
            out.flush()
            os.fsync(out.fileno())
        tar('--compare','--file',str(archive),'--directory',str(p))
        hashes[ident]=digest(archive)
    return receipt(target/'inventory.json',dict(plan=pin,hashes=hashes,reserve=required,decision='HOLD'))


def restore(plan, pin, witness):
    root=absolute(plan['destination'])
    target=absolute(plan['restore'])
    check(target.resolve(strict=True)==target and root.resolve(strict=True)==root and nonoverlap(root,target),
          'restore overlap')
    check(target.is_dir() and target.stat().st_uid==os.geteuid() and not target.stat().st_mode & 0o077
          and not any(target.iterdir()) and root.stat().st_dev!=target.stat().st_dev,'private empty recovery volume')
    saved=pinned(root/'inventory.json',witness)
    check(saved['plan']==pin and saved['decision']=='HOLD','pin drift')
    units=dict(sources(plan))
    check(set(units)==set(saved['hashes']) and set(p.name for p in root.iterdir())==
          {'inventory.json'}|{name+'.tar' for name in units},'incomplete set')
    for ident,source in units.items():
        check(nonoverlap(source,target) and source.stat().st_dev!=target.stat().st_dev, 'source alias')
        a=root/(ident+'.tar')
        check(re.fullmatch('[a-z][a-z0-9_]{0,40}',ident), 'archive identifier')
        private_file(a)
        check(digest(a)==saved['hashes'][ident],'archive damaged')
    for ident,source in units.items():
        folder=target/ident
        folder.mkdir(mode=0o700)
        a=root/(ident+'.tar')
        tar('--extract','--same-owner','--same-permissions','--file',str(a),'--directory',str(folder))
        if 'checkout' in plan['units'][ident]['covers']:
            registrations(folder)
        check(inventory(folder)==plan['units'][ident]['expected'],'restore inventory')
        tar('--compare','--file',str(a),'--directory',str(folder))
        tar('--compare','--file',str(a),'--directory',str(source))
        check(digest(a)==saved['hashes'][ident],'archive changed')
    return receipt(target/'rehearsal.json',dict(decision='HOLD',inventory=witness,units=len(units)))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['size','budget','archive','restore'])
    parser.add_argument('input',type=Path)
    parser.add_argument('--pin')
    parser.add_argument('--witness')
    parser.add_argument('--permit',type=Path)
    parser.add_argument('--ticket')
    a=parser.parse_args()
    try:
        if a.stage=='size':
            print(json.dumps(inventory(a.input)))
            return 0
        data=pinned(a.input,a.pin)
        if a.stage=='budget':
            print('required_per_destination_bytes',capacity(data))
            return 0
        check(os.geteuid()==0 and a.ticket and a.permit,'owner only')
        permit=pinned(a.permit,a.ticket)
        check(permit['stage']==a.stage and permit['plan']==a.pin and permit['witness']==a.witness
              and permit['not_before']<=time.time()<permit['until']<=permit['not_before']+3600
              and all(HEX.fullmatch(permit[x]) and permit[x]!='0'*64 for x in
                      ('nonvolatile_escrow','cold_writers','private_encrypted_volumes','scope_review')),
              'recovery approval')
        os.umask(0o077)
        if a.stage=='archive':
            check(a.witness is None,'unexpected receipt')
            print('external_pin_required',backup(data,a.pin))
        else:
            print('restore_receipt_required',restore(data,a.pin,a.witness))
        return 0
    except Exception:
        print('HOLD',file=sys.stderr)
        return 2


if __name__=='__main__':
    raise SystemExit(main())
