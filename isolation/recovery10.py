"""Cold replacement of a fenced writer. No legacy interpreter, container start or data rewind."""
import json
import os
from pathlib import Path

import boundary as b
import custody as c
import evidence as ev
import synology as m

check=b.check
ROOT=m.TREE/'recovery'
RUNTIME=ROOT/ev.VENV
ORDER=tuple(b.ROLES)
ACTIONS=('reserve','fence','recover','recover-current','activate-recovery','check-recovery')


def reference(folder):
    """Read back a private offline runtime. No production imports, service or approval writes."""
    import runtime07 as rt
    import stat
    import sys
    import platform
    check(os.geteuid()!=0 and not os.path.lexists(m.TREE.parent) and
          not os.path.lexists(m.CODE) and not os.path.exists('/var/run/docker.sock'),
          'independent host only')
    check(sys.version_info[:2]==(3,12) and platform.machine()=='x86_64' and
          sys.platform=='linux' and sys.flags.isolated and sys.flags.no_site and
          sys.flags.dont_write_bytecode,'isolated CP312 only')
    check(folder.is_absolute() and folder.resolve(strict=True)==folder and folder.is_dir() and
          set(x.name for x in folder.iterdir())=={'python','runtime.json'},'offline proof layout')
    meta=folder.lstat()
    check(meta.st_uid==os.geteuid() and stat.S_IMODE(meta.st_mode)==0o700,'offline owner')
    record=folder/'runtime.json'
    b.private_file(record)
    doc=json.loads(ev.bounded(record,4096),object_pairs_hook=b.unique)
    check(doc['baseline']==m.BASE and doc['version'] in ('DSM08.1',ev.PROTOCOL) and
          doc['recipe']==rt.recipe_id(),'runtime scope changed')
    expected=ev.require_reference(doc['runtime'])
    root=folder/'python'
    c.validate_python(root)
    check(c.snapshot(root,purpose='venv')==expected,'build changed in transport')
    print('RECOVERY_SOURCE=PASS CP312 LOCK=22 CUSTODY=LOCAL_ONLY RELEASE_HOLD')


def independent():
    doc=ev.private_receipt()
    check(doc['provenance'][ev.VENV]=='independent-build','clean Python build required')
    proof=ev.runtime_receipt()
    check(proof==doc['files'][ev.VENV],'runtime approval drift')
    return proof


def provision():
    source=ev.protected_python()
    proof=independent()
    ROOT.mkdir(mode=0o700)
    c.anchor(ROOT)
    c.verified_copy(source,RUNTIME,'venv',proof)
    c.validate_python(RUNTIME)


def profile(plan,role):
    # Reuse the image, original network, approved configuration and all writer paths.
    # Only the stopped name and one immutable runtime source may differ.
    spec=plan['roles'][role]
    name=spec['name']+'-rescue-'+spec['old'][:10]
    check(b.valid_name(name) and name not in (spec['name'],spec['candidate'],spec['saved']),
          'recovery identity')
    return dict(plan,roles=dict(plan['roles'],**{role:dict(spec,candidate=name)}),cold_slot=True)


def path(role):
    return m.CONTROL/(role+'.rescue.json')


def reserved(plan,role):
    receipt=path(role)
    b.private_file(receipt)
    c.no_acl(receipt)
    doc=json.loads(ev.bounded(receipt,4096),object_pairs_hook=b.unique)
    check(doc['sha']==m.BASE and doc['ledger']==m.seal(m.LEDGER) and
          doc['role']==role and doc['image']==plan['roles'][role]['image'] and
          b.HEX.fullmatch(doc['id']),'cold receipt changed')
    return doc['id']


def verify_runtime(plan):
    check(not plan.get('cold_slot') and plan['sha']==m.BASE,'unexpected recovery scope')
    c.verify(plan)
    m.month_ready(plan)
    proof=independent()
    primary=c.private(m.TREE,ev.VENV)
    check(b.nonoverlap(primary,RUNTIME) and not primary.samefile(RUNTIME),'shared Python tree')
    for folder in (primary,RUNTIME):
        c.validate_python(folder)
        check(c.snapshot(folder,purpose='venv')==proof,'runtime readback drift')
    ev.check_markers(plan,ev.private_receipt().get('retained'))
    c.same_flags(plan)


