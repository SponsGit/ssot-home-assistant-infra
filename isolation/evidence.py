"""Independent and local evidence routes. Sensitive material never goes into returned messages."""
import base64
import hashlib
import hmac
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

import boundary as b
import custody as c
import runtime07 as rt
from provenance import INFRA_PIN

check=b.check
ENVIRONMENTS=('.env', b.PROJECT+'/.env','engine.env')
VENV=b.PROJECT+'/.venv'
SPECIAL=('PAUSED','LIVE_APPLY_ENABLED')
PROTOCOL='DSM10.1'
ENV_KEYS=set("""DATABASE_URL MIGRATION_DATABASE_URL ENTSOE_API_TOKEN RAW_ARCHIVE_ROOT
LOG_LEVEL ENERGY_PRICE_VAT_RATE REGULATED_TARIFF_REGION_CODE CREG_REIMBURSEMENT_REGION_CODE
HA_URL HA_BASE_URL HA_TOKEN MQTT_HOST MQTT_PORT MQTT_USERNAME MQTT_PASSWORD
CHARGING_ADMIN_WRITE_TOKEN CHARGING_ADMIN_COLUMN_VIEWS_PATH""".split())
DISALLOWED=('PYTHON','GIT_','LD_','BASH_','DYLD_','ENV_','SSH_','PIP_','DOCKER_','SUDO_',
            'BASH_FUNC','SYSTEMD_','DBUS_','XDG_')
BAD={'PATH','IFS','ENV','BASH','HOME','SHELLOPTS','BASHOPTS','CDPATH','PROMPT_COMMAND',
     'VIRTUAL_ENV','LOCPATH','SHELLOPTS','PS4','GCONV_PATH','OPENSSL_CONF','SSL_CERT_FILE',
     'REQUESTS_CA_BUNDLE','SSL_CERT_DIR','HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','NO_PROXY',
     'PGSERVICEFILE','PGOPTIONS','PGPASSFILE','TZDIR','NODE_OPTIONS','RUBYOPT','PERL5OPT'}


def bounded(path, size=65536):
    check(path.is_absolute() and path.resolve(strict=True)==path,'indirect data path')
    st=path.lstat()
    check(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=size,'unsafe private input')
    fd=os.open(path,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)
    with os.fdopen(fd,'rb') as stream:
        check(c.fingerprint(st)==c.fingerprint(os.fstat(fd)),'private open drift')
        data=stream.read(size+1)
    check(len(data)==st.st_size and c.fingerprint(path.lstat())==c.fingerprint(st),
          'private read drift')
    return data


def parse_env(raw, engine=False):
    """Literal subset of the actual loaders. Never evaluate an assignment, import the project or print a value."""
    check(0<len(raw)<=65536 and b'\0' not in raw and not raw.startswith(b'\xef\xbb\xbf'),'input encoding')
    result={}
    for n,line in enumerate(raw.decode('utf-8').split('\n')):
        check(n<320 and len(line)<8192,'input size')
        line=line.rstrip('\r')
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        key,sep,text=line.partition('=')
        if not engine and key.startswith('export '):
            key=key[7:]
        check(sep and re.fullmatch('[A-Z][A-Z_0-9]{0,80}',key) and key not in result,
              'invalid or duplicate setting')
        check(not key.startswith(DISALLOWED) and key not in BAD,'process override')
        check(all(ch.isprintable() for ch in text) and text==text.strip(),'ambiguous input')
        if not engine and text.startswith(("'",'"')):
            check(len(text)>=2 and text[0]==text[-1] and text[0] not in text[1:-1]
                  and '\\' not in text and '$' not in text and chr(96) not in text,'unsafe quoting')
            text=text[1:-1]
        else:
            check(not re.search(r"""[\s'"\\$;&|<>!()*?\[\]{}~\x60]""",text),
                  'ambiguous shell literal')
        check(text and not text.startswith('#') and not re.fullmatch(
            r'(?i:changeme|replace[_-]?me|example|dummy|null|none|placeholder|todo|x{4,})',text),
            'unset value or placeholder')
        result[key]=text
    check(result,'empty configuration')
    return result


def endpoint(value, schemes):
    parsed=urlsplit(value)
    check(parsed.scheme in schemes and parsed.hostname and not parsed.fragment and
          not any(ch.isspace() for ch in value) and
          (parsed.port is None or 0<parsed.port<65536),'service endpoint')
    return parsed


def field_contract(k,v):
    import synology as m
    if k in ('DATABASE_URL','MIGRATION_DATABASE_URL'):
        parsed=endpoint(v,{'postgres','postgresql','postgresql+psycopg'})
        check(parsed.username and parsed.password and re.fullmatch(r'/[A-Za-z0-9_.-]+',parsed.path)
              and not parsed.query,'database identity')
    elif k in ('HA_URL','HA_BASE_URL'):
        u=endpoint(v,{'http','https'})
        check(not u.username and not u.password and not u.query and u.path in ('','/'),
              'HA endpoint contract')
    elif k=='RAW_ARCHIVE_ROOT':
        check(v==str(m.CODE/m.ARCHIVE),'archive override')
    elif k=='MQTT_HOST':
        check(re.fullmatch('[A-Za-z0-9_.:-]+',v) and '..' not in v,'broker domain')
    elif k=='MQTT_PORT':
        check(v.isascii() and v.isdecimal() and 1<=int(v)<=65535,'broker port')
    elif k=='LOG_LEVEL':
        check(v in ('DEBUG','INFO','WARNING','ERROR','CRITICAL'),'logging level')
    elif k=='ENERGY_PRICE_VAT_RATE':
        check(re.fullmatch(r'(?:0(?:[.][0-9]+)?|1(?:[.]0+)?)',v),'tax rate')
    elif k.endswith(('_TOKEN','_PASSWORD')):
        check(len(v)>=8,'incomplete service credential')
    elif k=='CHARGING_ADMIN_COLUMN_VIEWS_PATH':
        base=m.CODE/b.STATE['admin'][0]
        check(Path(v).parent==base and Path(v).name not in ('','.','..'),'service output redirect')


