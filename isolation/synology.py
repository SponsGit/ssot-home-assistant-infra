"""Synology RELEASE-05. Offline preparation and explicit one-service handover."""
import argparse
import fcntl
import datetime
import errno
import json
import os
import re
import shutil
import signal
import hashlib
import stat
import shlex
import seed
import subprocess
import sys
import time
from pathlib import Path

import boundary as b
import custody as c
import evidence as ev

BASE = 'b0d63397e2ca4aa2ae836b7be9317eb1d961fa4f'
ORIGIN = 'https://github.com/SponsGit/ssot-home-assistant.git'
SERVICES = dict(zip(b.ROLES, ["dev-ubuntu","ssot-charging-admin","ssot-bmw-cardata-normalizer"]))
ENVFILE = Path('/volume1/docker/bmw-cardata-normalizer/.env')
CODE = Path(b.ROOT)
APP = b.PROJECT
HOME = '/home/dev'
TREE = Path('/volume1/ssot-release-06')
LIVE = TREE/'state'
WRITER_HOME = TREE/'writer'
CHECKOUT = WRITER_HOME/'production'
CONTROL = TREE/'rollback'
LEDGER = CONTROL/'services.json'
ARCHIVE = 'runtime-data/energy_market/raw'
MARKET = ARCHIVE + '/entsoe/day_ahead_prices/be'
TRACKED = MARKET + '/2026/04'
LOCKS = ["/tmp/energy_registration_cycle.lock","/tmp/live_charging_registration_cycle.lock"]
GIT_SOURCE = 'ssot-release05-source-b0d63397'
ENGINE = next((p for p in ['/usr/local/bin/docker','/usr/bin/docker','/var/packages/ContainerManager/target/usr/bin/docker']
               if Path(p).is_file() and os.access(p,os.X_OK)),None)
check = b.check
Hold = b.Hold


def response_error(operation,reply):
    # Docker can echo a failing template value. Never attach stderr or stdout.
    data=(reply.stderr or b'')[:8192].lower()
    code=str(reply.returncode) if isinstance(reply.returncode,int) else 'unknown'
    classes=(('not_found',('no such container','no such image','no such object')),
             ('permission',('permission denied','access denied')),
             ('unsupported_option',('unknown flag','unknown shorthand flag','unknown option')),
             ('function',('function "split" not defined','function "json" not defined')),
             ('field',("can't evaluate field",'has no entry for key','nil pointer evaluating')),
             ('template',('template parsing','template execution','template:', 'error parsing template')),
             ('client_config',('error loading config file','invalid context')),
             ('unavailable',('cannot connect','connection refused','is the docker daemon running')))
    category=next((k for k,words in classes if any(x.encode() in data for x in words)), 'client')
    raise Hold('engine '+operation+' '+category+' exit='+code)


def engine(*args):
    check(ENGINE and all(isinstance(s,str) for s in args),'engine unavailable')
    check(args[0] in ('inspect','image','ps','network','create','start','stop','rename','update','exec'),
          'unknown action')
    if args[0]=='create':
        check('--name' in args and '--restart=no' in args, 'unfenced creation')
    if args[0]=='stop':
        # No escalated kill on timeout. Inspect both IDs before any retry.
        args=('stop','--time','-1',args[-1])
    reply=subprocess.run([ENGINE,*args],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE,timeout=70 if args[0] in ('stop','start') else 12,
                         env=dict(PATH='/usr/local/bin:/usr/bin:/bin',HOME='/nonexistent',LC_ALL='C'))
    if reply.returncode!=0:
        if args[0] in ('inspect','image'):
            response_error(args[0],reply)
        raise Hold('engine rejection')
    check(len(reply.stdout)<131072, 'response size')
    return reply.stdout.decode().strip()


HEALTH="import urllib.request; urllib.request.urlopen('http://127.0.0.1:18081/health', timeout=3).read()"


def health_cmd():
    return 'python -c "'+HEALTH+'"'


# Each group is one allowlisted projection. The Docker client receives a short
# format. No host configuration object, logs or complete Env field are dumped.
FIELD_SEP='#DSM05#'


def fields(kind,selector,group,formats):
    check(kind in ('container','image') and (b.valid_name(selector) or b.HEX.fullmatch(selector)
          or re.fullmatch('sha256:[0-9a-f]{64}',selector)),'unsafe service selector')
    # Docker copies literal text between actions. Avoid escape processing.
    # A delimiter inside a value fails the field count check. The final
    # marker preserves a last empty scalar even with CLI whitespace trimming.
    def project(fragments):
        template=FIELD_SEP.join(fragments+['END05'])
        if kind=='container':
            return engine('inspect','--type=container','--format',template,selector)
        return engine('image','inspect','--format',template,selector)
    try:
        answer=project(formats)
    except Hold as exc:
        # Some DSM clients expose typed Go CPU fields instead of JSON names.
        alternate=[v.replace('NanoCpus','NanoCPUs') for v in formats]
        if alternate==formats or not any(tag in str(exc) for tag in (' field ', ' template ')):
            raise Hold(group+': '+str(exc)) from None
        try:
            answer=project(alternate)
        except Hold as second:
            raise Hold(group+' cpu_alias: '+str(second)) from None
    values=answer.split(FIELD_SEP)
    check(len(values)==len(formats)+1 and values[-1]=='END05',group+' framing')
    return values[:-1]