def row(plan,role,slot):
    item=plan['roles'][role]
    oid={'legacy':lambda:item['old'],'active':lambda:m.pinned_id(role),
         'standby':lambda:reserved(plan,role)}[slot]()
    result=m.inspect(oid)
    check(result['id']==oid and result['image']==item['image'],'container or image changed')
    m.compare(profile(plan,role) if slot=='standby' else plan,role,result,slot=='legacy')
    return result


def cold(plan,role):
    spare=row(plan,role,'standby')
    b.identity(spare,profile(plan,role)['roles'][role]['candidate'],spare['id'],['created'],['no'])
    check(spare['restarts']==0,'spare was active')
    return spare


def reserve(plan,role):
    check(not os.path.lexists(m.CONTROL/'recovery.started'),'window closed')
    check(not os.path.lexists(path(role)),'recovery slot occupied')
    verify_runtime(plan)
    svc=plan['roles'][role]
    current=row(plan,role,'legacy')
    b.identity(current,svc['name'],svc['old'],['running'],[svc['restart']])
    staged=row(plan,role,'active')
    b.identity(staged,svc['candidate'],staged['id'],['created'],['no'])
    alternate=profile(plan,role)
    m.mounts_ready(alternate,role)
    args=m.launch(alternate,role)
    check(args[-1]==svc['image'] and args[1:4]==['--name',alternate['roles'][role]['candidate'],
          '--restart=no'],'unapproved standby creation')
    oid=m.engine('create','--pull=never',*args[1:])
    check(b.HEX.fullmatch(oid) and oid not in (svc['old'],staged['id']),'cold identity')
    m.save(path(role),dict(id=oid,role=role,sha=m.BASE,ledger=m.seal(m.LEDGER),image=svc['image']))
    cold(plan,role)
    c.verify(plan)
    print(role,'RESERVE_STOPPED')


def exclusive(plan):
    ids=set(plan['dormant'].values())
    for role,svc in plan['roles'].items():
        for oid in (svc['old'],m.pinned_id(role),reserved(plan,role)):
            check(b.HEX.fullmatch(oid) and oid not in ids,'writer ID collision')
            ids.add(oid)


def armed(plan):
    check(not os.path.lexists(m.CONTROL/'recovery.started'),'forward window closed')
    verify_runtime(plan)
    exclusive(plan)
    for role in b.ROLES:
        cold(plan,role)
        m.mounts_ready(profile(plan,role),role)


def stopped(item,name):
    b.identity(item,name,item['id'],['exited'],['no'])
    check(item['clean_exit'],'unclean writer exit')


def returned(plan,role):
    svc=plan['roles'][role]
    stopped(row(plan,role,'legacy'),svc['saved'])
    inactive(row(plan,role,'active'),svc['candidate'])
    spare=row(plan,role,'standby')
    b.identity(spare,svc['name'],spare['id'],['running'],[svc['restart']])
    b.private_file(m.CONTROL/(role+'.returned'))
    m.ready(profile(plan,role),role,spare['id'])


def peers(plan,role):
    for other in ORDER:
        if other==role:
            continue
        svc=plan['roles'][other]
        original=row(plan,other,'legacy')
        active=row(plan,other,'active')
        if original['state']=='running':
            b.identity(original,svc['name'],svc['old'],['running'],[svc['restart']])
            b.identity(active,svc['candidate'],active['id'],['created'],['no'])
            cold(plan,other)
        elif ORDER.index(other)<ORDER.index(role):
            returned(plan,other)
        else:
            cold(plan,other)
            m.ready(plan,other,active['id'])


def inactive(item,name):
    if item['state']=='created':
        b.identity(item,name,item['id'],['created'],['no'])
        check(item['restarts']==0,'unused writer lifecycle drift')
        return
    stopped(item,name)


