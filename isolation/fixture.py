from boundary import PROJECT, ROLES, layout

def example():
    plan = dict(writer_uid=65001, previous='/original/tree', release='/private/release/tree', sha='a'*40, change='f'*64,
                dormant={'inert'+str(i):str(i+1+3)*64 for i in range(5)},roles={})
    defaults = [
        ('raw','/var/lib/ssot/raw'), ('home','/home/dev'),('ha','/run/secrets/ha_root_ed25519'),
        ('ssh','/etc/ssh/sshd_config'),('ssh','/etc/ssh/authorized_keys'),
        ('ssh','/etc/ssh/ssh_host_ed25519_key'),('ssh','/etc/ssh/ssh_host_ed25519_key.pub'),
        ('ssh','/etc/ssh/ssh_host_rsa_key'),('ssh','/etc/ssh/ssh_host_rsa_key.pub'),
        ('ssh','/etc/ssh/ssh_host_ecdsa_key'),('ssh','/etc/ssh/ssh_host_ecdsa_key.pub')]
    for i,role in enumerate(ROLES,1):
        executor=role=='executor'
        bindings=[dict(kind=k,target=v,source='/synthetic/inputs'+v) for k,v in defaults] if executor else []
        plan['roles'][role] = dict(name='fixture-'+role, saved='prior-'+role,candidate='future-'+role,
                                   old=str(i)*64,image='sha256:'+str(i+3)*64,network='bridge',
                                   restart='always' if executor else 'unless-stopped',env_names=['PATH'],
                                   workdir='/home/dev' if executor else '/ssot/'+PROJECT,
                                   entrypoint='/usr/sbin/sshd' if executor else '/bin/sh',
                                   argv=['-D'] if executor else ['-c','exit 42'],
                                   ports=['127.0.0.1:2022:22'] if executor else [],env_file=None,
                                   port_map={'22/tcp':[{'HostIp':'127.0.0.1','HostPort':'2022'}]} if executor else {},
                                   binds=bindings)
    return plan


def observed(plan,role,old):
    spec=plan['roles'][role]
    row={k:spec[k] for k in ('image','network','workdir')}
    row.update(id=spec['old'] if old else '9'*64, name=spec['name'] if old else spec['candidate'],
               ports=spec['port_map'],env=spec['env_names']+([] if old else ['PYTHONDONTWRITEBYTECODE','GIT_OPTIONAL_LOCKS']),
               policy=spec['restart'] if old else 'no',clean_exit=True,
               state='running' if old else 'created',mounts=[])
    for dst,(src,rw) in layout(plan,role).items():
        if old and dst=='/ssot':
            src=plan['previous']
        if old and (dst.startswith('/ssot/') or dst=='/var/lib/ssot/raw'):
            continue
        row['mounts'].append(dict(Destination=dst,Source=src,RW=old or rw,Type='bind'))
    return row


if __name__ == '__main__':
    import json
    print(json.dumps(example(),indent=2))