def inspect(name):
    check(b.valid_name(name) or b.HEX.fullmatch(name),'unsafe service selector')
    # Keep one immutable ID across reads, and confirm the same PID and lifecycle
    # at the end. A rename, restart or swapped name invalidates the snapshot.
    header=['{{.Id}}','{{.Name}}','{{.Image}}','{{.State.Status}}',
            '{{.HostConfig.RestartPolicy.Name}}','{{.State.Pid}}','{{.RestartCount}}']
    first=fields('container',name,'identity',header)
    oid=first[0]
    check(b.HEX.fullmatch(oid) and (name==oid or first[1]=='/'+name),'service selector drift')
    network=fields('container',oid,'binds-network',[
        '{{.HostConfig.NetworkMode}}','{{.Config.WorkingDir}}','{{json .Mounts}}',
        '{{json .HostConfig.PortBindings}}','{{.Config.User}}','{{json .NetworkSettings.Networks}}'])
    program=fields('container',oid,'startup',[
        '{{.State.ExitCode}}:{{.State.OOMKilled}}',
        '{{with .State.Health}}{{.Status}}{{else}}none{{end}}',
        '{{json .Config.Entrypoint}}','{{json .Config.Cmd}}',
        '{{json .Config.Healthcheck}}','{{.Config.StopSignal}}'])
    keys=fields('container',oid,'environment-names',[
        '{{range .Config.Env}}{{index (split . "=") 0}},{{end}}'])[0]
    check(all(re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',k)
              for k in keys.rstrip(',').split(',') if k),'invalid environment metadata')
    profile=fields('container',oid,'privileges',[
        '{{.HostConfig.AutoRemove}}','{{.HostConfig.Privileged}}',
        '{{json .HostConfig.CapAdd}}','{{.HostConfig.PidMode}}','{{json .HostConfig.VolumesFrom}}'])
    limits=fields('container',oid,'limits',[
        '{{.HostConfig.Memory}}','{{.HostConfig.NanoCpus}}',
        '{{.HostConfig.ReadonlyRootfs}}','{{.HostConfig.LogConfig.Type}}'])
    devices=fields('container',oid,'devices-dns',[
        '{{json .HostConfig.Devices}}','{{json .HostConfig.Dns}}',
        '{{json .HostConfig.ExtraHosts}}','{{json .HostConfig.SecurityOpt}}'])
    check(first==fields('container',name,'identity-after',header),'container changed during inspection')
    x=first[:5]+network+[program[0]]+first[5:]+program[1:4]+[keys,program[4]]+profile+limits+devices+[program[5]]
    check(len(x)==33 and b.HEX.fullmatch(x[0]), 'engine schema')
    check(x[19:21]==['false','false'] and json.loads(x[21]) in (None,[]) and x[22]==''
          and json.loads(x[23]) in (None,[]) and x[24:27]==['0','0','false']
          and all(json.loads(x[k]) in (None,[]) for k in (28,29,30)), 'unsupported engine option')
    check(x[9] in ('','0','root','0:0','root:root') and x[27] in ('json-file','local','db'),
          'image user or logging')
    check(x[32] in ('','SIGTERM','15'), 'unknown termination')
    mounts={}
    for m in json.loads(x[7]):
        check(m['Type']=='bind' and m['Destination'] not in mounts and
              m.get('Propagation','rprivate')=='rprivate','unmodeled bind')
        mounts[m['Destination']]=(m['Source'],m['RW'])
    net=json.loads(x[10])
    if x[5]=='default' and set(net)=={'bridge'}:
        x[5]='bridge'
    check(len(net)==1 and x[5] in net and b.valid_name(x[5]) and x[5] not in ('host','none'),
          'network mode')
    nic=net[x[5]]
    check(not nic.get('IPAMConfig') and not nic.get('Links'),'static network')
    # Never persist arbitrary argv, health commands, addresses or environment values.
    defaults=fields('image',x[2],'image-role',[
        '{{json .Config.Entrypoint}}','{{json .Config.Cmd}}','{{json .Config.Healthcheck}}'])
    check(len(defaults)==3 and [json.loads(v) or [] for v in defaults[:2]]==[json.loads(v) or [] for v in x[15:17]], 'non-default image startup')
    health=json.loads(x[18])
    if defaults[2]!=x[18] or x[1].lstrip('/').startswith(SERVICES['admin']):
        check(x[1].lstrip('/').startswith(SERVICES['admin']) and health and
              health.get('Test') in (['CMD','python','-c',HEALTH],['CMD-SHELL',health_cmd()]) and
              health.get('Retries')==3 and
              [health.get(k) for k in ('Interval','Timeout','StartPeriod')]==[30000000000,5000000000,20000000000],
              'health contract')
    opts=json.loads(x[31]) or []
    check(all(v in ('no-new-privileges:true','no-new-privileges') for v in opts),'security profile')
    return dict(id=x[0],name=x[1].lstrip('/'),image=x[2],state=x[3],policy=x[4],network=x[5],
                workdir=x[6],mounts=mounts,ports=json.loads(x[8]) or {},user=x[9],
                aliases=nic.get('Aliases') or [],network_id=nic.get('NetworkID'),pid=int(x[12]),
                clean_exit=x[11] in ('0:false','143:false'),restarts=int(x[13]),health=x[14],
                env_names=sorted(set(x[17].rstrip(',').split(','))),security=opts,logger=x[27])


def physical(path, directory=True, label='input'):
    p=Path(path)
    check(p.is_absolute(),label+' relative')
    check(all(c not in str(p) for c in (',','\n','\r','\x00')),label+' bind spelling')
    try:
        mode=p.lstat().st_mode
        check(not stat.S_ISLNK(mode),label+' symlink')
        check(p.resolve(strict=True)==p,label+' parent alias')
    except OSError as err:
        raise Hold(label+' '+errno.errorcode.get(err.errno,'unavailable')) from None
    except RuntimeError:
        raise Hold(label+' alias loop') from None
    expected=stat.S_ISDIR if directory else stat.S_ISREG
    check(expected(mode),label+(' expected directory' if directory else ' expected file'))
    return p


def shared_checkout(role,row,prior):
    candidate=physical(row['mounts'][str(CODE)][0],label='checkout')
    if role!='executor':
        check(prior is not None,'executor checkout unavailable')
        check(candidate==prior,'legacy source mismatch')
    return candidate


def mapped(pid):
    return Path('/proc')/str(pid)/'root'


def probe_executor(pid):
    fs=mapped(pid)
    project=fs/'ssot'/APP
    for target in ('.env',APP+'/.env'):
        file=fs/'ssot'/target
        check(file.is_file() and not file.is_symlink() and file.stat().st_nlink==1,'private config')
    venv=project/'.venv'
    check((venv/'bin/activate').is_file() and (venv/'bin/python').is_symlink()
          and os.readlink(venv/'bin/python')=='python3'
          and os.readlink(venv/'bin/python3')=='/usr/bin/python3'
          and (fs/'usr/bin/python3.12').is_file()
          and (venv/'bin'/APP.split('/')[-1]).is_file(), 'virtual environment')
    for exe in ('usr/bin/git','usr/bin/bash','usr/sbin/sshd','usr/bin/flock'):
        check((fs/exe).is_file(),'missing executable')
    for pkg in ('paho/mqtt','psycopg','sqlalchemy','dotenv'):
        check((venv/'lib/python3.12/site-packages'/pkg).is_dir(),'dependency location')
    check(any((fs/home/'.vscode-server').is_dir() for home in ('home/dev',)), 'remote home')
    # Bounded passive observation. Never read credentials, process arguments or payloads.
    return True