def fenced(plan,role):
    spec=plan['roles'][role]
    stopped(row(plan,role,'legacy'),spec['saved'])
    current=row(plan,role,'active')
    inactive(current,spec['name'])
    standby=cold(plan,role)
    return current['id'],standby['id']


def fence(plan,role):
    spec=plan['roles'][role]
    stopped(row(plan,role,'legacy'),spec['saved'])
    cold(plan,role)
    current=row(plan,role,'active')
    uid=current['id']
    b.identity(current,spec['name'],uid,['running','exited','created'],[spec['restart'],'no'])
    b.private_file(m.CONTROL/(role+'.transfer.json'))
    if current['state']=='running' and role=='executor':
        check(m.quiet(current,m.LIVE),'active executor')
    if not os.path.lexists(m.CONTROL/'recovery.started'):
        m.save(m.CONTROL/'recovery.started',dict(sha=m.BASE))
    if current['policy']!='no':
        m.engine('update','--restart=no',uid)
    current=row(plan,role,'active')
    b.identity(current,spec['name'],uid,['running','exited','created'],['no'])
    if current['state']=='running':
        if role=='executor':
            check(m.quiet(current,m.LIVE),'writer started')
        m.engine('stop','--time','-1',uid)
    fenced(plan,role)
    frozen=m.CONTROL/(role+'.frozen.json')
    if not os.path.lexists(frozen):
        m.save(frozen,frozen_state(plan,role))
    b.private_file(frozen)
    check(json.loads(ev.bounded(frozen,8192),object_pairs_hook=b.unique)==frozen_state(plan,role),
          'frozen scope drift')
    fenced(plan,role)
    print(role,'FENCED_REVIEW_LIVE_STATE')


def frozen_state(plan,role):
    # Bind a private review request to the current LIVE tree, not legacy samples.
    spec=plan['roles'][role]
    receipt=m.CONTROL/(role+'.transfer.json')
    b.private_file(receipt)
    record=json.loads(ev.bounded(receipt,8192),object_pairs_hook=b.unique)
    check(record['version']==c.VERSION,'transfer version')
    keys={k for k in b.STATE[role] if not k.endswith('/logs')}
    if role=='executor' and 'market' in record['hashes']:
        keys.add('market')
    check(set(record['hashes'])==keys and all(b.HEX.fullmatch(v) for v in record['hashes'].values()),
          'transfer scope')
    values={}
    for key in sorted(keys):
        sub=m.MARKET+'/'+plan['month'] if key=='market' else key
        values[key]=c.snapshot(m.LIVE/sub,purpose='input' if key=='market' else 'state',
                               budget=32*1024**2)
    if role=='executor':
        c.same_flags(plan)
    return dict(baseline=m.BASE,version=c.VERSION,role=role,ledger=m.seal(m.LEDGER),
                authority=m.seal(m.CONTROL/'custody.json'),original=m.seal(receipt),
                previous=spec['old'],candidate=m.pinned_id(role),standby=reserved(plan,role),
                image=spec['image'],month=plan['month'],current=values)


def current_authority(plan,role):
    # Never infer business correctness from a digest of a mutable tree.
    # A private, independent controller record must cover the exact frozen receipt.
    folder,_=ev.locations()
    c.anchor(folder)
    c.no_redirect(folder,list(c.mount_roots()))
    path=folder/(role+'.reviewed-live.json')
    b.private_file(path)
    c.no_acl(path)
    approval=json.loads(ev.bounded(path,8192),object_pairs_hook=b.unique)
    check(approval.get('transaction')=='CLEAN' and approval.get('writers')=='FENCED' and
          approval.get('external')=='RECONCILED' and approval.get('permission')=='REUSE_CURRENT',
          'external reconciliation absent')
    candidate=m.CONTROL/(role+'.frozen.json')
    b.private_file(candidate)
    check(approval.get('proof')==m.seal(candidate) and
          json.loads(ev.bounded(candidate,8192),object_pairs_hook=b.unique)==frozen_state(plan,role),
          'frozen data no longer matches independent approval')


