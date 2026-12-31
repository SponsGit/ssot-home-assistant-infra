"""Synology release boundary. Docker CLI, no runtime checkout commands."""
import argparse
import fcntl
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT = '/ssot'
PROJECT = 'tools/energy-market-ingest'
ROLES = ('executor', 'admin', 'normalizer')
# Directory binds preserve sibling temporary files, directory locks and atomic rename.
STATE = {
    'executor': ['runtime-data/energy_market/logs', 'runtime-data/energy_registration/logs', 'runtime-data/em_allocator',
                 'runtime-data/live_charging_registration/logs'],
    'admin': ['runtime-data/charging_admin'],
    'normalizer': [PROJECT + '/runtime-data'],
}
# Live flags and paused markers stay on the read-only parent.
PINS = ('backup', 'restore', 'identity', 'paths', 'ssh', 'network', 'dependencies',
        'locks', 'capacity', 'dsm', 'rollback', 'writers', 'review')
HEX = re.compile('[0-9a-f]{64}')


class Hold(Exception):
    pass


def check(ok, reason='contract'):
    if not ok:
        raise Hold(reason)


def private_file(path):
    st = path.lstat()
    check(path.is_absolute() and path.resolve(strict=True) == path and stat.S_ISREG(st.st_mode)
          and st.st_uid == os.geteuid() and st.st_nlink == 1 and not st.st_mode & 0o077, 'private file')


def unique(pairs):
    data = dict(pairs)
    check(len(pairs) == len(data), 'duplicate key')
    return data


def pinned(path, pin):
    private_file(path)
    with path.open('rb') as f:
        raw = f.read(128 * 1024 + 1)
    check(len(raw) <= 128 * 1024 and hashlib.sha256(raw).hexdigest() == pin, 'external pin')
    return json.loads(raw, object_pairs_hook=unique)


def valid_name(value):
    return isinstance(value, str) and re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_.-]{0,62}', value)


def nonoverlap(a, b):
    return a != b and a not in b.parents and b not in a.parents


def absolute(value):
    p = Path(value)
    check(p.is_absolute() and str(p) == value and p != Path('/') and '..' not in p.parts
          and not any(c in value for c in ',:\n\r\x00'), 'invalid path')
    return p


def layout(plan, role):
    root = absolute(plan['release'])
    role_spec = plan['roles'][role]
    result = {ROOT: (str(root), False)}
    prior = absolute(plan['previous'])
    check(nonoverlap(root, prior), 'isolated checkout required')
    if role == 'executor':
        for marker in ('energy_registration', 'live_charging_registration'):
            sub = 'runtime-data/' + marker
            result[ROOT + '/' + sub] = (str(prior / sub), False)
    if role == 'admin':
        sub = PROJECT + '/runtime-data'
        result[ROOT + '/' + sub] = (str(prior / sub), False)
    for sub in STATE[role]:
        result[ROOT + '/' + sub] = (str(prior / sub), True)
    for file in ('.env',PROJECT+'/.env'):
        result[ROOT+'/'+file] = (str(prior/file),False)
    for entry in role_spec['binds']:
        dst = absolute(entry['target'])
        src = absolute(entry['source'])
        check(nonoverlap(dst, Path(ROOT)) and nonoverlap(src, root) and nonoverlap(src, prior), 'alias')
        check(all(nonoverlap(dst, Path(t)) for t in result), 'duplicate target')
        check(str(dst) not in ('/proc','/sys','/dev','/run','/var/run')
              and not str(dst).endswith('.sock'), 'privileged alias')
        # Existing mappings must be mapped privately and approved, never inferred.
        kind = entry['kind']
        check(kind in ('home', 'ssh', 'ha', 'raw', 'input') and
              (role == 'executor' or kind == 'input'), 'bind kind')
        if kind == 'raw':
            check(str(dst)=='/var/lib/ssot/raw' and len(src.parts)>=4, 'archive override')
        if kind == 'input':
            check(str(dst).startswith('/run/secrets/'), 'unapproved target')
        if kind == 'home':
            check(str(dst) == '/home/dev', 'development mount')
        if kind == 'ssh':
            check(dst.parent == Path('/etc/ssh') and re.fullmatch('ssh_host_[a-z0-9]+_key(?:[.]pub)?|sshd_config|authorized_keys', dst.name), 'host identity')
        if kind == 'ha':
            check(str(dst) == '/run/secrets/ha_root_ed25519', 'HA identity')
        result[str(dst)] = (str(src), kind in ('home','raw'))
    return result