def contracts(rows,allow_extensions=False):
    check(set(rows)==set(ENVIRONMENTS),'configuration scope')
    for section,env in rows.items():
        check(allow_extensions or set(env)<=ENV_KEYS,'independent schema required')
        for k,v in env.items():
            field_contract(k,v)
    project=rows[ENVIRONMENTS[1]]
    check({'DATABASE_URL','RAW_ARCHIVE_ROOT','ENTSOE_API_TOKEN'}<=set(project),'application contract')
    check('HA_TOKEN' in (set(project)|set(rows['.env'])) and
          {'HA_URL','HA_BASE_URL'} & (set(project)|set(rows['.env'])),'HA reference absent')
    broker=rows['engine.env']
    check({'MQTT_HOST','MQTT_USERNAME','MQTT_PASSWORD'}<=set(broker),'normalizer contract')
    # Docker receives engine.env independently. Authentication is scoped to
    # the service. Neither account may supply one field for the other.
    pair={'MQTT_USERNAME','MQTT_PASSWORD'}
    check(not (set(project)&pair) or pair<=set(project),'partial project broker account')
    if pair<=set(project):
        check((project['MQTT_USERNAME']==broker['MQTT_USERNAME'])==
              (project['MQTT_PASSWORD']==broker['MQTT_PASSWORD']),'hybrid broker account')
    for key in ('MQTT_HOST','MQTT_PORT'):
        check(key not in project or project[key]==broker.get(key,'1883' if key=='MQTT_PORT' else None),
              'broker route conflict')
    for key in ('HA_URL','HA_BASE_URL','HA_TOKEN','DATABASE_URL','RAW_ARCHIVE_ROOT','ENTSOE_API_TOKEN'):
        check(key not in rows['.env'] or key not in project or rows['.env'][key]==project[key],
              'executor and worker input conflict')


def config_files(files,policy=None):
    rows={key:parse_env(bounded(files[key][0]),key=='engine.env') for key in ENVIRONMENTS}
    contracts(rows)
    if policy is not None:
        check(set(policy)==set(ENVIRONMENTS),'owner policy coverage')
        for name,group in rows.items():
            check(set(group)==set(policy[name]),'owner key coverage')
            for key,actual in group.items():
                expected=policy[name][key]
                check(isinstance(expected,str) and hmac.compare_digest(actual.encode(),expected.encode()),
                      'owner value mismatch')
    return rows


def check_markers(plan,retained=None):
    """The reviewed wrappers use existence only. Never enable, repair or remove anything."""
    if retained is not None:
        check(c.neighbor_inventory(plan)==retained,'neighbor reference drift')
    for i,(src,_) in enumerate(c.markers(plan)):
        check(src.is_absolute() and src.resolve(strict=True)==src,'marker root')
        permitted={'logs'} if i==0 else {'logs',SPECIAL[1]}
        entries=set()
        with os.scandir(src) as scan:
            for ent in scan:
                if i==0 and retained and ent.name not in permitted:
                    check(ent.name!=SPECIAL[0],'active pause')
                    continue
                check(ent.name in permitted,'unapproved operational marker')
                entries.add(ent.name)
                st=ent.stat(follow_symlinks=False)
                if ent.name=='logs':
                    check(stat.S_ISDIR(st.st_mode),'log substitution')
                else:
                    check(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=1024,
                          'unsafe operational marker')
        check((i==0 and SPECIAL[0] not in entries) or (i==1 and SPECIAL[1] in entries),
              'approved task marker absent')
    if retained is not None:
        check(c.neighbor_inventory(plan)==retained,'neighbor review drift')
    return True


def public_blob(line):
    check(len(line)<=8192 and line.isascii(),'public proof framing')
    parts=line.split()
    check(len(parts)>=2 and parts[0] in ('ssh-ed25519','ssh-rsa','ecdsa-sha2-nistp256'),
          'unknown public key type')
    key=base64.b64decode(parts[1],validate=True)
    tag=parts[0].encode()
    check(key.startswith(len(tag).to_bytes(4,'big')+tag) and len(key)>len(tag)+16,
          'public identity shape')
    return key


def known_identity(name):
    """An independently obtained SHA256 pin is entered only on the owner's concealed tty."""
    import getpass
    import warnings
    check(sys.stderr.isatty() and os.path.exists('/dev/tty'),'private owner terminal required')
    with warnings.catch_warnings():
        warnings.simplefilter('error',getpass.GetPassWarning)
        token=getpass.getpass('Independent public SSH fingerprint for '+name+' (hidden): ')
    check(re.fullmatch(r'SHA256:[A-Za-z0-9+/]{43}',token),'public proof syntax')
    return token


def key_matches(path,label,external):
    """Require a private/public pair and a separate trusted out-of-band public record."""
    binary=next((x for x in ('/usr/bin/ssh-keygen','/bin/ssh-keygen','/usr/syno/bin/ssh-keygen')
                 if Path(x).is_file() and os.access(x,os.X_OK)),None)
    check(binary,'offline SSH verifier')
    original=c.snapshot(path)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        # Never pass the key or a password in argv. No agent, network or terminal fallback.
        cmd=[binary,'-y','-P','','-f','/proc/self/fd/'+str(fd)]
        result=subprocess.run(cmd,pass_fds=(fd,),stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=6,
            env={'PATH':'/usr/bin:/bin','HOME':'/nonexistent','LC_ALL':'C'})
    finally:
        os.close(fd)
    check(result.returncode==0 and len(result.stdout)<=8192,'local SSH public derivation')
    derived=public_blob(result.stdout.decode('ascii').strip())
    expected='SHA256:'+base64.b64encode(hashlib.sha256(derived).digest()).decode().rstrip('=')
    check((external is None or hmac.compare_digest(external,expected)) and original==c.snapshot(path),'trusted SSH identity')
    return derived


def public_ssh(files,canonical,owner=False):
    if owner:
        return owner_gate(files,canonical)
    projected_login(files,canonical)


def verify_keys(files,anchors):
    private={k for k in files if k.startswith('identity/') and not k.endswith('.pub') and
             not k.endswith('/sshd_config') and k!='identity'+b.SSH_AUTH}
    check(any(k.endswith('_key') for k in private) and any('/run/secrets/' in k for k in private),
          'incomplete private identity inventory')
    check(all(k[:-4] in private for k in files if k.endswith('.pub')),'orphan public key')
    for name in sorted(private):
        source=files[name][0]
        pub=key_matches(source,name.rsplit('/',1)[1],anchors(name))
        if name+'.pub' in files:
            check(public_blob(bounded(files[name+'.pub'][0]).decode('ascii'))==pub,'wrong public partner')


def locations():
    import synology as m
    folder=m.TREE.with_name(m.TREE.name+'-approval')
    return folder,folder/'approved.json'


def legacy_proof():
    """Only private, externally protected, complete receipts are ever considered."""
    import synology as m
    folder,path=locations()
    if not os.path.lexists(path):
        return None
    c.anchor(folder)
    c.no_redirect(folder,list(c.mount_roots()))
    b.private_file(path)
    c.no_acl(path)
    doc=json.loads(bounded(path,16384),object_pairs_hook=b.unique)
    check(doc.get('version') in ('DSM06.2',PROTOCOL) and doc.get('baseline')==m.BASE
          and isinstance(doc.get('files'),dict) and doc['files'] and
          all(isinstance(v,str) and b.HEX.fullmatch(v) for v in doc['files'].values()),
          'private owner receipt invalid')
    return doc


