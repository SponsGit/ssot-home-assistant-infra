"""Portable, private release seed. Works on DSM without a host Git or credentials."""
import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path

from boundary import check

PIN = 'b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f'
URL = 'https://github.com/SponsGit/ssot-home-assistant.git'
LIMIT = 128*1024*1024
BASE = Path('.git')


def transfer(source, relative, dest=None, expected=None):
    """No executable operations on imported files, no copied local Git settings."""
    path=source/relative
    st=path.lstat()
    check(path.parent.resolve(strict=True)==path.parent and st.st_size<=LIMIT,
          'seed alias or oversize')
    target=dest/relative if dest else None
    if target:
        target.parent.mkdir(parents=True,exist_ok=True)
        check(target.parent.resolve(strict=True)==target.parent,'destination redirect')
    if stat.S_ISLNK(st.st_mode):
        link=os.readlink(path)
        check(link in ('python3','/usr/bin/python3','lib') and '.venv' in relative.parts,'link drift')
        if target:
            os.symlink(link,target)
        return 'L'+link
    check(stat.S_ISREG(st.st_mode) and st.st_nlink==1,'unsupported file')
    key=hashlib.sha256()
    executable=bool(st.st_mode & 0o111) and '.git' not in relative.parts
    if expected is not None:
        check(dest is not None and expected[0] in ('F','X'),'canonical destination only')
        executable=expected[0]=='X'
    with os.fdopen(os.open(path,os.O_NOFOLLOW|os.O_RDONLY|os.O_NONBLOCK),'rb') as src:
        check(os.path.samestat(st,os.fstat(src.fileno())),'input changed')
        out=target.open('xb') if target else None
        try:
            count=0
            while True:
                chunk=src.read(262144)
                if not chunk:
                    break
                count+=len(chunk)
                check(count<=st.st_size,'source grew')
                key.update(chunk)
                if out:
                    out.write(chunk)
            check(count==st.st_size,'short input')
            if target:
                os.fchmod(out.fileno(),0o755 if executable else 0o644)
        finally:
            if out:
                out.close()
    return ('X' if executable else 'F')+key.hexdigest()


def tree_inventory(source,pin,index):
    """Derive content and permission from the same commit, never from checkout mode bits."""
    def git(*args):
        return ['/usr/bin/git','--no-optional-locks','--no-replace-objects','-c','core.fsmonitor=false',*args]
    records=subprocess.check_output(git('ls-tree','-rz',pin),cwd=source,timeout=15)
    expected={name for name in index if not name.startswith('.git/')}
    result={}
    mapping={b'100644':'F',b'100755':'X',b'120000':'L'}
    check(records.endswith(b'\0') and len(records)<8*1024**2,'tree framing')
    with subprocess.Popen(git('cat-file','--batch'),cwd=source,stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as reader:
        try:
            for record in records[:-1].split(b'\0'):
                meta,raw=record.split(b'\t',1)
                mode,kind,oid=meta.split()
                name=raw.decode('utf-8')
                check(name in expected and name not in result and mode in mapping and kind==b'blob',
                      'unexpected tree member')
                reader.stdin.write(oid+b'\n')
                reader.stdin.flush()
                header=reader.stdout.readline(128).split()
                check(len(header)==3 and header[:2]==[oid,b'blob'] and header[2].isdigit(),
                      'blob framing')
                size=int(header[2])
                check(size<=LIMIT,'blob budget')
                data=reader.stdout.read(size)
                check(len(data)==size and reader.stdout.read(1)==b'\n' and
                      hashlib.sha1(b'blob '+header[2]+b'\0'+data).hexdigest().encode()==oid,
                      'Git object verification')
                ref=index[name]
                if mode==b'120000':
                    check(ref=='L'+data.decode() and '/.venv/' in name,'link divergence')
                else:
                    check(ref[0] in ('X','F') and hashlib.sha256(data).hexdigest()==ref[1:],
                          'Git content divergence')
                result[name]=mapping[mode]+ref[1:]
            reader.stdin.close()
            check(reader.wait(timeout=10)==0 and result.keys()==expected,'incomplete Git tree')
        finally:
            if reader.poll() is None:
                reader.kill()
    result.update((name,v) for name,v in index.items() if name.startswith('.git/'))
    return result


def manifest(source):
    """Run only in the independently verified developer seed. Ship hashes in the owner kit."""
    check(source!=Path('/ssot') and Path('/ssot') not in source.parents, 'development only')
    def git(*args):
        return subprocess.check_output(['/usr/bin/git','--no-optional-locks','-c','core.fsmonitor=false',
                                        *args],cwd=source,stderr=subprocess.DEVNULL,timeout=40)
    check(git('rev-parse','HEAD','origin/main').split()==[PIN.encode()]*2,'pin')
    check(git('rev-parse','--path-format=absolute','--git-common-dir').decode().strip()==str(source/'.git')
          and git('remote','get-url','origin').decode().strip()==URL,'source identity')
    check(not git('status','--porcelain') and not (source/'.git/objects/info/alternates').exists(),'source drift')
    files=[Path(s.decode()) for s in git('ls-files','-z').split(b'\0') if s]
    check(not any(p.name=='.env' for p in files),'private input')
    packs=[p.relative_to(source) for p in (source/'.git/objects/pack').iterdir() if p.suffix in ('.pack','.idx')]
    check(len(packs)==2 and len({p.stem for p in packs})==1,'standalone pack')
    records={str(p):transfer(source,p) for p in files+packs+[BASE/'index']}
    return tree_inventory(source,PIN,records)


def materialize(source,dest,index):
    check(not os.path.lexists(dest) and source.resolve(strict=True)==source, 'new target only')
    dest.mkdir(mode=0o755)
    for name,pin in index.items():
        path=Path(name)
        check(not path.is_absolute() and '..' not in path.parts and str(path)==name,'manifest traversal')
        check(transfer(source,path,dest,pin)==pin,'pinned file drift')
        check(transfer(dest,path)==pin,'target filesystem cannot reproduce Git mode')
    git=dest/BASE
    for name in ['refs/heads/main','refs/remotes/origin/main','HEAD','config']:
        f=git/name
        f.parent.mkdir(parents=True,exist_ok=True)
        with f.open('x') as out:
            if name=='config':
                out.write('[core]\n\trepositoryformatversion = 0\n\tfilemode = true\n\tbare = false\n'
                          '\tlogallrefupdates = true\n[remote "origin"]\n\turl = '+URL+'\n'
                          '\tfetch = +refs/heads/main:refs/remotes/origin/main\n\ttagOpt = --no-tags\n'
                          '[branch "main"]\n\tremote = origin\n\tmerge = refs/heads/main\n')
            else:
                out.write(('ref: refs/heads/main' if name=='HEAD' else PIN)+'\n')