def contract(plan):
    check(type(plan['writer_uid']) is int and plan['writer_uid']>0, 'dedicated writer')
    check(set(plan)=={'roles','sha','release','previous','writer_uid','change','dormant'}, 'unknown contract fields')
    check(set(plan['roles']) == set(ROLES), 'roles')
    check('/ssot' not in (plan['release'],plan['previous']) and
          all(nonoverlap(absolute(plan['release']),d) for d in (Path('/ssot'),Path('/home'),Path('/tmp'))),
          'host release required')
    check(HEX.fullmatch(plan['change']) and re.fullmatch('[a-f0-9]{40}', plan['sha']), 'release')
    names, ids = set(), set()
    for role, spec in plan['roles'].items():
        check(set(spec)=={'name','candidate','saved','old','image','network','workdir','entrypoint',
                          'argv','ports','port_map','env_names','env_file','binds','restart'}, 'unknown role')
        for key in ('name', 'candidate', 'saved'):
            name = spec[key]
            check(valid_name(name) and name not in names, 'name collision')
            names.add(name)
        check(HEX.fullmatch(spec['old']) and spec['old'] not in ids, 'old ID')
        ids.add(spec['old'])
        check(re.fullmatch('sha256:[a-f0-9]{64}', spec['image']), 'image digest')
        check(spec['restart'] in ('always', 'unless-stopped') and spec['restart'] ==
              ('always' if role == 'executor' else 'unless-stopped'), 'restart policy')
        check(valid_name(spec['network']) and spec['network'] not in ('host','none','container'), 'network')
        check(all(isinstance(x, str) and x and not x.startswith('-') and
                  re.fullmatch('[A-Za-z0-9.:/-]+', x) for x in spec['ports']), 'port contract')
        check(spec['workdir'].startswith('/') and isinstance(spec['argv'], list)
              and all(isinstance(v, str) and '\x00' not in v for v in spec['argv']), 'startup')
        check(spec['entrypoint'].startswith('/') and not any(c in spec['entrypoint'] for c in '\n\r '), 'entrypoint')
        check(all(re.fullmatch('[A-Za-z_][A-Za-z0-9_]*', name) for name in spec['env_names']), 'environment')
        layout(plan, role)
    for role,spec in plan['roles'].items():
        check(spec['name'] not in plan['dormant'], 'dormant collision')
        check(all('secret' not in arg.lower() and 'password' not in arg.lower()
                  and 'token=' not in arg.lower() for arg in spec['argv']), 'sensitive launch')
    check(nonoverlap(absolute(plan['previous']),absolute(plan['release'])),'same checkout')
    check(isinstance(plan['dormant'],dict) and len(set(plan['dormant'].values()))==5
          and all(HEX.fullmatch(v) and v not in ids for v in plan['dormant'].values()),'retired identity')
    check(len(plan['dormant'])==len(set(plan['dormant']))==5 and all(valid_name(x) for x in plan['dormant'])
          and not names.intersection(plan['dormant']), 'dormant collision')
    kinds = [m['kind'] for m in plan['roles']['executor']['binds']]
    ssh = {m['target'] for m in plan['roles']['executor']['binds'] if m['kind']=='ssh'}
    check({'/etc/ssh/sshd_config','/etc/ssh/authorized_keys'} <= ssh and
          any(k.endswith('_key') for k in ssh), 'host identity')
    locations = [(role,absolute(m['source'])) for role,r in plan['roles'].items() for m in r['binds']]
    for i,(_,src) in enumerate(locations):
        check(all(nonoverlap(src,p) for _,p in locations[:i]), 'input source alias')
    check(kinds.count('home') == kinds.count('ha') == kinds.count('raw') == 1 and 'ssh' in kinds, 'missing identity')