def read_plan():
    import synology as m
    row=m.inspect(m.SERVICES['executor'])
    check(row['state']=='running' and row['id'] and row['pid']>1,'inactive source service')
    m.private_mounts('executor',row)
    previous=m.shared_checkout('executor',row,None)
    b.refs(previous,m.BASE)
    return dict(previous=str(previous),roles={'executor':{'base':m.public_contract(row)}}),row


def review_areas():
    # Existence only. Archives are not unpacked or imported, and untrusted receipts confer no rights.
    import synology as m
    folder,_=locations()
    locations_to_check=[folder,m.TREE.parent/'docker/devcontainer-build/rollback',
                        m.TREE.parent/'docker/devcontainer-build/backup']
    for number,root in enumerate(locations_to_check,1):
        try:
            if not os.path.lexists(root):
                print('existing_evidence',number,'ABSENT')
                continue
            check(len(root.parts)>1 and root.resolve(strict=True)==root and root.is_dir(),'archive redirect')
            total=0
            receipts=0
            with os.scandir(root) as items:
                for i,item in enumerate(items):
                    check(i<96,'local evidence cap')
                    if item.is_file(follow_symlinks=False):
                        total+=1
                        receipts+=int(item.name.endswith(('.sha256','.sig','.json','.receipt','.proof')))
            print('existing_evidence',number,'metadata',total,'possible_receipts',receipts)
        except (b.Hold,OSError,RuntimeError):
            print('existing_evidence',number,'REVIEW')


def wrappers(index):
    import synology as m
    prefix=m.APP+'/'
    selected=[(k,v) for k,v in index.items() if k.startswith(
        (prefix+'scripts/',prefix+'ops/runtime/')) and k.endswith(('.sh','.py'))]
    check(12<=len(selected)<=650 and any('/ops/runtime/' in k for k,_ in selected),
          'GitHub wrapper inventory')
    return selected


def tracked_guard(plan,index):
    import seed
    selected=wrappers(index)
    base=Path(plan['previous'])
    remaining=24*1024**2
    for name,pin in selected:
        remaining-=(base/name).lstat().st_size
        check(not (base/name).lstat().st_mode & 0o7000 and remaining>=0 and seed.transfer(base,Path(name))==pin,'protected wrapper drift')
    print('pinned_wrapper_scope',len(selected),'full_legacy_tree=UNPROVEN')


# Temporary compatibility profile for the retained source only, pinned to BASE.
# Canonical modes in the seed, sealed checkout and product reader never change.
OLD_EXEC=(24,70,84,85,88,89,90,91,92,93,94,102,103)


def legacy_modes(index,profile):
    import synology as m
    check(profile in ('git','reviewed-python-exec'),'legacy mode policy')
    if profile=='git':
        return {}
    selected=sorted(wrappers(index))
    check(len(selected)==114 and m.BASE=='b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f','legacy tree identity')
    override={}
    for pos in OLD_EXEC:
        name,pin=selected[pos-1]
        check(name.endswith('.py') and pin.startswith('F') and b.HEX.fullmatch(pin[1:]),
              'unexpected executable exception')
        override[name]='X'+pin[1:]
    check(len(override)==13,'legacy executable inventory')
    return override


def source_modes(plan,index):
    """Report one fixed profile only. Reject subsets, content changes and all other permissions."""
    import seed
    base=Path(plan['previous'])
    remaining=24*1024**2
    changed={}
    for name,pin in wrappers(index):
        st=(base/name).lstat()
        remaining-=st.st_size
        check(remaining>=0 and not st.st_mode & 0o7000,'legacy input cap or elevated script')
        actual=seed.transfer(base,Path(name))
        if actual!=pin:
            changed[name]=actual
    if not changed:
        return 'git'
    check(changed==legacy_modes(index,'reviewed-python-exec'),'different legacy executables')
    return 'reviewed-python-exec'


def legacy_pin(index,profile):
    """Separate complete fallback contract. Never feed this inventory to materialize()."""
    return {**index,**legacy_modes(index,profile)}


def login_records(files,canonical):
    """Read only the two expected login records. Labels carry no authority."""
    import synology as m
    directory,entry=b.authorization(files['identity'+b.SSH_AUTH][0])
    check([f.name for f in directory.iterdir()]==[Path(m.HOME).name],'additional access file')
    lines=[x for x in bounded(entry).decode('ascii').splitlines() if x.strip() and not x.startswith('#')]
    check(len(lines)==2 and all(0<len(x)<=8192 and
          all(ch=='\t' or ch.isprintable() for ch in x) for x in lines),
          'unexpected authorization shape')
    check(all(len(x.split())>=2 for x in lines),'missing access fields')
    check(all(x.startswith('ssh-ed25519 ') and
              x.split()[1]==base64.b64encode(public_blob(x)).decode('ascii') for x in lines),
          'unexpected login type or encoding')
    first=public_blob(lines[0])
    check(len(first)==51 and first[:19]==b'\0\0\0\x0bssh-ed25519\0\0\0\x20' and
          hashlib.sha256(first).hexdigest()==canonical['login'],'first login authority')
    items=(first,public_blob(lines[1]))
    return items


def source_logins(files,canonical):
    check(hashlib.sha256(bounded(files['identity/etc/ssh/sshd_config'][0])).hexdigest()==canonical['server'],
          'server configuration revision')
    items=login_records(files,canonical)
    roster_reference(items)
    return items


def roster_reference(blobs):
    """The reviewed set is private and ordered. Never print it or include it in shared evidence."""
    check(len(blobs)==2 and all(isinstance(t,bytes) for t in blobs) and blobs[0]!=blobs[1] and
          all(len(raw)==51 and raw[:19]==bytes([0,0,0,11])+b'ssh-ed25519'+bytes([0,0,0,32])
              for raw in blobs),'two distinct plain logins required')
    return hashlib.sha256(b'DSM07.5:reviewed-source:'+b''.join(blobs)).hexdigest()


def scope(canonical):
    role=canonical.get('workstation')
    check(isinstance(role,str) and role in ('FIRST','SECOND') and isinstance(canonical.get('roster'),str)
          and b.HEX.fullmatch(canonical['roster']) and canonical['roster']!='0'*64,'workstation evidence missing')
    return 'reviewed-owner-'+role.lower()


def projected_login(files,canonical):
    """A pending status never produces a primary-only fallback."""
    scope(canonical)
    blobs=source_logins(files,canonical)
    check(hmac.compare_digest(roster_reference(blobs),canonical['roster']),'reviewed login pair changed')
    count=1 if canonical['workstation']=='FIRST' else 2
    return b''.join(plain_login(blob) for blob in blobs[:count])


def plain_login(blob):
    return b'ssh-ed25519 '+base64.b64encode(blob)+bytes([10])