def private_mounts(role,row):
    mounts=row['mounts']
    check(str(CODE) in mounts,'missing checkout')
    if role!='executor':
        check(set(mounts)=={str(CODE)}, 'unexpected service mapping')
        return
    check(HOME in mounts and '/etc/ssh/sshd_config' in mounts and '/etc/ssh/authorized_keys' in mounts
          and '/run/secrets/ha_root_ed25519' in mounts, 'private identity')
    check(any(k.endswith('_key') for k in mounts), 'missing SSH identity')
    for target,(src,_) in mounts.items():
        check(target in (str(CODE),HOME,'/run/secrets/ha_root_ed25519') or
              re.fullmatch('/etc/ssh/(sshd_config|authorized_keys|ssh_host_[a-z0-9]+_key(?:[.]pub)?)',target),
              'unapproved alias')
        if target!=str(CODE):
            if target==HOME:
                label='developer home'
            elif target.startswith('/run/secrets/'):
                label='private input'
            elif target.endswith('sshd_config'):
                label='SSH config'
            elif target==b.SSH_AUTH:
                directory,entry=b.authorization(src)
                mounted=mapped(row['pid'])/target.lstrip('/')
                check(os.path.samestat(directory.stat(),mounted.lstat()) and
                      os.path.samestat(entry.stat(),(mounted/entry.name).lstat()),
                      'SSH authorization mount drift')
                continue
            else:
                label='SSH public identity' if target.endswith('.pub') else 'SSH host identity'
            physical(src,target==HOME,label)


def rehearsal():
    for role,service in SERVICES.items():
        row=inspect(service)
        check(row['state']=='running' and row['policy']==('always' if role=='executor' else 'unless-stopped'),
              'role drift')
        private_mounts(role,row)
        if role=='executor':
            prior=physical(row['mounts'][str(CODE)][0])
            check(b.nonoverlap(prior,TREE) and b.nonoverlap(Path(row['mounts'][HOME][0]),TREE),'source alias')
            probe_executor(row['pid'])
            for item in ('.env',APP+'/.env'):
                physical(prior/item,False)
            for path in [p for dirs in b.STATE.values() for p in dirs]+[MARKET,TRACKED]:
                physical(prior/path)
            b.refs(prior,BASE)
            check((prior/'.git/HEAD').stat().st_nlink==1,'linked old HEAD')
        check(row['mounts'][str(CODE)][0]==str(prior),'checkout mismatch')
        check(row['health'] in ('healthy','none'),'service health')
        if role=='admin':
            check(row['health']=='healthy','admin health')
        if role==b.ROLES[2]:
            physical(ENVFILE,False)
        yield role,row


def public_contract(row):
    return {k:v for k,v in row.items() if k not in ('state','pid','policy','clean_exit','restarts','health','name','id','aliases')}