def create_args(plan, role):
    spec = plan['roles'][role]
    args = ['create','--pull=never','--name',spec['candidate'],'--restart=no',
            '--network',spec['network'],'--workdir',spec['workdir'],
            '--entrypoint',spec['entrypoint'],'--security-opt','no-new-privileges:true']
    for port in spec['ports']:
        args.extend(['--publish',port])
    if spec['env_file']:
        args.extend(['--env-file',str(absolute(spec['env_file']))])
    args.extend(['--env','PYTHONDONTWRITEBYTECODE=1','--env','GIT_OPTIONAL_LOCKS=0'])
    for dest,(source,write) in layout(plan,role).items():
        mount = f'type=bind,src={source},dst={dest},bind-propagation=rprivate'
        args.extend(['--mount',mount if write else mount+',readonly'])
    return args + [spec['image'],*spec['argv']]


def docker(*args):
    p = subprocess.run(['/usr/local/bin/docker', *args], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, timeout=70, check=False,
                       env={'PATH':'/usr/local/bin:/usr/bin:/bin','HOME':'/nonexistent'})
    check(p.returncode == 0, 'engine rejected operation')
    return p.stdout.decode().strip()


def inspect(name):
    # No private values, process arguments, key material or environment values in output.
    fmt = ('{{.Id}}|{{.Name}}|{{.Image}}|{{.State.Status}}|{{.HostConfig.RestartPolicy.Name}}|'
           '{{.HostConfig.AutoRemove}}|{{.HostConfig.Privileged}}|{{.HostConfig.NetworkMode}}|'
           '{{.Config.WorkingDir}}|{{json .Mounts}}|{{json .HostConfig.PortBindings}}|'
           '{{json .HostConfig.CapAdd}}|{{.HostConfig.PidMode}}|{{.HostConfig.VolumesFrom}}|'
           '{{range .Config.Env}}{{index (split . "=") 0}},{{end}}')
    v = docker('inspect','--type=container','-f',fmt,name).split('|')
    check(len(v)==15 and HEX.fullmatch(v[0]), 'inspection')
    check(v[5:7]==['false','false'] and json.loads(v[11]) in (None,[]) and v[12]=='' and v[13] in ('[]','<no value>'),
          'unsafe host context')
    lifecycle = docker('inspect','--type=container','-f','{{.State.ExitCode}}:{{.State.OOMKilled}}:{{.RestartCount}}',name)
    check(docker('inspect','--type=container','-f','{{.State.Running}}',name)
          == ('true' if v[3]=='running' else 'false'), 'running disagreement')
    return dict(clean_exit=lifecycle in ('0:false:0','143:false:0'),id=v[0],name=v[1].lstrip('/'),image=v[2],state=v[3],policy=v[4],network=v[7],
                workdir=v[8],mounts=json.loads(v[9]),ports=json.loads(v[10]) or {},
                env=sorted(set(v[14].rstrip(',').split(','))))


def profile(plan, role, row, old):
    spec = plan['roles'][role]
    check(row['image']==spec['image'] and row['network']==spec['network']
          and row['workdir']==spec['workdir'] and row['ports']==spec['port_map'], 'service drift')
    required = set(spec['env_names'])
    if not old:
        required.update(('PYTHONDONTWRITEBYTECODE','GIT_OPTIONAL_LOCKS'))
    check(set(row['env'])==required, 'environment drift')
    actual = {}
    for m in row['mounts']:
        name = m['Destination']
        check(m.get('Propagation','rprivate')=='rprivate','unreviewed propagation')
        check(m['Type']=='bind' and name not in actual and type(m['RW']) is bool, 'unknown volume')
        actual[name] = m['Source'],m['RW']
    expected = layout(plan,role)
    if old:
        expected = {p:(src,True) for p,(src,_) in expected.items() if not p.startswith(ROOT+'/') and p!='/var/lib/ssot/raw'}
        expected[ROOT] = (plan['previous'], True)
    check(actual == expected, 'mount drift')


SSH_AUTH = '/etc/ssh/authorized_keys'


def authorization(source):
    # DEVCONTAINER_LIFECYCLE.md: AuthorizedKeysFile uses a per-user child.
    # Inspect only the two known entries. Never enumerate or open keys.
    directory=Path(source)
    entry=directory/'dev'
    try:
        folder=directory.lstat()
        check(stat.S_ISDIR(folder.st_mode) and directory.resolve(strict=True)==directory,
              'SSH authorization directory')
        check(stat.S_IMODE(folder.st_mode)==0o755,'SSH authorization directory mode')
        key=entry.lstat()
        check(stat.S_ISREG(key.st_mode) and key.st_nlink==1 and key.st_size>0,
              'SSH authorization user file')
        check(stat.S_IMODE(key.st_mode)==0o600,'SSH authorization user mode')
    except OSError:
        raise Hold('SSH authorization metadata unavailable') from None
    return directory,entry