def verify_projection(data,canonical):
    """Verify the exact candidate again at the mount. No options, extra users or reordered bytes."""
    scope(canonical)
    records=data.splitlines()
    count=1 if canonical['workstation']=='FIRST' else 2
    check(len(records)==count and all(x.isascii() and len(x)<=128 for x in records),'candidate access count')
    items=[public_blob(line.decode('ascii')) for line in records]
    check(len(items[0])==51 and items[0][:19]==bytes([0,0,0,11])+b'ssh-ed25519'+bytes([0,0,0,32]) and
          hashlib.sha256(items[0]).hexdigest()==canonical['login'] and
          data==b''.join(plain_login(record) for record in items),'candidate primary or framing drift')
    if count==2:
        check(hmac.compare_digest(roster_reference(items),canonical['roster']),'candidate owner drift')


def owner_gate(files,canonical):
    """Only during a separate, approved private ceremony. The live file never vouches for itself."""
    result=projected_login(files,canonical)
    verify_projection(result,canonical)
    slot=canonical['workstation']
    candidate=public_blob(result.decode('ascii').splitlines()[0 if slot=='FIRST' else 1])
    independent=known_identity('OWNER / independent Windows proof for position '+slot)
    expected=hashlib.sha256(candidate).digest()
    check(isinstance(independent,str) and independent.isascii() and hmac.compare_digest(independent,'SHA256:'+base64.b64encode(expected).decode().rstrip('=')),
          'independent workstation proof required')
    check(read_credential('CONTROL confirmed separate Synology access and reviewed Windows position '+slot)==
          'OWNER-'+slot,'separate owner access decision missing')


def report(label,probe):
    """Emit only static labels. Never include a path, exception text or source value."""
    try:
        probe()
        print(label,'PASS')
        return True
    except (TimeoutError,subprocess.TimeoutExpired):
        raise
    except (b.Hold,OSError,ValueError,TypeError,KeyError,RuntimeError,OverflowError):
        print(label,'HOLD')
        return False


def ssh_detail(files,canonical):
    directory,entry=b.authorization(files['identity'+b.SSH_AUTH][0])
    with os.scandir(directory) as scan:
        extra=any(item.name!=entry.name for item in scan)
    print('login_extra_entries',extra)
    def login():
        lines=[x for x in bounded(entry).decode('ascii').splitlines() if x.strip() and not x.startswith('#')]
        print('login_records',len(lines))
        check(1<=len(lines)<=8,'access record limit')
        recognized=set()
        distinct=set()
        invalid=0
        for pos,line in enumerate(lines,1):
            try:
                digest=hashlib.sha256(public_blob(line)).hexdigest()
            except (ValueError,b.Hold):
                invalid+=1
                continue
            distinct.add(digest)
            if digest==canonical['login']:
                recognized.add(pos)
        print('pinned_login_positions',sorted(recognized),'unique',len(distinct),'unsupported',invalid)
        items=login_records(files,canonical)
        check(hmac.compare_digest(roster_reference(items),canonical['roster']),'private roster changed')
        scope(canonical)
        print('login_scope=OWNER_REFERENCE_MATCH')
    def server():
        data=bounded(files['identity/etc/ssh/sshd_config'][0])
        if hashlib.sha256(data).hexdigest()!=canonical['server']:
            normalized=data.replace(b'\r\n',b'\n')
            print('server_difference','CRLF_ONLY' if hashlib.sha256(normalized).hexdigest()==canonical['server']
                  else 'CONTENT_OR_FORMAT')
            raise b.Hold('server drift')
    report('login_policy',login)
    report('server_policy',server)
    public_ssh(files,canonical)


def marker_detail(work):
    for i,(src,_) in enumerate(c.markers(work)):
        check(src.is_absolute() and src.resolve(strict=True)==src,'marker root')
        totals=dict(files=0,dirs=0,unsafe=0)
        classes=dict(marker_prefix=0,metadata=0,other=0)
        check(i in (0,1),'marker source index')
        state='ABSENT'
        with os.scandir(src) as scan:
            for j,item in enumerate(scan):
                check(j<96,'sibling cap')
                st=item.stat(follow_symlinks=False)
                regular=stat.S_ISREG(st.st_mode) and st.st_nlink==1
                if item.name==SPECIAL[i]:
                    state='REGULAR' if regular and st.st_size<=1024 else 'UNSAFE'
                elif item.name=='logs' and stat.S_ISDIR(st.st_mode):
                    continue
                else:
                    if regular:
                        totals['files']+=1
                    elif stat.S_ISDIR(st.st_mode):
                        totals['dirs']+=1
                    else:
                        totals['unsafe']+=1
                    if item.name.startswith(SPECIAL[i]+'.') or item.name.startswith(SPECIAL[i]+'_'):
                        classes['marker_prefix']+=1
                    elif item.name in ('@eaDir','.DS_Store','#recycle','Thumbs.db'):
                        classes['metadata']+=1
                    else:
                        classes['other']+=1
        if sum(classes.values()):
            print('neighbor_shape',i+1,classes,'disposition=HOLD')
        print(('task10_pause','task13_live')[i],state,'siblings',totals)
    check_markers(work)


def wrapper_detail(work,index):
    base=Path(work['previous'])
    counts=dict(exact=0,mode_only=0,crlf=0,content=0,unreadable=0)
    remaining=24*1024**2
    differences=[]
    for number,(key,pin) in enumerate(sorted(wrappers(index)),1):
        try:
            path=base/key
            size=path.lstat().st_size
            check(size<=remaining,'size cap')
            remaining-=size
            data=bounded(path,size)
            mode='X' if path.lstat().st_mode & 0o111 else 'F'
            if hashlib.sha256(data).hexdigest()==pin[1:]:
                result='exact' if mode==pin[0] else 'mode_only'
            elif hashlib.sha256(data.replace(b'\r\n',b'\n')).hexdigest()==pin[1:]:
                result='crlf'
            else:
                result='content'
        except (OSError,b.Hold,RuntimeError):
            result='unreadable'
        counts[result]+=1
        if result=='mode_only':
            print('permission_ordinal',number,'expected_exec',pin[0]=='X')
        if result!='exact' and len(differences)<114:
            differences.append((number,result))
    print('wrappers',counts,'first_ordinals',differences)
    check(counts['exact']==sum(counts.values()),'wrapper differences')