def data_gate(plan,role,reviewed=False):
    # Reuse the actual writer directories. Never restore an older copy or clear a journal.
    if reviewed:
        current_authority(plan,role)
    else:
        c.confirm_transfer(plan,role)
    for sub in b.STATE[role]:
        check(not any(p.name.endswith(('-wal','-shm','-journal','.lock'))
                      for p in (m.LIVE/sub).iterdir()),'unsettled data')
    if role=='executor':
        receipt=json.loads((m.CONTROL/(role+'.transfer.json')).read_text())
        months=plan['history']+([plan['month']] if 'market' in receipt['hashes'] else [])
        check(sorted(str(d.relative_to(m.LIVE/m.MARKET)) for d in (m.LIVE/m.MARKET).glob('*/*'))==
              sorted(months),'market inventory drift')


def recover(plan,role,reviewed=False):
    spec=plan['roles'][role]
    b.private_file(m.CONTROL/'recovery.started')
    current,spare=fenced(plan,role)
    check(not os.path.lexists(m.CONTROL/(role+'.returned')),'recovery already used')
    b.private_file(m.CONTROL/(role+'.frozen.json'))
    data_gate(plan,role,reviewed)
    m.engine('rename',current,spec['candidate'])
    m.engine('rename',spare,spec['name'])
    verify_runtime(plan)
    peers(plan,role)
    def barrier():
        stopped(row(plan,role,'legacy'),spec['saved'])
        inactive(row(plan,role,'active'),spec['candidate'])
        b.identity(row(plan,role,'standby'),spec['name'],spare,['created'],['no'])
    barrier()
    data_gate(plan,role,reviewed)
    barrier()
    m.engine('start',spare)
    running=row(plan,role,'standby')
    b.identity(running,spec['name'],spare,['running'],['no'])
    check(running['restarts']==0 and running['health'] in ('none','healthy','starting'),
          'recovery runtime unstable')
    m.save(m.CONTROL/(role+'.cold-start'),dict(recovered=spare))
    print(role,'RECOVERY_STARTED_VALIDATE_REQUIRED')


def activate(plan,role):
    # A failed startup never gets a restart loop. The operator validates service-specific
    # effects in the fenced window before explicitly restoring the recorded policy.
    spec=plan['roles'][role]
    spare=reserved(plan,role)
    receipt=m.CONTROL/(role+'.cold-start')
    b.private_file(receipt)
    check(json.loads(ev.bounded(receipt,512),object_pairs_hook=b.unique)==dict(recovered=spare)
          and not os.path.lexists(m.CONTROL/(role+'.returned')),'unrecognized recovery activation')
    running=row(plan,role,'standby')
    b.identity(running,spec['name'],spare,['running'],['no'])
    check(running['restarts']==0 and running['health'] in ('none','healthy'),'health not ready')
    frozen=dict(spec,restart='no')
    witness=dict(profile(plan,role),roles=dict(plan['roles'],**{role:frozen}))
    m.ready(witness,role,spare)
    stopped(row(plan,role,'legacy'),spec['saved'])
    inactive(row(plan,role,'active'),spec['candidate'])
    m.engine('update','--restart='+spec['restart'],spare)
    m.save(m.CONTROL/(role+'.returned'),dict(recovered=spare))
    returned(plan,role)
    print(role,'COLD_RECOVERY_OK RELEASE_HOLD')


def dispatch(plan,role,phase):
    if phase=='reserve':
        return reserve(plan,role)
    verify_runtime(plan)
    exclusive(plan)
    peers(plan,role)
    if phase=='activate-recovery':
        return activate(plan,role)
    if phase=='check-recovery':
        return returned(plan,role)
    if phase=='fence':
        return fence(plan,role)
    check(phase in ('recover','recover-current'),'unknown recovery phase')
    recover(plan,role,phase=='recover-current')
