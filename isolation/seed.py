"""Portable, private release seed. Works on DSM without a host Git or credentials."""
import hashlib
import json
import os
import stat
from pathlib import Path

from boundary import check

PIN = 'b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f'
URL = 'https://github.com/SponsGit/ssot-home-assistant.git'
LIMIT = 128*1024*1024
BASE = Path('.git')


def transfer(source, relative, dest=None):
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


def manifest(source):
    """Run only in the independently verified developer seed. Ship hashes in the owner kit."""
    import subprocess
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
    return {str(p):transfer(source,p) for p in files+packs+[BASE/'index']}


def materialize(source,dest,index):
    check(not os.path.lexists(dest) and source.resolve(strict=True)==source, 'new target only')
    dest.mkdir(mode=0o755)
    for name,pin in index.items():
        path=Path(name)
        check(not path.is_absolute() and '..' not in path.parts and str(path)==name,'manifest traversal')
        check(transfer(source,path,dest)==pin,'pinned file drift')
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