def config_detail(files):
    rows={key:parse_env(bounded(files[key][0]),key=='engine.env') for key in ENVIRONMENTS}
    for i,section in enumerate(ENVIRONMENTS,1):
        for key in sorted(rows[section]):
            if key not in ENV_KEYS:
                print('unknown_field',i)
                continue
            try:
                field_contract(key,rows[section][key])
            except (b.Hold,ValueError,OverflowError):
                print('field_rule',i,key,'HOLD')
    root,project,broker=(rows[key] for key in ENVIRONMENTS)
    for role,required,row in [('project',('DATABASE_URL','RAW_ARCHIVE_ROOT','ENTSOE_API_TOKEN'),project),
                              ('broker',('MQTT_HOST','MQTT_USERNAME','MQTT_PASSWORD'),broker)]:
        for key in required:
            if key not in row:
                print(role,'missing',key)
    if 'HA_TOKEN' not in set(root)|set(project) or not {'HA_URL','HA_BASE_URL'} & (set(root)|set(project)):
        print('ha_reference_missing')
    if {'MQTT_USERNAME','MQTT_PASSWORD'}<=set(project)&set(broker):
        if all(project[key]!=broker[key] for key in ('MQTT_USERNAME','MQTT_PASSWORD')):
            print('distinct_accounts=SEPARATE_SERVICE_ACCOUNTS')
    for key in ('MQTT_HOST','MQTT_PORT'):
        if key in project and project[key]!=broker.get(key,'1883' if key=='MQTT_PORT' else None):
            print('broker_conflict',key)
    for key in ('HA_URL','HA_BASE_URL','HA_TOKEN','DATABASE_URL','RAW_ARCHIVE_ROOT','ENTSOE_API_TOKEN'):
        if key in root and key in project and root[key]!=project[key]:
            print('worker_conflict',key)
    contracts(rows)


def receipt_shapes(root):
    """Only recognize bounded receipt schemas. Never open backup payloads or accept a local pin."""
    check(root.resolve(strict=True)==root and root.is_dir(),'receipt root')
    counts=dict(envelope=0,engine_metadata=0,sidecar=0,unknown=0)
    with os.scandir(root) as scan:
        for n,item in enumerate(scan):
            check(n<96,'receipt cap')
            if not item.is_file(follow_symlinks=False):
                continue
            if item.name.endswith(('.sha256','.sig')):
                counts['sidecar']+=1
            elif item.name.endswith(('.receipt','.proof','.json')):
                try:
                    doc=json.loads(bounded(Path(item.path),65536),object_pairs_hook=b.unique)
                    if isinstance(doc,list) and len(doc)==1:
                        doc=doc[0]
                    check(isinstance(doc,dict),'receipt shape')
                    if {'version','baseline','files'}<=doc.keys() and isinstance(doc['files'],dict):
                        counts['envelope']+=1
                    elif {'Config','HostConfig','Mounts'}<=doc.keys():
                        counts['engine_metadata']+=1
                    else:
                        counts['unknown']+=1
                except (ValueError,OSError,b.Hold,RuntimeError):
                    counts['unknown']+=1
    print('area_2_shapes',counts,'authority=UNVERIFIED')


def diagnose(index,canonical):
    import synology as m
    check(os.geteuid()==0,'owner session only')
    print(PROTOCOL,'DIAGNOSTIC_ONLY',flush=True)
    work,row=read_plan()
    files=c.sources(work)
    status=[report('ssh_source',lambda:ssh_detail(files,canonical)),
            report('markers',lambda:marker_detail(work)),
            report('github_wrappers',lambda:wrapper_detail(work,index)),
            report('config_shape_only',lambda:config_detail(files))]
    final=m.inspect(m.SERVICES['executor'])
    check((row['id'],row['pid'],row['mounts'])==(final['id'],final['pid'],final['mounts']),'executor drift')
    print('python=INDEPENDENT_REFERENCE_REQUIRED identities=OWNER_REVIEW')
    print('READ_ONLY_DIAGNOSIS_COMPLETE','holds',status.count(False),'RELEASE_HOLD')
    check(all(status),'per-source review required')


def evidence(index,canonical):
    """Read-only discriminator. Never launch, enter, authenticate to, or import from a service."""
    import synology as m
    check(os.geteuid()==0,'owner session only')
    print(PROTOCOL,'EVIDENCE_ONLY',flush=True)
    review_areas()
    work,row=read_plan()
    files=c.sources(work)
    inputs=set(files)
    check(VENV in inputs and set(ENVIRONMENTS)<=inputs,'private scope drift')
    print('reference_pin=PASS manifest=PINNED live_refs=PASS live_content=PARTIAL')
    result=[]
    def group(label,callback):
        try:
            answer=callback()
            if answer is False:
                print(label,'REBUILD_OR_PRIOR_REQUIRED')
                result.append(False)
                return
            print(label,'PASS')
            result.append(True)
        except (TimeoutError,subprocess.TimeoutExpired):
            raise
        except (OSError,b.Hold,ValueError,TypeError,KeyError,RuntimeError):
            print(label,'HOLD')
            result.append(False)
    group('ssh_server_and_client_public_source',lambda:public_ssh(files,canonical))
    group('operational_markers',lambda:check_markers(work))
    group('github_wrappers',lambda:tracked_guard(work,index))
    for j,key in enumerate(ENVIRONMENTS,1):
        def shape():
            data=parse_env(bounded(files[key][0]),key=='engine.env')
            print('input',j,'field_count',len(data),'additional_fields',len(set(data)-ENV_KEYS))
        group('input_'+str(j)+'_literal',shape)
    group('effective_config_contract',lambda:config_files(files))
    def runtime_coverage():
        match=rt.inventory(files[VENV][0],index)
        print('runtime_disposition','RECIPE_COMPATIBLE_METADATA_ONLY' if match else
              'PRIOR_OR_INDEPENDENT_REBUILD')
        # Inventory completion says nothing about whether a production interpreter is trusted.
    group('python_profile',runtime_coverage)
    group('release_parent',lambda:c.anchor(m.TREE.parent,private=False))
    group('release_area',c.assert_area)
    group('service_mount_inventory',lambda:c.audit_engine({}))
    directory,proof=locations()
    try:
        historical=legacy_proof()
    except (b.Hold,ValueError,OSError,KeyError):
        print('independent_receipt','INCONCLUSIVE')
        result.append(False)
        historical=None
    if historical:
        print('independent_receipt','AVAILABLE','version_supported',historical['version'] in (c.VERSION,PROTOCOL))
        group('existing_proof_coverage',lambda:legacy_coverage(work,historical))
    else:
        print('independent_receipt','NOT_FOUND_IN_APPROVAL_AREA')
    check_labels={'owner':locations()[0]/CERTIFICATE,'independent_runtime':locations()[0]/'runtime.json'}
    for label,entry in check_labels.items():
        if os.path.lexists(entry):
            group(label,lambda:private_receipt() if label=='owner' else protected_python())
        else:
            print(label,'NOT_YET_RECORDED')
    group('interpreter_abi',lambda:abi_probe(row))
    # Deliberately omit private key contents, public key blobs, fingerprints, environment values and digests.
    count=sum(name.endswith('_key') for name in files)
    print('ssh_host_identities',count,'independent_host_and_integration_proof=REQUIRED')
    final=m.inspect(m.SERVICES['executor'])
    check((row['id'],row['pid'],row['mounts'])==(final['id'],final['pid'],final['mounts']),
          'executor drift')
    print('READ_ONLY_EVIDENCE_COMPLETE','checks_ok',sum(result),'holds',len(result)-sum(result))
    print('historical_integrity=PARTIAL new_anchor=SEPARATE_APPROVAL business_state=UNCHANGED')
    print('RELEASE_HOLD')
    check(all(result),'per-source review required')


