"""Independent offline runtime recipe. No pip, project imports or calls into the old interpreter."""
import base64
import hashlib
import io
import json
import os
import stat
import zipfile
from pathlib import Path, PurePosixPath

import boundary as b
from provenance import LOCK

check=b.check
ENV='lib/python3.12/site-packages'
TAG='cp312-linux-x86_64'
LIMIT=48*1024**2


def payload(folder, name, policy):
    path=folder/name
    st=path.lstat()
    check(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==policy[2]
          and st.st_size<LIMIT,'wheel type or size')
    with os.fdopen(os.open(path,os.O_NOFOLLOW|os.O_RDONLY|os.O_NONBLOCK),'rb') as f:
        data=f.read(st.st_size+1)
    check(len(data)==st.st_size and hashlib.sha256(data).hexdigest()==policy[1],
          'wheel digest')
    return data


def get_wheels(folder):
    """Dedicated, non-production workstation only. Use public TLS metadata and a pinned archive."""
    import urllib.request
    import urllib.parse
    check(folder.is_absolute() and folder.resolve(strict=True)==folder and folder.is_dir(),'wheelhouse path')
    for key,policy in sorted(LOCK.items()):
        name,digest,size=policy
        path=folder/name
        if not os.path.lexists(path):
            project,version=key.split('==')
            with urllib.request.urlopen('https://pypi.org/pypi/'+project+'/'+version+'/json',timeout=18) as res:
                check(res.status==200 and urllib.parse.urlsplit(res.url).hostname=='pypi.org','wheel authority')
                rows=json.loads(res.read(4000000))['urls']
            files=[r for r in rows if r['filename']==name and r['size']==size and
                   r['digests']['sha256']==digest and not r['yanked']]
            check(len(files)==1,'official wheel mismatch')
            url=files[0]['url']
            check(urllib.parse.urlsplit(url).hostname=='files.pythonhosted.org' and
                  url.startswith('https://files.pythonhosted.org/'),'wheel origin')
            with urllib.request.urlopen(url,timeout=30) as res:
                check(res.geturl()==url,'redirected wheel')
                data=res.read(size+1)
            check(len(data)==size and hashlib.sha256(data).hexdigest()==digest,'download mismatch')
            with path.open('xb') as f:
                f.write(data)
        payload(folder,name,policy)
    print('PUBLIC_WHEELS_OK',len(LOCK))


def entries(raw):
    """Materialize wheel library data only. No entrypoint, installer or .pth execution."""
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        check(len(archive.infolist())<=9000,'archive count')
        remaining=144*1024**2
        seen=set()
        for row in archive.infolist():
            name=row.filename.rstrip('/')
            path=PurePosixPath(name)
            mode=row.external_attr>>16
            check(name and str(path)==name and not path.is_absolute() and '..' not in path.parts
                  and '\\' not in name and not stat.S_ISLNK(mode) and not row.flag_bits&1
                  and not mode&0o6000 and name not in seen,'wheel alias')
            seen.add(name)
            if row.is_dir():
                continue
            remaining-=row.file_size
            check(remaining>=0 and row.file_size<=64*1024**2 and
                  stat.S_IFMT(mode) in (0,stat.S_IFREG),'wheel scope')
            if path.parts[0].endswith('.data'):
                if path.parts[1] in ('data','scripts','headers'):
                    continue
                check(path.parts[1] in ('purelib','platlib') and len(path.parts)>2,'foreign scheme')
                path=Path(*path.parts[2:])
            check(path.suffix not in ('.pyc','.pth','.egg-link') and '__pycache__' not in path.parts,
                  'unexpected interpreter hook')
            yield Path(ENV)/path,archive.read(row),bool(mode&0o111)