def paths(plan, role):
    root = absolute(plan['release'])
    for target,(source,writable) in layout(plan,role).items():
        p=Path(source)
        check(p.resolve(strict=True)==p, 'symlink')
        check(not stat.S_ISSOCK(p.stat().st_mode), 'unexpected mapping')
        if target.startswith(ROOT+'/'):
            mountpoint=root/target[len(ROOT)+1:]
            check(mountpoint.resolve(strict=True)==mountpoint and
                  (mountpoint.is_file() if target.endswith('/.env') else mountpoint.is_dir()), 'mount placeholder')
        if target==ROOT:
            check(p.is_dir() and p.stat().st_uid==plan['writer_uid'] and
                  not p.stat().st_mode & 0o022, 'release parent authority')
            for leaf in ('.git','.git/refs','.git/objects',PROJECT+'/scripts',PROJECT+'/src'):
                code=p/leaf
                info=code.stat()
                check(code.resolve(strict=True)==code and info.st_uid==plan['writer_uid']
                      and not info.st_mode & 0o022,'unsafe Git or code owner')
            for key in ('commondir','objects/info/alternates','objects/info/http-alternates',
                        'index.lock','HEAD.lock','packed-refs.lock','MERGE_HEAD'):
                check(not os.path.lexists(p/'.git'/key),'shared or busy metadata')
        if target==SSH_AUTH:
            authorization(p)
        if target.endswith('/.env'):
            check(p.is_file() and p.stat().st_nlink==1, 'private configuration')
            continue
        if target.startswith(ROOT+'/'):
            check(not any(p.samefile(root/q) for q in ('.git','.git/refs','.git/objects',PROJECT+'/scripts',
                                                        PROJECT+'/src',PROJECT+'/.venv')), 'write alias')
            check(p.is_dir() and p.stat().st_dev==Path(plan['previous']).stat().st_dev, 'state storage')
        if writable:
            check(p.is_dir() and not p.is_mount(), 'unexpected writer mount')
        if not target.startswith(ROOT):
            check(not any(p.samefile(root/q) for q in ('.git/refs','.git/objects',PROJECT+'/scripts',
                                                        PROJECT+'/src',PROJECT+'/.venv')), 'input alias')
            check(not p.samefile(root) and not p.samefile(root/'.git'), 'source alias')
    spec=plan['roles'][role]
    if spec['env_file']:
        env=absolute(spec['env_file'])
        private_file(env)
        check(nonoverlap(env,root) and nonoverlap(env,Path(plan['previous'])), 'private input alias')
    for location in (root,root.parent,root/'.git',root/'.git/refs',root/'.git/objects',root/PROJECT,
                     root/PROJECT/'scripts',root/PROJECT/'src',root/PROJECT/'.venv'):
        info=location.stat()
        check(location.is_dir() and location.resolve(strict=True)==location and
              info.st_uid==plan['writer_uid'] and not info.st_mode & 0o022,'unsafe release identity')
    for key in ('commondir','objects/info/alternates','objects/info/http-alternates','MERGE_HEAD',
                'index.lock','HEAD.lock','packed-refs.lock','config.lock','refs/heads/main.lock',
                'refs/remotes/origin/main.lock'):
        check(not os.path.lexists(root/'.git'/key),'shared or busy metadata')
    check((root/'.git').is_dir() and not (root/'.git').is_symlink(), 'checkout')
    check((root/'.git/HEAD').read_text().strip()=='ref: refs/heads/main', 'branch drift')
    check(not os.path.lexists(root/'.git/worktrees'), 'linked release')
    refs(root,plan['sha'])


def refs(root,sha):
    head=root/'.git/HEAD'
    check(head.resolve(strict=True)==head and head.read_text().strip()=='ref: refs/heads/main','head alias')
    for ref in ('refs/heads/main','refs/remotes/origin/main'):
        p=root/'.git'/ref
        check(not p.is_symlink() and p.resolve()==p, 'ref alias')
        if p.exists():
            check(p.read_text().strip()==sha, 'ref drift')
        else:
            packed=root/'.git/packed-refs'
            check(packed.resolve(strict=True)==packed and packed.stat().st_size<=1048576, 'unbounded refs')
            check(packed.read_text().splitlines().count(sha+' '+ref)==1, 'ref drift')