def read_credential(label):
    import getpass
    import warnings
    check(sys.stderr.isatty() and os.path.exists('/dev/tty'),'owner tty only')
    with warnings.catch_warnings():
        warnings.simplefilter('error',getpass.GetPassWarning)
        return getpass.getpass('Independent record for '+label+' (hidden): ')


def verify_config_by_source(files,proof):
    """Compare every field against a trusted input. No blanket acceptance of a live .env."""
    rows=config_files(files)
    for i,name in enumerate(ENVIRONMENTS,1):
        path=files[name][0]
        if proof and proof['files'].get(name)==c.snapshot(path):
            continue
        for key in sorted(rows[name]):
            role=('root','project','normalizer')[i-1]
            other=read_credential(role+' / '+key)
            check(other and hmac.compare_digest(other.encode(),rows[name][key].encode()),
                  'independent local field drift')


def require_reference(value):
    expected=GITHUB.get('projection')
    check(isinstance(value,str) and isinstance(expected,str) and b.HEX.fullmatch(expected) and
          expected!='0'*64 and hmac.compare_digest(value,expected),'Python reference mismatch')
    return value


def offline(argv,index):
    """The offline builder runs on a separate Linux workstation, never over the production tree."""
    import synology as m
    check(os.geteuid()!=0 and not os.path.lexists(m.TREE.parent) and
          not os.path.lexists(m.CODE) and not os.path.exists('/var/run/docker.sock'),
          'isolated non-root workstation only')
    os.umask(0o077)
    if len(argv)==2 and argv[0]=='wheelhouse':
        rt.get_wheels(Path(argv[1]))
        return
    check(len(argv)==4 and argv[0]=='rebuild','offline rebuild scope')
    wheels,seed,out=map(Path,argv[1:])
    check(out.is_absolute() and out.resolve(strict=True)==out and out.is_dir()
          and not any(out.iterdir()),'separate empty output')
    value=require_reference(rt.rebuild(wheels,seed,out/'python',index))
    m.save(out/'runtime.json',dict(version=PROTOCOL,baseline=m.BASE,recipe=rt.recipe_id(),runtime=value))
    print('OFFLINE_PYTHON_VERIFIED','interpreter=CP312','arch=linux_x86_64',
          'dependencies',len(rt.LOCK),'runtime_acceptance=PENDING')


def runtime_receipt():
    import synology as m
    folder,_=locations()
    path=folder/'runtime.json'
    b.private_file(path)
    c.no_acl(path)
    meta=json.loads(bounded(path,4096),object_pairs_hook=b.unique)
    check(meta['version']==PROTOCOL and meta['baseline']==m.BASE and meta['recipe']==rt.recipe_id()
          and b.HEX.fullmatch(meta['runtime']),'independent Python build receipt')
    return require_reference(meta['runtime'])


def protected_python():
    root,_=locations()
    path=root/'python'
    c.anchor(root)
    c.no_redirect(root,list(c.mount_roots()))
    c.anchor(path)
    c.validate_python(path)
    check(c.snapshot(path,purpose='venv')==runtime_receipt(),'independent Python source replaced')
    return path


def private_receipt():
    """Only operator-controlled per-source evidence may authorize an input."""
    import synology as m
    folder,_=locations()
    path=folder/CERTIFICATE
    check(not os.path.lexists(folder/'release07.json'),'old approval already exists')
    check(os.path.lexists(path),'owner anchor missing')
    c.anchor(folder)
    c.no_redirect(folder,list(c.mount_roots()))
    b.private_file(path)
    c.no_acl(path)
    doc=json.loads(bounded(path,16384),object_pairs_hook=b.unique)
    expected=doc['files']
    check(doc['version']==PROTOCOL and doc['baseline']==m.BASE and doc['infra']==INFRA_PIN and
          doc['lock']==rt.recipe_id() and set(doc['provenance'])==set(expected) and
          all(isinstance(v,str) and b.HEX.fullmatch(v) for v in expected.values()),
          'input provenance envelope')
    check(doc.get('legacy_modes') in ('git','reviewed-python-exec') and 'retained' in doc
          and (doc['retained'] is None or
               (isinstance(doc['retained'],str) and b.HEX.fullmatch(doc['retained']))),
          'owner scope record')
    if 'identity'+b.SSH_AUTH in expected:
        check(doc['provenance']['identity'+b.SSH_AUTH]==scope(GITHUB),'approval/login profile mismatch')
    check(doc['provenance'][VENV]=='independent-build','Python provenance')
    admission(doc)
    return doc


def effective(files):
    proof=private_receipt()
    if proof['provenance'][VENV]=='independent-build':
        source=protected_python()
        check(runtime_receipt()==proof['files'][VENV],'Python authority changed')
        files=dict(files)
        files[VENV]=(source,'venv')
    return files


def permit_legacy(plan=None):
    # A clean replacement never authenticates the mutable legacy interpreter.
    proof=private_receipt()
    if proof['provenance'][VENV]=='trusted-prior':
        return
    check(plan is not None,'independent legacy recovery required')
    source=c.sources(plan)[VENV][0]
    check(c.snapshot(source,purpose='venv')==proof['files'][VENV],
          'legacy Python needs independently authenticated recovery')


# RELEASE-12 changes only the owner ceremony. Keep DSM10.1's runtime/ledger protocol.
ADOPTION='owner-adopted-current-state'
CERTIFICATE='release12.json'
SCOPE='SSOT-CHARGING-RELEASE-12'
APPROVED='DSM10.2'


def owner_decision():
    import getpass
    import warnings
    check(sys.stderr.isatty() and os.path.exists('/dev/tty'),'owner tty required')
    print('CONTROL RETAIN-TEN LEGACY-13 BOTH_APPROVED SEPARATE_DSM_ACCESS',file=sys.stderr)
    print('Accept only the existing local database, HA, API and broker accounts and both SSH accesses.',file=sys.stderr)
    print('Confirm current operations and separate DSM access. Reject any known reference conflict.',file=sys.stderr)
    print('Confirm working local DB, HA, API and broker accounts; both SSH logins and DSM rescue. Stop on conflict.',
          file=sys.stderr)
    with warnings.catch_warnings():
        warnings.simplefilter('error',getpass.GetPassWarning)
        decision=getpass.getpass('Adopt current reviewed inputs without historical assurance. Type ADOPT-CURRENT: ')
    check(decision=='ADOPT-CURRENT','explicit owner adoption absent')