def recipe(wheels,seed,index):
    """Construct an exact allowlist from the committed interpreter layout and authenticated wheels."""
    import synology as m
    prefix=m.APP+'/.venv/'
    console=m.APP.split('/')[-1]
    expected=set()
    for name in ('bin/activate','bin/python','bin/python3','bin/python3.12','bin/'+console,
                 'lib64','pyvenv.cfg'):
        key=prefix+name
        value=index[key]
        path=seed/key
        if value.startswith('L'):
            check(path.parent.resolve(strict=True)==path.parent and path.is_symlink() and os.readlink(path)==value[1:],'reference symlink drift')
            yield Path(name),value[1:],None
        else:
            check(path.resolve(strict=True)==path and path.is_file() and path.stat().st_size<=65536,
                  'bootstrap file location')
            data=path.read_bytes()
            check(value[:1] in ('X','F') and hashlib.sha256(data).hexdigest()==value[1:],'pinned Python bootstrap drift')
            yield Path(name),data,value.startswith('X')
    # A single data-only path entry; no editable finder or development directory.
    yield Path(ENV)/'production-source.pth',(b.ROOT+'/'+m.APP+'/src\n').encode(),False
    for name,digest,size in sorted(LOCK.values()):
        raw=payload(wheels,name,(name,digest,size))
        for path,data,exe in entries(raw):
            check(path not in expected,'wheel intersection')
            expected.add(path)
            yield path,data,exe


def rebuild(wheels,seed,dest,index):
    import custody as c
    check(not os.path.lexists(dest) and dest.parent.resolve(strict=True)==dest.parent,
          'offline target must be new')
    check(wheels.resolve(strict=True)==wheels and seed.resolve(strict=True)==seed
          and b.nonoverlap(dest,wheels) and b.nonoverlap(dest,seed),'offline input scope')
    dest.mkdir(mode=0o700)
    for path,data,exe in recipe(wheels,seed,index):
        file=dest/path
        file.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
        if exe is None:
            file.symlink_to(data)
        else:
            fd=os.open(file,os.O_WRONLY|os.O_NOFOLLOW|os.O_CREAT|os.O_EXCL,0o700 if exe else 0o600)
            with os.fdopen(fd,'wb') as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
    c.validate_python(dest)
    return c.snapshot(dest,purpose='venv')


def inventory(folder,index,detail=False):
    """Names and counts only. Unverified metadata never authenticates installed code."""
    import synology as m
    import seed
    import re
    prefix=m.APP+'/.venv/'
    tracked=[(k[len(prefix):],v) for k,v in index.items() if k.startswith(prefix)]
    check(tracked and len(tracked)<9000,'Git Python inventory')
    hit=0
    check(folder.is_absolute() and folder.resolve(strict=True)==folder,'runtime source alias')
    remaining=96*1024**2
    for name,pin in tracked:
        try:
            target=folder/name
            check(target.parent.resolve(strict=True)==target.parent and
                  target.lstat().st_size<=12*1024**2,'inventory member cap')
            remaining-=target.lstat().st_size
            if remaining<0:
                break
            if pin.startswith('L'):
                # seed.transfer needs the original repository-relative .venv component.
                if target.is_symlink() and os.readlink(target)==pin[1:]:
                    hit+=1
                continue
            if seed.transfer(folder,Path(name))==pin:
                hit+=1
        except (b.Hold,OSError):
            pass
    print('python_git_subset','MATCH' if hit==len(tracked) else 'DIFFERENT',
          'tracked',len(tracked),'scope=partial')
    site=folder/ENV
    check(site.resolve(strict=True)==site and site.is_dir(),'dependency root')
    def key(s):
        return re.sub('[-_.]+','-',s).lower()
    required={key(k.split('==')[0]):k.split('==')[1] for k in LOCK}
    seen={}
    unknown=0
    for i,p in enumerate(site.iterdir()):
        check(i<2048,'installed distribution cap')
        if not p.name.endswith('.dist-info'):
            continue
        check(not p.is_symlink() and p.is_dir(),'metadata redirect')
        name,version=p.name[:-10].rsplit('-',1)
        if key(name) not in required:
            unknown+=1
            continue
        check(key(name) not in seen,'duplicate package record')
        seen[key(name)]=version
    print('python_lock packages',len(required),'missing',len(required.keys()-seen.keys()),
          'different',sum(seen[k]!=required[k] for k in seen),
          'other',unknown,'trust=REVIEW')
    if detail:
        for name in sorted(required):
            if name not in seen or seen[name]!=required[name]:
                print('lock_rule',name,'MISSING' if name not in seen else 'VERSION_DIFF')
    check(len(required)==len(LOCK),'ambiguous package lock')
    return set(seen)==set(required) and all(seen[n]==v for n,v in required.items())


def recipe_id():
    return hashlib.sha256(json.dumps(LOCK,separators=(',',':'),sort_keys=True).encode()).hexdigest()