def report():
    """Only metadata and verdicts. No control file, Docker exec, state mutation or business call."""
    import pwd
    check(os.geteuid()==0,'host privilege')
    data={}
    print('DSM08.1 baseline',BASE[:8],'host_python',sys.version_info[:2])
    print('target', 'occupied' if os.path.lexists(TREE) else 'unused',
          'available_mib',shutil.disk_usage(TREE.parent).free//1048576)
    try:
        account=pwd.getpwnam('ssot-release')
        print('writer_available',account.pw_uid not in (0,1026))
    except KeyError:
        print('dedicated_account',False,'reserved_identity_available',writer()==61051)
    failed=False
    prior=None
    for role,service in SERVICES.items():
        try:
            print('profile',role,flush=True)
            row=inspect(service)
            data[role]=row
            print(role,'image_start=default','network='+('bridge' if row['network']=='bridge' else 'custom'),
                  'published',len(row['ports']),'health',row['health'],'prior_restarts',row['restarts'],
                  'environment_names',len(row['env_names']),'image_workdir',bool(row['workdir']))
            # Establish the common source independently of executor-only inputs.
            check(str(CODE) in row['mounts'],'missing checkout')
            prior=shared_checkout(role,row,prior)
            print(role,'checkout_source=PASS')
            private_mounts(role,row)
            if role=='executor':
                print('SSH authorization directory=PASS user_file=PASS mount=PASS')
            fs=mapped(row['pid'])
            if role=='executor':
                probe_executor(row['pid'])
                source=Path(row['mounts'][HOME][0])/GIT_SOURCE
                mode=prior.stat().st_mode
                check(source.parent==physical(source.parent) and b.nonoverlap(prior,source.parent),
                      'development alias')
                print('worker_Uid0',row['user'] in ('','0','0:0','root','root:root'),
                      'developer_can_traverse',bool(mode&0o001))
                for owner,paths in b.STATE.items():
                    for number,path in enumerate(paths,1):
                        physical(prior/path,label=owner+' runtime '+str(number))
                physical(prior/TRACKED,label='tracked market')
                acl=next((str(a) for a in map(Path,['/usr/syno/bin/synoacltool','/usr/syno/sbin/synoacltool'])
                          if a.is_file()),None)
                if acl:
                    def access(q):
                        v=subprocess.run([acl,'-get',str(q)],stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL,timeout=4)
                        return 'review' if v.returncode or b'allow:' in v.stdout.lower() else 'posix'
                    print('acl_candidate_parent',access(TREE.parent),'acl_config',access(prior/APP),
                          'acl_runtime',access(prior/b.STATE['executor'][0]))
                for ref in ('.env',APP+'/.env'):
                    obj=physical(prior/ref,False,'root config' if ref=='.env' else 'app config')
                    print('config_meta',len(Path(ref).parts),format(obj.stat().st_mode & 0o777,'04o'),
                          'readable_by_service',os.access(obj,os.R_OK))
                check(len(set((Path(v[0]).stat().st_dev,Path(v[0]).stat().st_ino) for v in row['mounts'].values()))==len(row['mounts']), 'duplicate source')
                print('venv_paths=PASS remote_home=PASS',
                      'source_ready',(source/'.git/HEAD').is_file(),
                      'dsm_acl_tool',bool(shutil.which('synoacltool')))
                dev_uid=(fs/'home/dev').stat().st_uid
                check(dev_uid not in (0,writer()),'shared development identity')
                print('distinct_writer_possible',True)
                for sub in b.STATE['executor']:
                    d=physical(prior/sub)
                    print('job_state',b.STATE['executor'].index(sub)+1,'legacy_mode',
                          format(stat.S_IMODE(d.stat().st_mode),'04o'))
            if role==b.ROLES[2]:
                physical(ENVFILE,False,'service config')
            if role=='admin':
                check(row['health']=='healthy','admin startup health')
            print(role,'input_metadata=PASS','network_assigned',bool(row['network_id']))
            check(row['state']=='running' and row['policy']==('always' if role=='executor' else 'unless-stopped'),
                  'service lifecycle drift')
            pin(role,row)
            print(role,'metadata_links',connections(row['pid']))
        except Hold as err:
            print(role,'HOLD',str(err),flush=True)
            failed=True
        except subprocess.TimeoutExpired:
            raise Hold('service metadata timeout')
        except Exception as err:
            if isinstance(err,TimeoutError):
                raise
            print(role,'HOLD',type(err).__name__,flush=True)
            failed=True
    check(not failed,'one or more service contracts incomplete')
    check(os.access(TREE.parent,os.X_OK) and not TREE.parent.stat().st_mode & 0o002,
          'unprotected parent')
    check(writer()!=Path(data['executor']['mounts'][HOME][0]).stat().st_uid,'shared release principal')
    physical(prior/MARKET)
    check(all(i<=month_now() for i in periods(prior)), 'unreviewed raw horizon')
    print('history_months',len(periods(prior)),'active_raw_mib',active_size(prior,month_now())//1048576)
    b.refs(prior,BASE)
    check(physical(prior/APP/'.venv').is_dir() and not (prior/'.git/index.lock').exists(), 'release input')
    print('old_pin_matches=yes')
    for role,row in data.items():
        check(row['state']=='running' and row['policy']==('always' if role=='executor' else 'unless-stopped'),
              'role drift')
        pin(role,row)
    summary=data['executor']
    home=Path(summary['mounts'][HOME][0])
    check(nonalias(prior,home) and b.nonoverlap(prior,TREE) and b.nonoverlap(home,TREE),'source overlap')
    print('admin_health=PASS port_contract=PASS',flush=True)
    print('idle_sample',quiet(summary,prior))
    print('passive_links_pg_mqtt_ha_or_tls_ssh',connections(summary['pid']))
    check(all(x['network_id'] for x in data.values()), 'missing network endpoint')
    print('passive_broker_links',connections(data[b.ROLES[2]]['pid'])[1])
    print('package_mode','new' if not os.path.lexists(TREE) else 'previously_staged')
    print('metadata_complete=yes live_application_acceptance=pending')
    check(not os.path.lexists(TREE),'target occupied')
    check(shutil.disk_usage(TREE.parent).free>=3072*1024**2,'space')
    c.anchor(TREE.parent,private=False)
    c.assert_area()
    c.audit_engine({})
    sample={'previous':str(prior),'roles':{'executor':{'base':public_contract(summary)}}}
    c.check_inputs(sample,metadata_only=True)
    print('reference_inventory=PASS bind_inventory=PASS')
    print('READ_ONLY_COMPLETE')


def month_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y/%m')


def periods(prev):
    """Preserve path and history. Only one live month is copied into protected state."""
    be=physical(prev/MARKET)
    result=[]
    for year in be.iterdir():
        check(re.fullmatch('20[0-9]{2}',year.name) and not year.is_symlink() and year.is_dir(),'archive structure')
        for month in year.iterdir():
            check(len(result)<160 and re.fullmatch('0[1-9]|1[0-2]',month.name)
                  and month.is_dir() and not month.is_symlink(), 'unexpected archive structure')
            result.append(year.name+'/'+month.name)
    check('2026/04' in result, 'tracked history')
    return sorted(result)


def bindings(plan,role):
    import recovery10 as rescue
    result={str(CODE):(str(CHECKOUT),False)}

    def bind(sub,source,rw=False):
        result[str(CODE/sub)]=(str(source),rw)

    for sub in ('.env',APP+'/.env',APP+'/.venv'):
        bind(sub,c.private(TREE,sub))
    if plan.get('cold_slot'):
        key=str(CODE/ev.VENV)
        check(result[key]==(str(c.private(TREE,ev.VENV)),False),'Python bind scope')
        result[key]=(str(rescue.RUNTIME),False)
    if role=='executor':
        for target,(src,_) in plan['roles'][role]['base']['mounts'].items():
            if target!=str(CODE):
                source=src if target==HOME else c.private(TREE,'identity'+target)
                result[target]=(str(source),target==HOME)
        for log in (b.STATE[role][1],b.STATE[role][3]):
            sub=str(Path(log).parent)
            bind(sub,TREE/'markers'/sub)
        bind(ARCHIVE,TREE/'history'/ARCHIVE)
        bind(MARKET,LIVE/MARKET,True)
        for part in plan['history']:
            sub=MARKET+'/'+part
            bind(sub,TREE/'history'/sub)
    if role=='admin':
        sub=b.STATE[b.ROLES[2]][0]
        bind(sub,LIVE/sub)
    for sub in b.STATE[role]:
        bind(sub,LIVE/sub,True)
    return result


def launch(plan,role):
    spec=plan['roles'][role]
    old=spec['base']
    args=['create','--name',spec['candidate'],'--restart=no','--network',old['network'],
          '--security-opt','no-new-privileges:true']
    if old.get('logger'):
        args.extend(['--log-driver',old['logger']])
    if old['workdir']:
        args.extend(['--workdir',old['workdir']])
    if old['network']!='bridge':
        for alias in spec['dns']:
            args.extend(['--network-alias',alias])
    for key,published in old['ports'].items():
        check(re.fullmatch('[0-9]{1,5}/tcp',key) and len(published)==1,'publish scope')
        binding=published[0]
        addr,port=binding['HostIp'],binding['HostPort']
        check(re.fullmatch('(?:[0-9]{1,3}[.]){3}[0-9]{1,3}|',addr) and port.isdecimal(),'port map')
        args.extend(['--publish',(addr+':' if addr else '')+port+':'+key])
    if role=='admin':
        args.extend(['--health-cmd',health_cmd(),'--health-interval','30s','--health-timeout','5s',
                     '--health-retries','3','--health-start-period','20s'])
    if role==b.ROLES[2]:
        args.extend(['--env-file',str(c.private(TREE,'engine.env'))])
    args.extend(['--env','GIT_OPTIONAL_LOCKS=0','--env','PYTHONDONTWRITEBYTECODE=1'])
    for dst,(src,write) in bindings(plan,role).items():
        b.absolute(src)
        mount='type=bind,src='+src+',dst='+dst+',bind-propagation=rprivate'
        args.extend(['--mount',mount if write else mount+',readonly'])
    # Use the exact local image ID. Never override Entrypoint, Cmd, health or user.
    return args+[old['image']]


def compare(plan,role,row,old):
    spec=plan['roles'][role]
    expected=dict(spec['base'])
    if not old:
        expected['env_names']=sorted(set(expected['env_names'])|{'PYTHONDONTWRITEBYTECODE','GIT_OPTIONAL_LOCKS'})
        expected['mounts']={k:list(v) for k,v in bindings(plan,role).items()}
        expected['security']=row['security']
        check(row['security'] and (row['state']!='running' or
              (row['network']=='bridge' or set(spec['dns'])<=set(row['aliases']))), 'privilege or DNS drift')
    actual=json.loads(json.dumps(public_contract(row)))
    expected=json.loads(json.dumps(expected))
    if row['state']!='running' and not actual['network_id']:
        actual['network_id']=expected['network_id']
    check(expected==actual,'effective service parity')


def nonalias(x,y):
    return b.nonoverlap(x,y) and not x.samefile(y)


def writer():
    import pwd
    try:
        uid=pwd.getpwnam('ssot-release').pw_uid
    except KeyError:
        uid=61051
        try:
            pwd.getpwuid(uid)
        except KeyError:
            return uid
        raise Hold('reserved writer UID already in use')
    check(uid>=1024 and uid!=1026 and sum(u.pw_uid==uid for u in pwd.getpwall())==1,'exclusive account')
    return uid


def mounts_ready(plan,role):
    root=physical(CHECKOUT)
    b.refs(root,BASE)
    check(root.stat().st_uid==plan['writer_uid']==writer() and root.parent.stat().st_uid==writer()
          and not root.parent.stat().st_mode & 0o077,'release ownership')
    for leaf in ('.git','.git/refs','.git/objects',APP+'/src',APP+'/scripts'):
        node=physical(root/leaf)
        check(node.stat().st_uid==writer() and not node.stat().st_mode & 0o022,'writer drift')
    for key in ('objects/info/alternates','objects/info/http-alternates','commondir','worktrees','index.lock'):
        check(not os.path.lexists(root/'.git'/key),'shared release metadata')
    prev=physical(plan['previous'])
    for dest,(src,rw) in bindings(plan,role).items():
        source=Path(src)
        if dest==b.SSH_AUTH:
            check(not rw,'writable SSH authorization')
            check(source==c.private(TREE,'identity'+b.SSH_AUTH),'legacy authorization reuse')
            c.verify_owner_mount(source,ev.GITHUB)
        check(source.resolve(strict=True)==source and not source.is_symlink(), 'changed bind source')
        check(not any(source.samefile(root/q) for q in ('.git','.git/objects','.git/refs',APP+'/src',APP+'/scripts')),
              'Git or code alias')
        if dest.startswith('/ssot/'):
            placeholder=root/dest[len('/ssot/'):]
            check(placeholder.resolve(strict=True)==placeholder and placeholder.is_dir()==source.is_dir(),
                  'missing bind placeholder')
        if rw and role=='executor' and dest!=HOME:
            check(source.stat().st_uid==0 and source.stat().st_mode & 0o077==0,'task directory access')
    if role=='executor':
        check(plan['month']==month_now() and
              [s for s in periods(prev) if s<plan['month']]==plan['history'],'calendar changed')


def pin(role,row):
    check(row['state']=='running' and role in b.ROLES,'unapproved service')
    check((role in ('executor','admin') and bool(row['ports'])) or
          (role==b.ROLES[2] and not row['ports']), 'unexpected exposure')
    check(row['mounts'][b.ROOT][1] and row['network'] not in ('host','none'), 'legacy bind parity')
    check(row['name']==SERVICES[role] and row['health'] in ('none','healthy') and
          row['state']=='running' and row['network_id'], 'unstable source')
    check(row['ports'].keys()==({'22/tcp'} if role=='executor' else {'18081/tcp'} if role=='admin' else set()),
          'unmodeled port')
    for port,targets in row['ports'].items():
        check(len(targets)==1 and targets[0]['HostPort'].isdecimal() and
              0<int(targets[0]['HostPort'])<65536,'ambiguous published port')
    suffix='-r06-'+row['id'][:10]
    return dict(old=row['id'], name=row['name'],restart=row['policy'],image=row['image'],
                saved=row['name']+'-kept'+suffix,candidate=row['name']+'-stage'+suffix,
                dns=sorted({a for a in row['aliases'] if b.valid_name(a)
                            and not row['id'].startswith(a) and not a.startswith('sha256:')}),
                base=public_contract(row))


def plan_now():
    rows=dict(rehearsal())
    prior=physical(rows['executor']['mounts'][str(CODE)][0])
    check(nonalias(prior,physical(rows['executor']['mounts'][HOME][0])) and
          b.nonoverlap(prior,TREE) and b.nonoverlap(physical(rows['executor']['mounts'][HOME][0]),TREE),
          'host release overlap')
    now=month_now()
    history=periods(prior)
    check(all(k<=now for k in history) and now>'2026/04','unexpected archive horizon')
    check(writer() != Path(rows['executor']['mounts'][HOME][0]).stat().st_uid,'shared release principal')
    return dict(version=c.VERSION,sha=BASE,previous=str(prior),release=str(CHECKOUT),writer_uid=writer(),
                month=now,history=[k for k in history if k<now],dormant={},
                roles={role:pin(role,row) for role,row in rows.items()})

def month_ready(plan):
    check(plan['month']==month_now(),'month rollover')


def active_size(prior,month):
    check(re.fullmatch('20[0-9]{2}/(?:0[1-9]|1[0-2])',month),'UTC archive partition')
    # Bound to the current month. Historical inputs have distinct sealed mounts.
    current=prior/MARKET/month
    if not os.path.lexists(current):
        return 0
    physical(current)
    size=0
    for i,f in enumerate(current.iterdir()):
        info=f.lstat()
        check(i<1500 and stat.S_ISREG(info.st_mode) and info.st_nlink==1 and
              f.suffix in ('.xml','.json','.gz'), 'unmodeled monthly input')
        size+=info.st_size
        check(size<=24*1024*1024,'monthly handoff exceeds cap')
    return size


def connections(pid):
    # Count established connections in the existing network namespace; no addresses in output.
    counts=[0,0,0,0]
    for proto in ('tcp','tcp6'):
        path=Path('/proc')/str(pid)/'net'/proto
        if not path.is_file():
            continue
        with path.open() as stream:
            for i,line in enumerate(stream):
                if i>=256:
                    break
                cells=line.split()
                if len(cells)<4 or cells[3]!='01':
                    continue
                port=int(cells[2].rsplit(':',1)[-1],16)
                for k,values in enumerate(((5432,), (1883,8883),(8123,443),(22,))):
                    counts[k]+=int(port in values)
    return counts


def process_sample(pid):
    # Read only comm in the running executor's own procfs. DSM may reject
    # docker top with ps flags. Never fall back to unfiltered process arguments.
    proc=mapped(pid)/'proc'
    namespace=Path('/proc')/str(pid)/'ns/pid'
    try:
        identity=namespace.stat()
        check(not os.path.samestat(identity,Path('/proc/self/ns/pid').stat()),
              'shared host PID namespace')
        check(os.path.samestat(identity,(proc/'1/ns/pid').stat()),'executor proc scope')
        seen_init=False
        busy=False
        for number,node in enumerate(proc.iterdir()):
            check(number<1024,'process metadata limit')
            if not node.name.isdecimal():
                continue
            seen_init |= node.name=='1'
            with (node/'comm').open('rb') as stream:
                raw=stream.read(32)
            check(1<len(raw)<32 and raw.endswith(b'\n') and raw.count(b'\n')==1,
                  'process name framing')
            if raw.strip().startswith((b'python',b'bash',b'git',b'flock',b'sh',b'run_')):
                busy=True
        check(seen_init and os.path.samestat(identity,namespace.stat()) and
              os.path.samestat(identity,(proc/'1/ns/pid').stat()),'executor process drift')
        return not busy
    except OSError as err:
        raise Hold('process metadata '+errno.errorcode.get(err.errno,'unavailable')) from None


def quiet(service,prior):
    # A quiet sample is instantaneous. No lock is acquired and no task is invoked.
    fs=mapped(service['pid'])
    if os.path.lexists(prior/b.STATE['executor'][2]/'cycle.lock'):
        return False
    for lock in LOCKS:
        f=fs/lock.lstrip('/')
        if not f.exists():
            continue
        meta=f.stat()
        key='%02x:%02x:%d'%(os.major(meta.st_dev),os.minor(meta.st_dev),meta.st_ino)
        with open('/proc/locks') as rows:
            for i,line in enumerate(rows):
                if i>2048 or key in line.split():
                    return False
    return process_sample(service['pid'])


def save(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:
        f.write(json.dumps(data,sort_keys=True,separators=(',',':')).encode())
        f.flush()
        os.fsync(f.fileno())
    fd=os.open(path.parent,os.O_DIRECTORY|os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def backup(plan):
    """Only material that will change. Old services and all original binds stay in place."""
    check(physical(TREE.parent)==TREE.parent and not TREE.parent.stat().st_mode & 0o002,
          'unprotected public parent')
    check(not os.path.lexists(TREE) and TREE.parent.resolve()==TREE.parent,'new release area required')
    check(shutil.disk_usage(TREE.parent).free>=3072*1024**2,'space')
    TREE.mkdir(mode=0o700)
    CONTROL.mkdir(mode=0o700)
    save(LEDGER,plan)
    check(TREE.stat().st_uid==0 and not TREE.stat().st_mode & 0o077,'recovery confidentiality')
    check(load_plan()==plan,'recovery readback')
    for role,svc in plan['roles'].items():
        old=inspect(svc['old'])
        b.identity(old,svc['name'],svc['old'],['running'],[svc['restart']])
        compare(plan,role,old,True)
        check(old['mounts'][str(CODE)]==[plan['previous'],True] or
              tuple(old['mounts'][str(CODE)])==(plan['previous'],True),'fallback checkout')
    save(CONTROL/'verified.json',dict(sha=BASE,digest=seal(LEDGER),images=3))


def seal(file):
    b.private_file(file)
    return hashlib.sha256(file.read_bytes()).hexdigest()


def load_plan():
    data=json.loads(LEDGER.read_text())
    check(data['version']==c.VERSION and data['sha']==BASE and data['release']==str(CHECKOUT) and set(data['roles'])==set(b.ROLES),'record drift')
    return data


def prepare(index):
    check(len(index)==2351 and seed.PIN==BASE,'kit incomplete')
    plan=plan_now()
    source=physical(Path(plan['roles']['executor']['base']['mounts'][HOME][0])/GIT_SOURCE)
    check(b.nonoverlap(source,TREE) and b.nonoverlap(source,physical(plan['previous'])),
          'seed alias')
    c.anchor(TREE.parent,private=False)
    c.assert_area()
    c.audit_engine(plan)
    c.check_inputs(plan)
    backup(plan)
    c.anchor(TREE)
    principal=plan['writer_uid']
    WRITER_HOME.mkdir(mode=0o700)
    code=CHECKOUT
    # Owner-only bounded transfer. A new NAS principal does not require access
    # to the developer home. Only the fresh release gets the dedicated UID.
    seed.materialize(source,code,index)
    # Placeholders contain no private content. Private copies stay outside Git.
    for path in list(b.STATE['executor'])+b.STATE['admin']+b.STATE[b.ROLES[2]]+[ARCHIVE,MARKET]:
        (code/path).mkdir(mode=0o755,parents=True,exist_ok=True)
    for previous_month in plan['history']:
        (code/MARKET/previous_month).mkdir(mode=0o755,parents=True,exist_ok=True)
    for sub in ('.env',APP+'/.env'):
        (code/sub).touch(mode=0o600,exist_ok=False)
    check((code/APP/'.venv/bin/activate').is_file(), 'activation')
    # Only this newly created tree. Never follow virtual environment symlinks.
    for folder,dirs,files in os.walk(code,topdown=False,followlinks=False):
        for leaf in files+dirs:
            fp=Path(folder)/leaf
            check(fp.is_symlink() or fp.is_dir() or fp.stat().st_nlink==1,'release link')
            os.chown(fp,principal,-1,follow_symlinks=False)
        os.chown(folder,principal,-1)
    b.refs(code,BASE)
    os.chown(WRITER_HOME,principal,-1)
    LIVE.mkdir(mode=0o700)
    for sub in [path for paths in b.STATE.values() for path in paths]+[MARKET]:
        (LIVE/sub).mkdir(mode=0o700,parents=True)
        check(not (LIVE/sub).stat().st_mode & 0o077,'DSM inheritance')
    for previous_month in plan['history']:
        (LIVE/MARKET/previous_month).mkdir(mode=0o700,parents=True)
    c.provision(plan)
    for role in b.ROLES:
        mounts_ready(plan,role)
    save(CONTROL/'prepared.json',dict(sha=BASE,digest=seal(LEDGER)))
    print('PREPARED_FILES_ONLY')


def protected_call(plan,role,phase,*args):
    spec=plan['roles'][role]
    # Check each state transition in the same private lock. The old and new IDs are immutable.
    if args[0]=='create':
        c.verify(plan)
        check(tuple(launch(plan,role))==args,'changed create arguments')
        check(phase=='prepare' and args[-1]==spec['image'],'creation scope')
        check(args[-1]==spec['image'],'local image pin')
        check(args[-1]==spec['image'] and args[1:3]==('--name',spec['candidate']),
              'creation identity')
    elif args[0] in ('rename','stop','start','update'):
        check(phase=='switch','forward lifecycle only')
        if role=='executor' and args[0]=='update' and args[1]=='--restart=no':
            current=inspect(args[-1])
            check(quiet(current,Path(plan['previous'])),'active task')
        if role=='executor' and args[0]=='stop':
            check(quiet(inspect(args[-1]),Path(plan['previous'])),'writer at stop')
        if args[0]=='start' and role=='executor' and phase=='switch':
            check(month_now()==plan['month'],'UTC turnover before candidate start')
        if args[0]=='start':
            check(args[-1]==pinned_id(role) and args[-1]!=spec['old'],'candidate start only')
            other=spec['old']
            if args[-1]!=spec['old']:
                compare(plan,role,inspect(args[-1]),False)
            check(inspect(other)['state'] in ('created','exited') and inspect(other)['policy']=='no',
                  'second writer not fenced')
    else:
        raise Hold('unknown engine transition')
    if args[0]=='start':
        if phase=='switch':
            check(args[-1]==pinned_id(role) and args[-1]!=spec['old'],'unrecognized new writer')
            c.migrate(plan,role)
            c.verify(plan)
            c.confirm_transfer(plan,role)
        else:
            raise Hold('legacy restart forbidden')
    return engine(*args)


def pinned_id(role):
    receipt=CONTROL/(role+'.json')
    b.private_file(receipt)
    oid=json.loads(receipt.read_text())['id']
    check(b.HEX.fullmatch(oid),'invalid candidate receipt')
    return oid


def ready(plan,role,cid):
    svc=plan['roles'][role]
    row=inspect(cid)
    b.identity(row,svc['name'],cid,['running'],[svc['restart']])
    compare(plan,role,row,False)
    b.identity(inspect(svc['old']),svc['saved'],svc['old'],['exited'],['no'])
    check(row['health'] in ('none','healthy') and row['restarts']==0,'unstable candidate')
    flags=b.effective(cid,run=engine)
    check(flags=={dest:rw for dest,(_,rw) in bindings(plan,role).items()},'effective mount drift')
    if role=='executor':
        b.guard_probe(cid,BASE,archive=str(CODE/ARCHIVE),run=engine)
        engine('exec',cid,'/usr/bin/env','bash','-ec',
               'test -x /usr/sbin/sshd && test -w /tmp && cd /ssot/'+APP+
               ' && .venv/bin/python -IB -c "import psycopg, sqlalchemy, dotenv, paho.mqtt.client"')
    print(role,'RUNTIME_OK passive_links',connections(row['pid']))


def perform(plan,phase,role):
    import recovery10 as rescue
    spec=plan['roles'][role]
    prior=Path(plan['previous'])
    check(not plan.get('cold_slot'),'untrusted recovery profile')
    if phase in rescue.ACTIONS:
        return rescue.dispatch(plan,role,phase)
    check(phase in ('prepare','verify','validate','switch'),'legacy reactivation disabled')
    other_id=None if phase=='prepare' else pinned_id(role)
    c.verify(plan)
    if phase=='validate':
        ready(plan,role,other_id)
        return
    if phase=='switch':
        month_ready(plan)
        # Require a separate, sealed recovery writer before the first stop.
        rescue.armed(plan)
        ev.check_markers(plan,ev.private_receipt().get("retained"))
        c.same_flags(plan)
        if role=='executor':
            check(all(inspect(plan['roles'][r]['name'])['id']==pinned_id(r)
                      for r in b.ROLES[1:]),'executor last')
        if role=='admin':
            check((CONTROL/(b.ROLES[2]+'.transfer.json')).is_file(),'state publisher first')
        check(not any((CONTROL/(k+'.returned')).exists() for k in b.ROLES),'window already reversed')
        for who in b.ROLES:
            pinned_id(who)
            if who!=role:
                peer=plan['roles'][who]
                row=inspect(peer['name'])
                check(row['state']=='running' and row['policy']==peer['restart']
                      and row['health'] in ('healthy','none'), 'peer drift')
                if row['id']==peer['old']:
                    compare(plan,who,row,True)
                else:
                    check(row['id']==pinned_id(who),'peer ID')
                    ready(plan,who,row['id'])
        if role=='executor' and inspect(spec['old'])['state']=='running':
            current=inspect(spec['old'])
            check(quiet(current,prior),'executor in use')
            # Re-read identity after the first sample. Never infer quiescence from stale metadata.
            c.verify(plan)
            next_row=inspect(spec['old'])
            check(next_row['id']==current['id'] and next_row['pid']==current['pid']
                  and next_row['state']=='running','executor changed while waiting')
            check(quiet(next_row,prior),'writer started')
    outcome=b.handoff(plan,role,phase,other_id,
                      lambda *args:protected_call(plan,role,phase,*args),
                      inspect,mounts_ready,compare,launch)
    if phase=='prepare':
        save(CONTROL/(role+'.json'),dict(id=outcome,sha=BASE))
        outcome='CANDIDATE_STOPPED'
    print(role,outcome)


def gating(plan):
    check(physical(TREE)==TREE and physical(CONTROL)==CONTROL and
          not TREE.stat().st_mode & 0o077 and not CONTROL.stat().st_mode & 0o077
          and TREE.stat().st_uid==CONTROL.stat().st_uid==0,'control ownership')
    for leaf in ('verified.json','prepared.json'):
        rec=CONTROL/leaf
        b.private_file(rec)
        item=json.loads(rec.read_text())
        check(item['sha']==BASE and item['digest']==seal(LEDGER),'recovery proof mismatch')
    check(plan['sha']==BASE,'release mismatch')


def gate_status(plan):
    import recovery10 as rescue
    for role,svc in plan['roles'].items():
        old=inspect(svc['old'])
        compare(plan,role,old,True)
        print(role,'old',old['state'],old['policy'],'original_name',old['name']==svc['name'])
        if (CONTROL/(role+'.json')).exists():
            active=inspect(pinned_id(role))
            print(role,'replacement',active['state'],active['policy'],active['health'],
                  'primary_name',active['name']==svc['name'],'restarts',active['restarts'])
            check(not (active['state']==old['state']=='running'),'simultaneous consumers')
            if rescue.path(role).exists():
                standby=rescue.row(plan,role,'standby')
                check(sum(x['state']=='running' for x in (old,active,standby))<=1,'multiple service owners')
                print(role,'recovery',standby['state'],standby['policy'],standby['health'])


def authorize(action,role,permission):
    check(action in ('probe','status','validate','check-recovery') or permission==
          (action if not role else action+'-'+role),'separate owner approval required')


RELEASE_INPUTS={}


def dispatch(argv,index):
    import recovery10 as rescue
    global RELEASE_INPUTS
    RELEASE_INPUTS=index
    if len(argv)==2 and argv[0]=='recovery-proof':
        rescue.reference(Path(argv[1]))
        return
    if argv in (['evidence'],['diagnose']):
        check(sys.version_info>=(3,8) and ENGINE and os.path.exists('/proc/self/status'),'read-only DSM interpreter or engine')
        action=ev.diagnose if argv==["diagnose"] else ev.evidence
        action(index,ev.GITHUB)
        return
    if argv==['validate-receipt']:
        # No approval prompt or lifecycle call. This is the interrupted DSM10.2 readback only.
        check(os.geteuid()==0 and sys.version_info>=(3,8) and ENGINE,'DSM owner and engine required')
        folder,_=ev.locations()
        path=folder/ev.CERTIFICATE
        check(not os.path.lexists(TREE) and not os.path.lexists(folder/'release07.json'),
              'occupied handoff or legacy receipt')
        check(ev.APPROVED=='DSM10.2' and ev.CERTIFICATE=='release12.json','receipt scope')
        proof=ev.private_receipt()
        before=seal(path)
        check(ev.GITHUB.get('workstation')=='SECOND','owner scope absent')
        c.audit_engine({})
        plan,row=ev.read_plan()
        ev.abi_probe(row)
        check(c.check_inputs(plan)==proof['files'],'receipt scope changed')
        again=inspect(row['id'])
        check(all(again[k]==row[k] for k in ('id','pid','mounts','state')),'owner review service drift')
        check(not os.path.lexists(TREE) and not os.path.lexists(folder/'release07.json') and
              ev.private_receipt()==proof and seal(path)==before,'receipt or release scope changed')
        print('DSM10.3 OWNER_RECEIPT=UNCHANGED INPUTS=PASS SERVICES=PASS NEXT=CONTROL_REVIEW RELEASE_HOLD')
        return
    if argv==['certify','--approve','certify']:
        ev.certify(index,ev.GITHUB)
        return
    if argv and argv[0] in ('wheelhouse','rebuild'):
        ev.offline(argv,index)
        return
    if len(argv)==2 and argv[0]=='reference':
        check(os.geteuid()!=0 and not os.path.lexists(TREE.parent) and not os.path.lexists(CODE),
              'independent prior only')
        # Only on an independent, offline trusted reference. No service access.
        os.umask(0o077)
        path=Path(argv[1])
        check(path.is_absolute() and path.resolve(strict=True)==path,'reference location')
        save(path/'approved.json',dict(version=c.VERSION,baseline=BASE,files=c.reference(path)))
        print('PRIVATE_REFERENCE_ONLY')
        return
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['probe','stage','status','prepare','verify','switch','validate',*rescue.ACTIONS])
    parser.add_argument('role',choices=b.ROLES,nargs='?')
    parser.add_argument('--approve')
    args=parser.parse_args(argv)
    check(os.geteuid()==0,'DSM owner only')
    check((args.action in ('probe','stage','status'))==(args.role is None),'role scope')
    authorize(args.action,args.role,args.approve)
    if args.action=='probe':
        check(sys.version_info>=(3,8),'DSM Python 3.8+')
        check(ENGINE and os.path.exists('/proc/self/status'),'engine path or proc')
        report()
        return
    os.umask(0o077)
    c.anchor(TREE.parent,private=False)
    if args.action!='stage':
        c.anchor(TREE)
        c.anchor(CONTROL)
    directory=physical(TREE.parent if args.action=='stage' else CONTROL)
    fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if args.action=='stage':
            prepare(index)
            return
        b.private_file(LEDGER)
        plan=load_plan()
        gating(plan)
        if args.action=='status':
            gate_status(plan)
            return
        perform(plan,args.action,args.role)
    finally:
        os.close(fd)


def main(argv,index):
    def timeout(*_):
        raise Hold('time budget')
    signal.signal(signal.SIGALRM,timeout)
    signal.alarm(120 if argv in (['evidence'],['diagnose']) else 1200 if argv[:1] in (['certify'],['validate-receipt']) else 60 if argv==['probe'] else 300)
    try:
        dispatch(argv,index)
        return 0
    except Hold as exc:
        # Only constant reasons from this kit. No exception detail from external processes.
        print('HOLD',str(exc),file=sys.stderr)
    except OSError as exc:
        print('HOLD: host metadata or tool unavailable',errno.errorcode.get(exc.errno,'unknown'),file=sys.stderr)
    except Exception as exc:
        print('HOLD',type(exc).__name__,file=sys.stderr)
    finally:
        signal.alarm(0)
    return 2