def local_route(host):
    """No DNS, redirects or credential-bearing probes."""
    import ipaddress
    check(host and host.isascii() and len(host)<=253,'local route required')
    try:
        ip=ipaddress.ip_address(host)
    except ValueError:
        check(not re.fullmatch(r'[0-9.]+',host) and
              all(re.fullmatch(r'[a-z0-9_][a-z0-9_-]{0,62}',part) for part in host.lower().split('.'))
              and ('.' not in host or host.lower().endswith(('.local','.lan','.home.arpa','.internal'))),
              'unreviewed name scope')
        return
    check(any(ip in ipaddress.ip_network(block) for block in
              ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','fc00::/7')),'unexpected remote address')


def route_contract(rows):
    contracts(rows)
    root,app,broker=(rows[name] for name in ENVIRONMENTS)
    pair={'MQTT_USERNAME','MQTT_PASSWORD'}
    check(not set(root)&pair or pair<=set(root),'incomplete root broker pair')
    for key in ('MQTT_HOST','MQTT_PORT','MIGRATION_DATABASE_URL'):
        if key in root:
            target=app if key.endswith('DATABASE_URL') else broker
            check(root[key]==target.get(key,'1883' if key=='MQTT_PORT' else None),
                  'root route conflict')
    if pair<=set(root):
        for other in (app,broker):
            if pair<=set(other):
                check((root['MQTT_USERNAME']==other['MQTT_USERNAME'])==
                      (root['MQTT_PASSWORD']==other['MQTT_PASSWORD']),'mixed root service account')
    for group in (root,app):
        for key in ('DATABASE_URL','MIGRATION_DATABASE_URL','HA_URL','HA_BASE_URL'):
            if key not in group:
                continue
            url=urlsplit(group[key])
            local_route(url.hostname)
            check(not url.fragment,'route fragment')
            if key.endswith('DATABASE_URL'):
                check(url.username and url.password and url.port!=0,'database access scope')
    aliases={(urlsplit(d[k]).scheme,urlsplit(d[k]).hostname,
              urlsplit(d[k]).port or (443 if d[k].startswith('https:') else 80))
             for d in (root,app) for k in ('HA_BASE_URL','HA_URL') if k in d}
    check(len(aliases)==1,'HA route alias drift')
    local_route(broker['MQTT_HOST'])
    check(1<=int(broker.get('MQTT_PORT','1883'))<=65535,'broker port')
    check(not any(ch.isspace() for ch in broker['MQTT_USERNAME']),'broker account shape')


def same_engine_input(pid,expected):
    # Local equality only. Never invoke env, print a field, or pass private data to a child.
    path=Path('/proc')/str(pid)/'environ'
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as stream:
        raw=stream.read(131073)
    check(0<len(raw)<=131072 and raw.endswith(b'\0'),'engine input framing')
    wanted={k.encode():v.encode() for k,v in expected.items()}
    seen=set()
    for entry in raw[:-1].split(b'\0'):
        name,sep,value=entry.partition(b'=')
        if name in wanted:
            check(sep and name not in seen and hmac.compare_digest(wanted[name],value),
                  'live engine binding mismatch')
            seen.add(name)
    check(seen==set(wanted),'incomplete engine linkage')


def passive_broker(pid,broker):
    # Read at most two bounded socket tables. No service request or output of a peer.
    import ipaddress
    address=broker['MQTT_HOST']
    port=int(broker.get('MQTT_PORT','1883'))
    for table in ('tcp','tcp6'):
        path=Path('/proc')/str(pid)/'net'/table
        if not path.is_file():
            continue
        with path.open() as stream:
            for n,line in enumerate(stream):
                if n>=256:
                    break
                cells=line.split()
                if len(cells)<4 or cells[3]!='01':
                    continue
                peer,number=cells[2].rsplit(':',1)
                if int(number,16)!=port:
                    continue
                data=bytes.fromhex(peer)
                ip=ipaddress.ip_address(b''.join(data[i:i+4][::-1] for i in range(0,len(data),4)))
                ip=getattr(ip,'ipv4_mapped',None) or ip
                local_route(str(ip))
                try:
                    configured=ipaddress.ip_address(address)
                except ValueError:
                    # Docker/local aliases have no independent resolver on the offline verifier.
                    return True
                if ip==configured:
                    return True
    return False


def live_contract(plan,rows):
    import synology as m
    route_contract(rows)
    seen={}
    for role,row in m.rehearsal():
        check(role not in seen and row['health'] in ('healthy','none') and row['state']=='running'
              and row['pid']>1 and row['id'] and row['image'],'unhealthy service')
        check(row['mounts'][str(m.CODE)][0]==plan['previous'],'service checkout drift')
        if role==b.ROLES[0]:
            check(m.public_contract(row)==plan['roles'][role]['base'],'executor service drift')
        if role==b.ROLES[2]:
            broker=rows['engine.env']
            check(set(broker)<=set(row['env_names']),'normalizer schema drift')
            same_engine_input(row['pid'],broker)
            check(passive_broker(row['pid'],broker),'no established broker link')
        seen[role]=tuple(row[k] for k in ('id','image','pid','state','health','restarts','mounts','env_names'))
    check(set(seen)==set(b.ROLES),'service inventory')
    return seen


def adoption_scope(inputs,prior,canonical):
    check(canonical.get('workstation')=='SECOND','approved login pair required')
    # A prior protected assertion is a veto, never an excuse to self-approve a new value.
    if prior is not None:
        known=prior['files']
        check(all(k in inputs and hmac.compare_digest(inputs[k],v) for k,v in known.items() if k!=VENV),
              'protected prior conflict')
    return {k:ADOPTION for k in inputs}


def admission(doc):
    import synology as m
    check(doc.get('certification')==APPROVED and doc.get('basis')==ADOPTION and
          doc.get('historical_authenticity')=='not-fully-proven' and
          doc.get('control')==SCOPE and doc.get('decision')=='EXPLICIT' and
          doc.get('profile')=='RETAIN-TEN+LEGACY-13' and
          type(doc.get('adopted_utc')) is int and doc['adopted_utc']>0 and
          set(doc.get('services',{}))==set(b.ROLES) and
          all(isinstance(v,str) and b.HEX.fullmatch(v) for v in doc['services'].values()),
          'owner adoption receipt scope')


def binding(rows):
    return {role:hashlib.sha256(json.dumps(values,separators=(',',':'),sort_keys=True).encode()).hexdigest()
            for role,values in rows.items()}


def approve_set(plan,canonical,index):
    """One explicit, concealed decision scoped to the unchanged live inputs."""
    import synology as m
    files=c.sources(plan)
    check('identity'+b.SSH_AUTH in files,'missing authorization root')
    projected_login(files,canonical)
    old=Path(plan['previous'])
    prior=legacy_proof()
    names={str(f.relative_to(old)):f for f,_ in c.markers(plan)}
    retained=c.neighbor_inventory(plan)
    modes=source_modes(plan,index) if index else 'git'
    check(retained and modes=='reviewed-python-exec','reviewed production profile changed')
    def capture():
        result={}
        for name,(path,kind) in files.items():
            if name!=VENV:
                result[name]=c.snapshot(path,purpose=kind)
        for key,node in names.items():
            if retained and node==next(c.markers(plan))[0]:
                result[key]=c.projected_pause(plan,retained)
            else:
                result[key]=c.snapshot(node,purpose='flag',skip=('logs',),budget=1024**2)
        return result

    active=files[VENV][0]
    # Both slots are independent of every byte of the live legacy interpreter.
    verified=protected_python()
    check(b.nonoverlap(active,verified),'shared Python root')
    python=runtime_receipt()
    runtime_origin='independent-build'
    tracked_guard(plan,legacy_pin(index,modes))
    before=capture()
    # Do not let a value read for review validate different bytes at the same path.
    check_markers(plan,retained)
    public_ssh(files,canonical)
    verify_projection(projected_login(files,canonical),canonical)
    check(canonical.get('workstation')=='SECOND','approved owner scope changed')
    first=live_contract(plan,config_files(files))
    provenance=adoption_scope(before,prior,canonical)
    verify_keys(files,lambda name:None)
    owner_decision()
    check(before==capture(),'private input changed during owner verification')
    check(binding(live_contract(plan,config_files(files)))==binding(first),'live service drift')
    check(legacy_proof()==prior,'trusted reference drift')
    check(python==runtime_receipt() and verified==protected_python(),'independent environment drift')
    tracked_guard(plan,legacy_pin(index,modes))
    check_markers(plan,retained)
    check(before==capture(),'private input changed during owner verification')
    provenance['identity'+b.SSH_AUTH]=scope(canonical)
    before[VENV]=python
    provenance[VENV]=runtime_origin
    return dict(version=PROTOCOL,baseline=m.BASE,infra=INFRA_PIN,lock=rt.recipe_id(),
                certification=APPROVED,basis=ADOPTION,historical_authenticity='not-fully-proven',
                control=SCOPE,decision='EXPLICIT',profile='RETAIN-TEN+LEGACY-13',
                adopted_utc=int(__import__('time').time()),services=binding(first),
                files=before,provenance=provenance,retained=retained,legacy_modes=modes)


def certify(index,canonical):
    """A distinct, explicitly approved private receipt only. Never invoked by evidence."""
    import synology as m
    check(os.geteuid()==0,'owner identity')
    check(sys.stderr.isatty(),'dedicated owner tty')
    folder,_=locations()
    c.anchor(folder)
    c.no_redirect(folder,list(c.mount_roots()))
    path=folder/CERTIFICATE
    check(not os.path.lexists(folder/'release07.json') and not os.path.lexists(path) and
          not os.path.lexists(m.TREE),'occupied handoff or receipt')
    print('PREVIOUS_CERTIFICATE=ABSENT RELEASE12_SLOT=EMPTY RELEASE_HOLD',flush=True)
    c.audit_engine({})
    plan,row=read_plan()
    abi_probe(row)
    check(canonical is GITHUB and canonical.get('workstation')=='SECOND','owner scope absent')
    receipt=approve_set(plan,canonical,index)
    again=m.inspect(row['id'])
    check(all(again[k]==row[k] for k in ('id','pid','mounts','state')),'owner review service drift')
    check(not os.path.lexists(folder/'release07.json') and not os.path.lexists(m.TREE),
          'changed owner scope')
    admission(receipt)
    os.umask(0o077)
    m.save(path,receipt)
    check(private_receipt()==receipt,'private receipt readback')
    c.check_inputs(plan)
    print('DSM10.2 OWNER_ADOPTION=PASS PROVENANCE='+ADOPTION+' NEXT=CONTROL_REVIEW RELEASE_HOLD')


def legacy_coverage(plan,document):
    old=Path(plan['previous'])
    named=c.sources(plan)
    expected=document['files']
    flags={str(node.relative_to(old)):node for node,_ in c.markers(plan)}
    for number,group in enumerate([set(ENVIRONMENTS),{VENV},set(named)-set(ENVIRONMENTS)-{VENV},set(flags)],1):
        covered=group.intersection(expected)
        matches=0
        if number!=2:
            for name in sorted(covered):
                if name in flags:
                    value=c.snapshot(flags[name],purpose='flag',skip=('logs',),budget=1024**2)
                else:
                    path,kind=named[name]
                    value=c.snapshot(path,purpose=kind)
                matches+=hmac.compare_digest(expected[name],value)
        print('historical_scope',number,'covered',len(covered),'required',len(group),
              'exact_matches',matches if number!=2 else 'DEFERRED','origin=OWNER_TO_CONFIRM')
    check(not set(expected)-set(named)-set(flags),'unknown previous receipt entries')


def abi_probe(row):
    # The procfs magic link is intentional. Read a fixed ELF header, never run it.
    import synology as m
    target=m.mapped(row['pid'])/'usr/bin/python3.12'
    with os.fdopen(os.open(target,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY),'rb') as binary:
        info=os.fstat(binary.fileno())
        check(stat.S_ISREG(info.st_mode) and info.st_size>1024 and info.st_mode & 0o111,
              'runtime binary type')
        head=binary.read(20)
    check(head[:7]==bytes((127,69,76,70,2,1,1)) and head[18:]==bytes((62,0)),
          'CP312 platform needs a separate recipe')
    print('runtime_target=CP312_LINUX_X86_64 image_origin=OWNER_CONTRACT')


def check_receipt_and_drift(plan):
    import synology as m
    prior=Path(plan['previous'])
    files=c.sources(plan)
    check(any(name.endswith('_key') for name in files),'missing server pin')
    doc=private_receipt()
    check_markers(plan,doc.get('retained'))
    tracked_guard(plan,legacy_pin(m.RELEASE_INPUTS,doc.get('legacy_modes','git')))
    groups={str(source.relative_to(prior)) for source,_ in c.markers(plan)}
    check(set(doc['files'])==set(files)|groups,'identity source inventory drift')
    # Re-check the approved operation, independently sealed runtime and both logins.
    check(doc['provenance']['identity'+b.SSH_AUTH]==scope(GITHUB),
          'owner authorization scope missing')
    projected_login(files,GITHUB)
    rows=config_files(files)
    route_contract(rows)
    if not os.path.lexists(m.TREE):
        check(binding(live_contract(plan,rows))==doc['services'],'adopted services changed')
    check(all((k=='identity'+b.SSH_AUTH and doc['provenance'][k]==scope(GITHUB)) or
              (k==VENV and doc['provenance'][k]=='independent-build') or
              (k not in (VENV,'identity'+b.SSH_AUTH) and doc['provenance'][k]==ADOPTION)
              for k in doc['files']),'input provenance drift')
    return effective(files)
