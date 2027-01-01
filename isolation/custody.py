"""RELEASE-06: DSM-only custody. Never import or execute a file from the legacy tree."""
import hashlib
import json
import os
import re
import stat
from pathlib import Path

import boundary as b

check = b.check
VERSION = 'DSM10.1'
LIMIT = 384 * 1024 * 1024
MAX_FILES = 24000


def fingerprint(info):
    return [info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def no_acl(path):
    # Unknown ACL semantics on DSM must not become an implicit POSIX pass.
    names = os.listxattr(path, follow_symlinks=False)
    check(not any('acl' in key.lower() for key in names), 'extended ACL requires private release area')


def anchor(path, owner=0, private=True):
    """Check replacement rights from filesystem root through the bind root."""
    check(path.is_absolute() and path.resolve(strict=True) == path, 'indirect release path')
    proof = []
    for part in list(reversed(path.parents)) + [path]:
        st = part.lstat()
        check(stat.S_ISDIR(st.st_mode) and st.st_uid == (owner if part == path else 0)
              and not st.st_mode & (0o077 if private and part == path else 0o022),
              'untrusted release ancestor')
        no_acl(part)
        # Ordinary changes elsewhere on the NAS must not invalidate a release.
        proof.append([st.st_dev, st.st_ino, st.st_uid, st.st_gid, st.st_mode])
    return proof


def mount_roots(detailed=False):
    with open('/proc/self/mountinfo', 'rb') as stream:
        for i, line in enumerate(stream):
            check(i < 4096 and len(line) < 16384, 'mount inventory budget')
            parts = line.split()
            check(len(parts) >= 10, 'mount inventory framing')
            decode = lambda raw: os.fsdecode(re.sub(rb'\\([0-7]{3})', lambda m: bytes([int(m[1],8)]), raw))
            row=parts[2], Path(decode(parts[3])), Path(decode(parts[4]))
            if detailed:
                sep=parts.index(b'-',6)
                check(parts[0].isdigit() and len(parts)==sep+4,'DSM mount metadata')
                row+=(parts[0],frozenset(parts[5].split(b',')),*parts[sep+1:])
            yield row


def no_redirect(root, entries):
    # Reject child mounts and bind aliases of a source, even on the same device.
    root = Path(root)
    check(root.is_absolute() and root.resolve(strict=True) == root,'source spelling')
    points = [(dev, base, where) for dev,base,where in entries
              if where == root or where in root.parents]
    check(points, 'unresolved mount origin')
    dev,base,where = max(points,key=lambda x:len(x[2].parts))
    underlying = base/root.relative_to(where)
    for device,origin,dest in entries:
        check(root not in dest.parents, 'nested host mount')
        if device == dev and dest != where:
            check(b.nonoverlap(origin, underlying), 'alternate host mount')


def snapshot(src, dst=None, purpose='input', skip=(), budget=LIMIT):
    """Bounded, no-follow, non-overwriting stream. Bind signatures include empty directories."""
    check(src.is_absolute() and src.resolve(strict=True)==src,'snapshot path alias')
    digest = hashlib.sha256()
    remaining = [MAX_FILES,budget]
    rootdev = src.lstat().st_dev

    def add(value):
        digest.update(json.dumps(value,ensure_ascii=True,separators=(',',':')).encode()+b'\n')

    def visit(path, target, rel):
        st = path.lstat()
        remaining[0] -= 1
        check(remaining[0]>=0 and len(rel.parts)<48 and st.st_dev==rootdev,
              'tree scope or file count')
        check(not st.st_mode & 0o6000,'privileged source mode')
        if purpose=='seal':
            check(not st.st_mode & 0o022 or stat.S_ISLNK(st.st_mode),'shared immutable writer')
            no_acl(path)
            add([str(rel),fingerprint(st)])
        else:
            add([str(rel),stat.S_IFMT(st.st_mode),bool(st.st_mode & 0o111) if purpose=='venv' else False])
        if stat.S_ISDIR(st.st_mode):
            if target:
                target.mkdir(mode=0o700,exist_ok=purpose=='state' and not rel.parts)
            with os.scandir(path) as items:
                names=[]
                for ent in items:
                    check(len(names)<remaining[0], 'directory entry cap')
                    if not rel.parts and ent.name in skip:
                        check(ent.is_dir(follow_symlinks=False),'invalid log placeholder')
                        continue
                    names.append(ent.name)
            for name in sorted(names):
                visit(path/name,target/name if target else None,rel/name)
            if target and purpose in ('authorization','venv'):
                target.chmod(0o755)
        elif stat.S_ISLNK(st.st_mode):
            link=os.readlink(path)
            link_path=rel
            if purpose=='seal':
                import synology as m
                scope=Path(m.APP)/'.venv'
                check(scope in rel.parents,'link outside Python environment')
                link_path=rel.relative_to(scope)
            check(purpose in ('venv','seal') and rel.parts and
                  ((str(link_path) in ('bin/python','bin/python3','bin/python3.12') and
                    link in ('python3','python3.12','/usr/bin/python3','/usr/bin/python3.12'))
                   or (str(link_path)=='lib64' and link=='lib')), 'unexpected link')
            add(link)
            if target:
                target.symlink_to(link)
        else:
            check(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=remaining[1],
                  'special, linked or oversized input')
            remaining[1]-=st.st_size
            add(st.st_size)
            fd=os.open(path,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)
            with os.fdopen(fd,'rb') as source:
                check(fingerprint(os.fstat(fd))==fingerprint(st),'opened input changed')
                out=target.open('xb') if target else None
                try:
                    left=st.st_size
                    while left:
                        block=source.read(min(131072,left))
                        check(block,'short input')
                        left-=len(block)
                        digest.update(block)
                        if out:
                            out.write(block)
                    check(not source.read(1),'growing input')
                    if out:
                        out.flush()
                        os.fchmod(out.fileno(),0o700 if purpose=='venv' and st.st_mode & 0o111 else 0o600)
                        os.fsync(out.fileno())
                finally:
                    if out:
                        out.close()
        check(fingerprint(path.lstat())==fingerprint(st),'input replaced while reading')

    visit(src,dst,Path())
    return digest.hexdigest()


def verified_copy(source, target, purpose, expected=None, skip=(), budget=LIMIT):
    check((not os.path.lexists(target) or (purpose=='state' and target.resolve(strict=True)==target and
          target.is_dir() and not any(target.iterdir()))) and b.nonoverlap(source,target),'occupied or overlapping copy')
    target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    observed=snapshot(source,target,purpose,skip,budget)
    check((expected is None or observed==expected) and
          observed==snapshot(target,purpose=purpose,budget=budget) and
          observed==snapshot(source,purpose=purpose,skip=skip,budget=budget),
          'copy or reference drift')
    return observed


def private(root, target):
    return root/'private'/target.lstrip('/')


# DSM10.3: scoped to input slots of the existing checkout. Never use this for a target.
_VOLUME=Path('/volume1')
_SHARES=Path('/volume1/@appdata/ContainerManager/all_shares')
_ORIGIN=Path('/@syno')


def _legacy_slot(name,kind):
    import synology as m
    if name=='identity/run/secrets/ha_root_ed25519' and kind=='input':
        return 'HomeAssistant',True
    if name=='identity'+b.SSH_AUTH and kind=='authorization':
        return 'docker',False
    if kind=='input' and (name in ('.env',m.APP+'/.env','engine.env','identity/etc/ssh/sshd_config') or
            re.fullmatch(r'identity/etc/ssh/ssh_host_(?:ed25519|ecdsa|rsa)_key(?:[.]pub)?',name)):
        return 'docker',False
    return None


def _mount_object(path,mount_id,directory):
    # No read of private contents. Check the kernel's actual mount, not just its advertised root.
    check(path.resolve(strict=True)==path,'noncanonical DSM source')
    fd=os.open(path,os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        info=os.fstat(fd)
        check((stat.S_ISDIR(info.st_mode) if directory else
               stat.S_ISREG(info.st_mode) and info.st_nlink==1),'DSM input type')
        with open('/proc/self/fdinfo/'+str(fd),'rb') as stream:
            ids=[line.split()[1] for line in stream if line.startswith(b'mnt_id:')]
        check(ids==[mount_id] and os.path.samestat(info,path.lstat()),'DSM mount or object changed')
        return tuple(fingerprint(info)),os.statvfs(path).f_flag
    finally:
        os.close(fd)


def _legacy_input(name,kind,source,rows):
    """Prove both views, and omit only the exact opposite peer from each strict check."""
    import synology as m
    entries=[row[:3] for row in rows]
    slot=_legacy_slot(name,kind)
    if not slot:
        no_redirect(source,entries)
        return
    share,reverse=slot
    alias=_SHARES/share
    origin=_ORIGIN/share
    matches=[r for r in rows if r[2]==alias]
    if not matches:
        check(alias not in source.parents,'missing DSM bind')
        no_redirect(source,entries)
        return
    parents=[r for r in rows if r[2]==_VOLUME]
    check(len(parents)==1 and len(matches)==1,'ambiguous DSM mount')
    volume,bind=parents[0],matches[0]
    check(volume[1] in (_ORIGIN,Path('/')),'unexpected DSM base')
    physical=_VOLUME/origin.relative_to(volume[1])
    start=alias if reverse else physical
    if start not in source.parents:
        check(not reverse and alias not in source.parents and source!=alias,'wrong DSM share direction')
        no_redirect(source,entries)
        return
    check(m.TREE.parent==_VOLUME and '..' not in source.parts and
          all(b.nonoverlap(source,blocked) for blocked in (m.TREE,m.TREE.with_name(m.TREE.name+'-approval'))),
          'private source scope')
    check(bind[0]==volume[0] and bind[1]==origin and bind[3]!=volume[3] and
          bind[4:]==volume[4:],'DSM origin or access mismatch')
    sub=source.relative_to(start)
    # The authorization source contains exactly the existing developer login file.
    leaf=sub/Path(m.HOME).name if kind=='authorization' else sub
    for target,owner,peer in ((physical,volume,bind),(alias,bind,volume)):
        point=target/leaf
        covering=[r for r in rows if (r[2]==point or r[2] in point.parents) and
                  (r[2]==_VOLUME or _VOLUME in r[2].parents)]
        check(len(covering)==(1 if owner is volume else 2) and owner in covering,
              'unexpected DSM covering mount')
        no_redirect(target/sub,[r[:3] for r in rows if r is not peer])
    proof=[]
    for rel in (*reversed(tuple(leaf.parents)),leaf):
        left=_mount_object(physical/rel,volume[3],rel!=leaf)
        right=_mount_object(alias/rel,bind[3],rel!=leaf)
        check(left==right,'different DSM physical object or access')
        proof.append(left)
    return proof


def sources(plan):
    import synology as m
    old=Path(plan['previous'])
    result={name:(old/name,'venv' if name.endswith('.venv') else 'input')
            for name in ('.env',m.APP+'/.env',m.APP+'/.venv')}
    result['engine.env']=(m.ENVFILE,'input')
    for target,(src,_) in plan['roles']['executor']['base']['mounts'].items():
        if target not in (str(m.CODE),m.HOME):
            result['identity'+target]=(Path(src),'authorization' if target==b.SSH_AUTH else 'input')
    return result


def reference(folder):
    """Offline only, over an independent owner-verified reference, never the active NAS."""
    import synology as m
    check(folder.resolve(strict=True)==folder and folder.is_dir(),'reference path')
    entries={p:(folder/p,k) for p,k in (('.env','input'),(m.APP+'/.env','input'),
             (m.APP+'/.venv','venv'),('engine.env','input'))}
    for path in (folder/'identity').rglob('*'):
        check(not path.is_symlink(),'indirect identity input')
        if path.is_file() or path.name=='authorized_keys':
            if path.parent.name!='authorized_keys':
                entries[str(path.relative_to(folder))]=(path,'authorization' if path.name=='authorized_keys' else 'input')
    validate_python(folder/m.APP/'.venv')
    for source,_ in markers({'previous':str(folder)}):
        entries[str(source.relative_to(folder))]=(source,'flag')
    return {name:snapshot(source,purpose=kind,skip=('logs',) if kind=='flag' else ())
            for name,(source,kind) in entries.items()}


def approval():
    import evidence
    return evidence.private_receipt()['files']


def copy_owner_access(plan,files,dest,expected):
    """For a later approved new tree only. The existing authorization directory is never a target."""
    import synology as m
    import evidence
    name='identity'+b.SSH_AUTH
    src=files[name][0]
    check(dest==private(m.TREE,name) and b.nonoverlap(dest,src) and b.nonoverlap(m.TREE,src)
          and m.TREE.is_absolute() and m.TREE.resolve(strict=True)==m.TREE
          and not os.path.lexists(dest) and src.resolve(strict=True)==src,'SSH projection boundary')
    check(snapshot(src,purpose='authorization')==expected,'old login approval drift')
    data=evidence.projected_login(files,evidence.GITHUB)
    check(snapshot(src,purpose='authorization')==expected,'source changed while choosing owner')
    parent=private(m.TREE,'identity/etc/ssh')
    check(dest.parent==parent and (m.TREE/'private').resolve(strict=True)==m.TREE/'private',
          'SSH parent spelling')
    for ancestor in reversed([p for p in (parent,)+tuple(parent.parents) if m.TREE/'private' in p.parents]):
        check(not os.path.lexists(ancestor) or
              (stat.S_ISDIR(ancestor.lstat().st_mode) and ancestor.resolve(strict=True)==ancestor),
              'alternate identity target')
        ancestor.mkdir(mode=0o700,exist_ok=True)
    check(parent.resolve(strict=True)==parent,'SSH target alias')
    dest.mkdir(mode=0o700)
    dest.chmod(0o755)
    child=dest/Path(m.HOME).name
    fd=os.open(child,os.O_NOFOLLOW|os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'wb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    check(evidence.bounded(child)==data and snapshot(src,purpose='authorization')==expected,
          'owner identity projection drift')


def verify_owner_mount(directory,canonical):
    """Never infer destination authorization from a full source snapshot."""
    import synology as m
    import evidence
    root,entry=b.authorization(directory)
    check([file.name for file in root.iterdir()]==[Path(m.HOME).name],'additional protected access')
    raw=evidence.bounded(entry)
    evidence.verify_projection(raw,canonical)


def check_inputs(plan, copy=False, metadata_only=False):
    import synology as m
    expected=approval()
    import evidence
    files=sources(plan)
    prior=Path(plan['previous'])
    flags={str(source.relative_to(prior)):source for source,_ in markers(plan)}
    check(set(expected)==set(files)|set(flags),'private input inventory')
    files=evidence.check_receipt_and_drift(plan)
    for name,source in flags.items():
        if name==str(Path(b.STATE['executor'][1]).parent) and projection():
            check(projected_pause(plan,projection())==expected[name],'retained marker drift')
            continue
        check(snapshot(source,purpose='flag',skip=('logs',),budget=1024**2)==expected[name],
              'marker approval drift')
    table=list(mount_roots(detailed=True))
    declared=sources(plan)
    witnessed={}
    for name,(source,kind) in files.items():
        if name!=evidence.VENV:
            check((source,kind)==declared[name],'legacy source identity drift')
        witness=_legacy_input(name,kind,source,table)
        if witness:
            witnessed[name]=witness
        check(b.nonoverlap(source,m.TREE),'private source overlap')
        if kind=='authorization':
            b.authorization(source)
            check([p.name for p in source.iterdir()]==[Path(m.HOME).name],'unexpected authorized identity')
        if metadata_only:
            continue
        if copy:
            dest=private(m.TREE,name)
            if kind=='authorization':
                copy_owner_access(plan,files,dest,expected[name])
                # sshd may open the per-user key after dropping privileges.
                user_file=dest/Path(m.HOME).name
                uid=Path(plan['roles']['executor']['base']['mounts'][m.HOME][0]).stat().st_uid
                check(uid not in (0,m.writer()),'SSH developer identity')
                os.chown(user_file,uid,-1,follow_symlinks=False)
                verify_owner_mount(dest,evidence.GITHUB)
            else:
                verified_copy(source,dest,kind,expected[name])
            if kind=='venv':
                validate_python(dest)
        else:
            check(snapshot(source,purpose=kind)==expected[name],'unapproved private input')
    if witnessed:
        latest=list(mount_roots(detailed=True))
        check(table==latest,'mount inventory changed during input check')
        for name,proof in witnessed.items():
            check(_legacy_input(name,files[name][1],files[name][0],latest)==proof,'DSM object changed during review')
    return expected


def validate_python(path):
    import synology as m
    check((path/'bin/python').is_symlink() and os.readlink(path/'bin/python')=='python3'
          and os.readlink(path/'bin/python3')=='/usr/bin/python3','Python interpreter layout')
    script=path/'bin'/m.APP.split('/')[-1]
    check(script.is_file() and not script.is_symlink() and script.stat().st_mode & 0o100,
          'console not executable')
    with script.open('rb') as f:
        line=f.readline(512).strip()
    check(line in [('#!'+b.ROOT+'/'+m.APP+'/.venv/bin/'+exe).encode() for exe in ('python','python3','python3.12')],
          'console interpreter path')
    for key in ('paho/mqtt','psycopg','sqlalchemy','dotenv'):
        check((path/'lib/python3.12/site-packages'/key).is_dir(),'missing approved dependency')


def archive_copy(plan):
    import synology as m
    old=Path(plan['previous'])
    # Copy only the known archive hierarchy. No blind recursive import of other data.
    sub=Path(m.MARKET)
    parent=Path(m.ARCHIVE)
    check(parent in sub.parents,'raw archive layout')
    while sub!=parent:
        origin=old/sub.parent
        check(set(p.name for p in origin.iterdir())=={sub.name},'unknown archive branch')
        sub=sub.parent
    check(all(p<=plan['month'] for p in m.periods(old)),'unexpected future month')
    check(len(plan['history'])<=24,'bounded history handoff')
    for part in plan['history']:
        src=old/m.MARKET/part
        check(all(p.suffix in ('.xml','.json','.gz') and p.is_file() for p in src.iterdir()),
              'unexpected history entry')
        verified_copy(src,m.TREE/'history'/m.MARKET/part,'archive',budget=24*1024**2)
    (m.TREE/'history'/m.MARKET).mkdir(mode=0o700,parents=True,exist_ok=True)


def markers(plan):
    import synology as m
    prev=Path(plan['previous'])
    for log in (b.STATE['executor'][1],b.STATE['executor'][3]):
        path=Path(log).parent
        yield prev/path, m.TREE/'markers'/path


def neighbor_inventory(plan):
    """Bounded lstat-only inventory. Never descend into, read, move or copy a neighboring object."""
    import evidence
    src,_=next(markers(plan))
    check(src.is_absolute() and src.resolve(strict=True)==src,'task10 inventory alias')
    root=src.lstat()
    items={}
    with os.scandir(src) as scan:
        for i,node in enumerate(scan):
            check(i<12,'unexpected task10 neighbor count')
            st=node.stat(follow_symlinks=False)
            check(st.st_dev==root.st_dev and not st.st_mode & 0o6000,'unsafe task10 entry')
            if node.name=='logs':
                check(stat.S_ISDIR(st.st_mode),'log substitution')
                continue
            check(node.name!=evidence.SPECIAL[0] and node.name not in evidence.SPECIAL and
                  node.name.isascii() and node.name.isprintable() and len(node.name)<=255 and
                  (stat.S_ISDIR(st.st_mode) or (stat.S_ISREG(st.st_mode) and st.st_nlink==1)),
                  'unknown task10 state')
            items[node.name]=fingerprint(st)
    check(fingerprint(root)==fingerprint(src.lstat()) and src.resolve(strict=True)==src,'task10 root drift')
    if not items:
        return None
    check(len(items)==10 and sum(stat.S_ISREG(v[4]) for v in items.values())==6 and
          sum(k.startswith((evidence.SPECIAL[0]+'.',evidence.SPECIAL[0]+'_')) for k in items)==5,
          'unreviewed neighbor profile')
    token=json.dumps([root.st_dev,root.st_ino,items],sort_keys=True,separators=(',',':')).encode()
    return hashlib.sha256(token).hexdigest()


def projected_pause(plan,pin):
    """An empty protected parent projects ABSENT. No sibling bytes cross the boundary."""
    check(pin and neighbor_inventory(plan)==pin,'retained task10 inventory drift')
    return hashlib.sha256(('retained-in-place:'+pin).encode()).hexdigest()


def projection():
    import evidence
    return evidence.private_receipt().get('retained')


def projected_id(plan):
    # The whole-directory rule applies whenever there is no other sibling.
    import evidence
    src,_=next(markers(plan))
    check(src.is_absolute() and src.resolve(strict=True)==src,'task10 spelling')
    with os.scandir(src) as scan:
        if all(ent.name in ('logs',evidence.SPECIAL[0]) for ent in scan):
            return None
    actual=neighbor_inventory(plan)
    check(actual,'retained inventory missing')
    return projected_pause(plan,projection())


def copy_flags(plan):
    for src,dst in markers(plan):
        wanted=approval()[str(src.relative_to(Path(plan['previous'])))]
        scoped=projected_id(plan) if src==Path(plan['previous'])/Path(b.STATE['executor'][1]).parent else None
        if scoped:
            check(wanted==scoped,'retention authorization changed')
            check(not os.path.lexists(dst) and b.nonoverlap(src,dst),'occupied marker destination')
            dst.mkdir(mode=0o700,parents=True,exist_ok=False)
            check(projected_id(plan)==wanted,'projection source changed')
        else:
            verified_copy(src,dst,'flag',wanted,skip=('logs',),budget=1024**2)
        (dst/'logs').mkdir(mode=0o700)


def same_flags(plan):
    for src,dst in markers(plan):
        scoped=projected_id(plan) if src==Path(plan['previous'])/Path(b.STATE['executor'][1]).parent else None
        if scoped:
            check(approval()[str(src.relative_to(Path(plan['previous'])))]==scoped==projected_id(plan),
                  'marker projection proof changed')
            check(dst.resolve(strict=True)==dst and dst.is_dir() and
                  {p.name for p in dst.iterdir()}=={'logs'} and stat.S_ISDIR((dst/'logs').lstat().st_mode),
                  'unexpected task10 target entries')
            continue
        check(snapshot(src,purpose='flag',skip=('logs',),budget=1024**2)==
              snapshot(dst,purpose='flag',skip=('logs',),budget=1024**2),'operational marker drift')


def seal_roots():
    import synology as m
    return (m.CHECKOUT,m.TREE/'private',m.TREE/'history',m.TREE/'markers',m.TREE/'recovery')


def home_proof(plan):
    import synology as m
    path=Path(plan['roles']['executor']['base']['mounts'][m.HOME][0])
    result=[]
    for parent in list(reversed(path.parents))+[path]:
        st=parent.lstat()
        check(stat.S_ISDIR(st.st_mode),'remote home redirect')
        result.append([st.st_dev,st.st_ino,st.st_uid,st.st_gid])
    return result


def immutable():
    import synology as m
    return dict(version=VERSION,parents=anchor(m.TREE),writer=anchor(m.WRITER_HOME,m.writer()),
                runtime=[anchor(m.LIVE/sub) for role in b.ROLES for sub in b.STATE[role]+
                         ([m.MARKET] if role=='executor' else [])],
                hashes=[snapshot(p,purpose='seal') for p in seal_roots()])


def validate_mounts(plan):
    import synology as m
    entries=list(mount_roots())
    no_redirect(m.TREE,entries)
    anchor(m.CONTROL)
    for section in (m.TREE/'private',m.LIVE,m.TREE/'history',m.TREE/'markers',m.TREE/'recovery'):
        anchor(section)
    for item in (m.CHECKOUT,m.LIVE):
        check(item.stat().st_dev==m.TREE.stat().st_dev,'foreign release device')
    home=Path(plan['roles']['executor']['base']['mounts'][m.HOME][0])
    check(home.resolve(strict=True)==home and home.is_dir() and
          b.nonoverlap(home,m.TREE) and b.nonoverlap(home,Path(plan['previous'])),
          'development bind drift')
    no_redirect(home,entries)
    for folder in (m.LIVE,m.TREE/'markers',m.TREE/'history'):
        no_redirect(folder,entries)
    for role in b.ROLES:
        for target,(src,rw) in m.bindings(plan,role).items():
            p=b.absolute(src)
            if target==m.HOME:
                check(role=='executor' and rw and p==home,'home scope')
                continue
            check(m.TREE in p.parents and p.resolve(strict=True)==p,'unprotected bind')
            if rw:
                check(p in [m.LIVE/d for d in b.STATE[role]]+
                      ([m.LIVE/m.MARKET] if role=='executor' else []),'unexpected runtime writer')
                check(p.is_dir() and p.stat().st_uid==0 and not p.stat().st_mode & 0o077,'state root drift')
                anchor(p)
            else:
                check(any(key==p or key in p.parents for key in seal_roots()+ (m.LIVE/b.STATE[b.ROLES[2]][0],)),
                      'unapproved bind source')


def verify(plan, inventory=True):
    import synology as m
    anchor(m.TREE)
    validate_mounts(plan)
    proof=m.CONTROL/'custody.json'
    b.private_file(proof)
    check(json.loads(proof.read_text())==dict(immutable(),remote=home_proof(plan)),
          'sealed release changed')
    if inventory:
        audit_engine(plan)


def audit_engine(plan):
    """Inventory engine mount metadata only, without arguments or environment values."""
    import synology as m
    ids=m.engine('ps','-aq','--no-trunc').splitlines()
    check(0<len(ids)<=64 and all(b.HEX.fullmatch(x) for x in ids),'engine inventory scope')
    allowed={}
    for role in b.ROLES:
        if plan and (m.CONTROL/(role+'.json')).exists():
            allowed[m.pinned_id(role)]=m.bindings(plan,role)
        if plan:
            import recovery10
            if os.path.lexists(recovery10.path(role)):
                key=recovery10.reserved(plan,role)
                check(key not in allowed,'duplicate recovery identity')
                allowed[key]=m.bindings(recovery10.profile(plan,role),role)
    for oid in ids:
        out=m.engine('inspect','--type=container','--format',
                     '{{.HostConfig.Privileged}}|{{json .Mounts}}',oid)
        flag,_,body=out.partition('|')
        check(flag=='false','privileged engine peer')
        for mount in json.loads(body) or []:
            if mount['Type']=='tmpfs':
                continue
            src=Path(mount['Source'])
            check(src.is_absolute(),'unresolved engine mount')
            src=src.resolve()
            check(b.nonoverlap(src,m.TREE.with_name(m.TREE.name+'-approval')),
                  'exposed approval directory')
            if not b.nonoverlap(src,m.TREE):
                check(oid in allowed and
                      allowed[oid].get(mount['Destination'])==(str(src),mount['RW']),
                      'alternate release access')
            check(src.name not in ('docker.sock','containerd.sock') and
                  src not in (Path('/run'),Path('/run/containerd')), 'engine socket exposure')
            if mount['RW']:
                check(src not in (Path('/run'),Path('/var/run'),Path('/proc'),Path('/dev')),
                      'host control channel')
    check(set(allowed)<=set(ids),'lost candidate')
    check(sorted(ids)==sorted(m.engine('ps','-aq','--no-trunc').splitlines()),'peer inventory changed')


def migrate(plan,role):
    """Only between a confirmed clean old stop and the first start of its peer."""
    import synology as m
    old=Path(plan['previous'])
    receipt=m.CONTROL/(role+'.transfer.json')
    check(not os.path.lexists(receipt),'state already transferred')
    no_redirect(old,list(mount_roots()))
    spec=plan['roles'][role]
    original=m.inspect(spec['old'])
    b.identity(original,spec['saved'],spec['old'],['exited'],['no'])
    check(original['clean_exit'],'source still active')
    m.compare(plan,role,original,True)
    proof={}
    m.month_ready(plan)
    if role=='executor':
        same_flags(plan)
        check(not os.path.lexists(old/b.STATE[role][2]/'cycle.lock'),'allocator lock still held')
        for part in plan['history']:
            src=old/m.MARKET/part
            check(snapshot(src,purpose='archive',budget=24*1024**2)==
                  snapshot(m.TREE/'history'/m.MARKET/part,purpose='archive',budget=24*1024**2),
                  'history changed before handoff')
        check([k for k in m.periods(old) if k<plan['month']]==plan['history'],
              'history inventory drift')
        m.active_size(old,plan['month'])
        for name in plan['history']:
            check(not any((m.LIVE/m.MARKET/name).iterdir()),'shadowed month payload')
        check(sorted(str(d.relative_to(m.LIVE/m.MARKET)) for d in (m.LIVE/m.MARKET).glob('*/*'))==
              plan['history'],'unexpected market input')
        source=old/m.MARKET/plan['month']
        if os.path.lexists(source):
            proof['market']=verified_copy(source,m.LIVE/m.MARKET/plan['month'],'input',budget=24*1024**2)
            check(proof['market']==snapshot(m.LIVE/m.MARKET/plan['month'],budget=24*1024**2),
                  'monthly readback')
    for sub in b.STATE[role]:
        source=old/sub
        dest=m.LIVE/sub
        check(not any(dest.iterdir()),'unaccounted candidate data')
        if role=='executor' and sub.endswith('/logs'):
            # Retain closed logs at source; never copy live logs into the next writer.
            continue
        check(not any(p.name.endswith(('-wal','-shm','-journal','.lock')) for p in source.iterdir()),
              'unfinished state')
        proof[sub]=verified_copy(source,dest,'state',budget=32*1024**2)
    m.save(receipt,dict(version=VERSION,hashes=proof))


def provision(plan):
    import synology as m
    anchor(m.TREE)
    private_root=m.TREE/'private'
    private_root.mkdir(mode=0o700)
    import recovery10
    recovery10.provision()
    check_inputs(plan,True)
    archive_copy(plan)
    copy_flags(plan)
    validate_mounts(plan)
    m.save(m.CONTROL/'custody.json',dict(immutable(),remote=home_proof(plan)))
    verify(plan)


def confirm_transfer(plan,role):
    import synology as m
    path=m.CONTROL/(role+'.transfer.json')
    b.private_file(path)
    record=json.loads(path.read_text())
    check(record['version']==VERSION,'state proof version')
    required={key for key in b.STATE[role] if not key.endswith('/logs')}
    check(set(record['hashes'])-({'market'} if role=='executor' else set())==required,
          'missing transfer record')
    for key,value in record['hashes'].items():
        sub=m.MARKET+'/'+plan['month'] if key=='market' else key
        check(key in b.STATE[role] or (role=='executor' and key=='market'),'state receipt scope')
        check(snapshot(m.LIVE/sub,purpose='input' if key=='market' else 'state',
                       budget=32*1024**2)==value,'protected state changed before start')
    if role=='executor':
        same_flags(plan)


def rollback_inputs(plan,role):
    # Old services keep their original, mutable data. Never restart changed legacy code blindly.
    import synology as m
    import evidence
    check_inputs(plan)
    receipt=m.CONTROL/(role+'.transfer.json')
    if receipt.exists():
        # A stale fallback must not silently overwrite candidate business state.
        confirm_transfer(plan,role)
        for key,digest in json.loads(receipt.read_text())['hashes'].items():
            part=m.MARKET+'/'+plan['month'] if key=='market' else key
            check(snapshot(Path(plan['previous'])/part,purpose='input' if key=='market' else 'state',
                           budget=32*1024**2)==digest,'legacy state changed before recovery')
        if role=='executor':
            check(sorted(str(d.relative_to(m.LIVE/m.MARKET)) for d in (m.LIVE/m.MARKET).glob('*/*'))==
                  sorted(plan['history']+([plan['month']] if 'market' in json.loads(receipt.read_text())['hashes'] else [])),
                  'new market intake needs reconciliation')
    if role=='executor':
        same_flags(plan)
    evidence.permit_legacy(plan)
    b.refs(Path(plan['previous']),m.BASE)
    # A branch pin alone says nothing about overwritten tracked working files.
    import seed
    fallback=evidence.legacy_pin(m.RELEASE_INPUTS,evidence.private_receipt().get("legacy_modes","git"))
    for name,pin in fallback.items():
        if not name.startswith('.git/') and '/.venv/' not in name:
            check(seed.transfer(Path(plan['previous']),Path(name))==pin,'fallback tracked file drift')


def assert_area():
    import synology as m
    entries=list(mount_roots())
    # Check the future name without requiring the empty target to exist.
    parent=m.TREE.parent
    check(not os.path.lexists(m.TREE),'occupied release area')
    origins=[x for x in entries if x[2]==parent or x[2] in parent.parents]
    check(origins,'release mount origin')
    dev,base,where=max(origins,key=lambda item:len(item[2].parts))
    underlying=base/m.TREE.relative_to(where)
    for device,origin,dest in entries:
        check(dest!=m.TREE and m.TREE not in dest.parents,'pre-existing nested target')
        if device==dev and dest!=where:
            check(b.nonoverlap(origin,underlying),'exposed future release path')


def reverse_order(plan,role):
    import synology as m
    order=('executor','admin',b.ROLES[2])
    for key in order[:order.index(role)]:
        spec=plan['roles'][key]
        current=m.inspect(spec['old'])
        b.identity(current,spec['name'],spec['old'],['running'],[spec['restart']])
        m.compare(plan,key,current,True)
        check(m.inspect(m.pinned_id(key))['state'] in ('created','exited'),'rollback peer still active')