def identity(row, name, oid, states, policies):
    check(row['id']==oid and row['name']==name and row['state'] in states and row['policy'] in policies,
          'unexpected identity or lifecycle')


def transition(plan, role, phase, new_id=None, call=docker, read=inspect, verify_paths=paths):
    """Advance exactly one role. Keep old and candidate identities throughout."""
    contract(plan)
    return handoff(plan, role, phase, new_id, call, read, verify_paths, profile, create_args)


def handoff(plan, role, phase, new_id, call, read, verify_paths, compare, build):
    # Both the generic contract and the DSM adapter fence the same two identities.
    spec=plan['roles'][role]
    old=spec['old']
    name=spec['name']
    saved=spec['saved']
    candidate=spec['candidate']
    old_row=read(old)
    compare(plan,role,old_row,True)
    check(old_row['name'] in (name,saved), 'old name drift')
    check(old_row['policy'] in (spec['restart'],'no'), 'old policy drift')
    if phase!='rollback':
        verify_paths(plan,role)
    if phase=='prepare' and not new_id:
        identity(old_row,name,old,['running'],[spec['restart']])
        fresh=call(*build(plan,role))
        check(HEX.fullmatch(fresh) and fresh!=old, 'create incomplete')
        fresh_row=read(fresh)
        identity(fresh_row,candidate,fresh,['created'],['no'])
        compare(plan,role,fresh_row,False)
        return fresh
    check(new_id and HEX.fullmatch(new_id) and new_id!=old, 'new ID required')
    check(new_id not in set(plan['dormant'].values()) | {x['old'] for x in plan['roles'].values()},'replacement identity')
    new=read(new_id)
    check(new['name'] in (candidate,name) and new['id']==new_id, 'candidate mismatch')
    check(old_row['state'] in ('running','exited') and new['state'] in ('running','created','exited'), 'unexpected lifecycle')
    check(not (old_row['state']==new['state']=='running'), 'two writers')
    check(new['image']==spec['image'], 'wrong replacement')
    if new['state']=='exited':
        check(new['clean_exit'], 'candidate needs reconciliation')
    if phase=='rollback':
        check(new['name']==candidate or old_row['name']==saved,'ambiguous service owner')
        if old_row['state']=='running':
            check(old_row['name']==name and new['name']==candidate and new['policy']=='no','unexpected fallback')
            if old_row['policy']=='no':
                call('update','--restart='+spec['restart'],old)
            identity(read(old),name,old,['running'],[spec['restart']])
            return 'ORIGINAL'
        check(old_row['clean_exit'],'old stop requires reconciliation')
        check(old_row['policy']=='no' and old_row['state']=='exited','old not fenced')
        check(new['name']==name or new['policy']=='no','unfenced replacement')
        if new['policy']!='no':
            call('update','--restart=no',new_id)
            check(read(new_id)['policy']=='no','unfenced candidate')
        if new['state']=='running':
            check(new['name']==name, 'unexpected owner')
            call('stop','--time','60',new_id)
            done=read(new_id)
            check(done['state']=='exited' and done['clean_exit'],'unclean replacement')
        check(read(new_id)['state'] in ('created','exited') and read(new_id)['policy']=='no','candidate not fenced')
        if new['name']==name:
            call('rename',new_id,candidate)
        if old_row['name']==saved:
            call('rename',old,name)
        identity(read(old),name,old,['exited'],['no'])
        call('start',old)
        call('update','--restart='+spec['restart'],old)
        identity(read(old),name,old,['running'],[spec['restart']])
        return 'ORIGINAL'
    compare(plan,role,new,False)
    if phase in ('prepare','verify'):
        identity(old_row,name,old,['running'],[spec['restart']])
        identity(new,candidate,new_id,['created'],['no'])
        return 'PREPARED'
    check(phase=='switch','unknown phase')
    if new['state']=='running':
        identity(old_row,saved,old,['exited'],['no'])
        identity(new,name,new_id,['running'],[spec['restart']])
        return 'ALREADY_ACTIVE'
    identity(old_row,name,old,['running'],[spec['restart']])
    identity(new,candidate,new_id,['created'],['no'])
    call('update','--restart=no',old)
    identity(read(old),name,old,['running'],['no'])
    call('stop','--time','60',old)
    ended=read(old)
    identity(ended,name,old,['exited'],['no'])
    check(ended['clean_exit'], 'unclean stop')
    call('rename',old,saved)
    call('rename',new_id,name)
    identity(read(old),saved,old,['exited'],['no'])
    identity(read(new_id),name,new_id,['created'],['no'])
    call('start',new_id)
    identity(read(new_id),name,new_id,['running'],['no'])
    call('update','--restart='+spec['restart'],new_id)
    identity(read(new_id),name,new_id,['running'],[spec['restart']])
    return 'VALIDATE'


def preflight(plan, read=inspect, verify_paths=paths):
    contract(plan)
    for name in plan['dormant']:
        row=read(name)
        check(row['name']==name and row['id']==plan['dormant'][name] and row['state']=='exited' and row['policy']=='no', 'lost retired context')
    for role, spec in plan['roles'].items():
        verify_paths(plan,role)
        row=read(spec['old'])
        identity(row,spec['name'],spec['old'],['running'],[spec['restart']])
        profile(plan,role,row,True)
    refs(absolute(plan['previous']),plan['sha'])
    return 'PRECHECK_ONLY'


def permit(body, phase, role, candidate, pin, now):
    check(set(body)=={'scope','role','candidate','plan','not_before','until','evidence'}, 'permit schema')
    check((body['scope'],body['role'],body['candidate'],body['plan'])==(phase,role,candidate,pin),'approval mismatch')
    check(all(type(body[k]) is int for k in ('not_before','until'))
          and body['not_before']<=now<body['until']<=body['not_before']+900, 'window')
    check(set(body['evidence'])==set(PINS) and
          all(isinstance(v,str) and HEX.fullmatch(v) and v != '0'*64 for v in body['evidence'].values()),
          'missing evidence')


def guard_probe(name, sha, archive='/var/lib/ssot/raw', run=docker):
    # No scheduler call and no business script invocation.
    code = ('set -euo pipefail\n'
            'test "$GIT_OPTIONAL_LOCKS:$PYTHONDONTWRITEBYTECODE" = 0:1\n'
            'test -w /tmp && test -w /home/dev && test -d '+archive+'\n'
            'test -r /ssot/.env && test -r /ssot/'+PROJECT+'/.env\n'
            'test -z "${SSOT_PRODUCTION_REPO_ROOT-}${SSOT_PRODUCTION_REMOTE_REF-}${SSOT_PRODUCTION_BRANCH-}"\n'
            'test -z "${GIT_DIR-}${GIT_WORK_TREE-}${GIT_COMMON_DIR-}${GIT_CONFIG_COUNT-}"\n'
            'source /ssot/'+PROJECT+'/ops/runtime/ssot_runtime_guard.sh\n'
            'ssot_require_canonical_production_checkout\n'
            'test "$SSOT_RUNTIME_COMMIT" = "$1"\n'
            'test "$SSOT_RUNTIME_REPO_ROOT" = /ssot\n'
            '[[ "$EPOCHSECONDS" =~ ^[0-9]+$ ]]\n'
            'cd /ssot/'+PROJECT+'\n'
            'test -x .venv/bin/python\n'
            'for f in scripts/run_daily_day_ahead_pipeline.sh scripts/run_daily_day_ahead_scheduler.sh scripts/run_em_allocator_cycle.sh scripts/run_energy_raw_cleanup.sh scripts/run_energy_registration_cycle.sh scripts/run_guarded_energy_registration_cycle.sh scripts/run_ha_p1_ingest.sh scripts/run_live_charging_registration_cycle.sh scripts/run_meter_pt15m_current_day.sh scripts/run_meter_pt15m_yesterday.sh; do test -r "$f"; bash -n "$f"; done\n'
            '.venv/bin/python -B -c "import psycopg, sqlalchemy, paho.mqtt.client, dotenv"')
    run('exec',
           name,'/usr/bin/env','bash','-c',code,'owner-probe',sha)


def effective(name,run=docker):
    pid=run('inspect','--type=container','-f','{{.State.Pid}}',name)
    check(pid.isdecimal() and int(pid)>1,'service PID')
    actual={}
    with open('/proc/'+pid+'/mountinfo') as entries:
        for line in entries:
            fields=line.split()
            dest=fields[4]
            if dest==ROOT or dest.startswith(ROOT+'/') or dest.startswith(('/home/','/etc/ssh/','/run/secrets/','/var/lib/ssot/')):
                check(dest not in actual,'stacked mount')
                actual[dest]=fields[5].split(',')[0]=='rw'
    check(pid==run('inspect','--type=container','-f','{{.State.Pid}}',name),'PID changed')
    return actual


def validate(plan,role,new_id,read=inspect,probe=guard_probe,map_flags=effective):
    check(new_id and HEX.fullmatch(new_id),'candidate ID')
    spec=plan['roles'][role]
    identity(read(spec['old']),spec['saved'],spec['old'],['exited'],['no'])
    row=read(new_id)
    identity(row,spec['name'],new_id,['running'],[spec['restart']])
    profile(plan,role,row,False)
    mounts=map_flags(new_id)
    check(mounts=={dest:rw for dest,(_,rw) in layout(plan,role).items()}, 'effective mount disagreement')
    if role=='executor':
        probe(new_id,plan['sha'])
    return 'CHECK_AUTONOMOUS_CYCLES'


def run(args):
    check(args.phase=='spec' or os.geteuid()==0,'owner terminal')
    plan=pinned(args.plan,args.pin)
    contract(plan)
    if args.phase=='spec':
        return 'OFFLINE_CONTRACT_ONLY'
    if args.phase=='preflight':
        return preflight(plan)
    if args.phase=='validate':
        check(args.role and args.candidate, 'explicit validation target')
        paths(plan,args.role)
        return validate(plan,args.role,args.candidate)
    check(args.role and ((args.phase=='prepare' and args.candidate is None) or
                         (args.phase!='prepare' and args.candidate and HEX.fullmatch(args.candidate))),
          'specific role and ID required')
    check(args.permit and args.ticket,'fresh owner permit required')
    approval=pinned(args.permit,args.ticket)
    permit(approval,args.phase,args.role,args.candidate,args.pin,time.time())
    check(args.permit.parent == args.plan.parent, 'one trusted control root')
    lock=args.plan.parent
    check(lock.stat().st_uid==0 and not lock.stat().st_mode & 0o077, 'unsafe control directory')
    fd=os.open(lock,os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX | fcntl.LOCK_NB)
        for name in plan['dormant']:
            row=inspect(name)
            check(row['id']==plan['dormant'][name] and row['state']=='exited' and row['policy']=='no', 'preserve context')
        previous=absolute(plan['previous'])
        check(previous.resolve(strict=True)==previous and previous.is_dir(),'fallback path')
        refs(previous,plan['sha'])
        if args.phase=='switch':
            check(args.candidate and HEX.fullmatch(args.candidate),'target ID')
            check(docker('inspect','--type=container','-f','{{.State.Status}}',args.candidate)=='created'
                  or inspect(args.candidate)['name']==plan['roles'][args.role]['name'],'unapproved lifecycle')
        def gated(*cmd):
            permit(approval,args.phase,args.role,args.candidate,args.pin,time.time())
            return docker(*cmd)
        for other,spec in plan['roles'].items():
            if other==args.role:
                continue
            live=inspect(spec['name'])
            check(live['state']=='running' and live['policy']==spec['restart'], 'peer not stable')
            if live['id']!=spec['old']:
                identity(inspect(spec['old']),spec['saved'],spec['old'],['exited'],['no'])
            profile(plan,other,live,live['id']==spec['old'])
        return transition(plan,args.role,args.phase,args.candidate,call=gated)
    finally:
        os.close(fd)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=('spec','preflight','prepare','verify','switch','validate','rollback'))
    parser.add_argument('plan',type=Path)
    parser.add_argument('--pin',required=True)
    parser.add_argument('--role',choices=ROLES)
    parser.add_argument('--candidate')
    parser.add_argument('--permit',type=Path)
    parser.add_argument('--ticket')
    args=parser.parse_args()
    try:
        print(run(args))
        return 0
    except Hold as exc:
        print('HOLD',str(exc),file=sys.stderr)
    except Exception:
        print('HOLD: inspect protected change record and identities privately',file=sys.stderr)
    return 2


if __name__=='__main__':
    raise SystemExit(main())
