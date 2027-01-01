"""Build the owner's private hash-pinned Python command file, independent of host Git."""
from pathlib import Path
import base64
import hashlib
import json
import re
import sys
import subprocess
import provenance
import zlib

import seed
import synology

SOURCE=Path.home()/synology.GIT_SOURCE
PACKAGE=Path.home()/('dsm10-01-'+seed.PIN[:8]+'.py')
PARTS=('boundary','seed','provenance','runtime07','custody','evidence','synology','recovery10')


def github_policy():
    # Bind the reviewed infrastructure objects to the private kit. Keep individual identities off GitHub.
    def blob(path):
        result=subprocess.check_output(['/usr/bin/git','--no-optional-locks','show',
                      provenance.INFRA_PIN+':'+path],cwd=Path(__file__).resolve().parents[1],
                      stderr=subprocess.DEVNULL,timeout=12)
        seed.check(0<len(result)<16384,'infra reference scope')
        return result
    key,=[line for line in blob('authorized_keys/dev').splitlines() if line.strip() and not line.startswith(b'#')]
    typ,raw=key.split()[:2]
    seed.check(typ==b'ssh-ed25519','owner login key type')
    base=subprocess.check_output(['/usr/bin/git','--no-optional-locks','rev-parse',provenance.INFRA_PIN+'^{commit}'],
                            cwd=Path(__file__).resolve().parents[1],stderr=subprocess.DEVNULL).decode().strip()
    seed.check(base==provenance.INFRA_PIN,'infrastructure pin')
    return dict(login=hashlib.sha256(base64.b64decode(raw,validate=True)).hexdigest(),
                server=hashlib.sha256(blob('ssh-config/sshd_config')).hexdigest())


def review_scope(records,observed='PENDING',reference=None):
    """Offline packaging only. Bind to a previously reviewed pair, never the mutable runtime on import."""
    import evidence
    authority=github_policy()
    seed.check(observed in ('FIRST','SECOND','PENDING'),'owner comparison state required')
    seed.check(len(records)==2 and hashlib.sha256(records[0]).hexdigest()==authority['login'],
               'owner inventory origin')
    if reference is None:
        seed.check(observed=='PENDING','independent runtime proof absent')
        reference='0'*64
    seed.check(isinstance(reference,str) and re.fullmatch('[0-9a-f]{64}',reference) and
               (reference!='0'*64 or observed=='PENDING'),'runtime proof framing')
    return dict(authority,roster=evidence.roster_reference(records),workstation=observed,projection=reference)


def render(index,reviewed=None):
    if reviewed is None:
        # Offline source checks can still parse a kit. It cannot certify any identity.
        reviewed=dict(github_policy(),roster='0'*64,workstation='PENDING',projection='0'*64)
    seed.check(set(reviewed)=={'login','server','roster','workstation','projection'} and
               reviewed['workstation'] in ('PENDING','FIRST','SECOND') and
               all(reviewed[k]==v for k,v in github_policy().items()) and
               all(isinstance(reviewed[k],str) and re.fullmatch('[0-9a-f]{64}',reviewed[k]) and
                   (reviewed[k]!='0'*64 or reviewed['workstation']=='PENDING') for k in ('roster','projection')),
               'independent private policy binding')
    modules={}
    for name in PARTS:
        program=Path(__file__).with_name(name+'.py').read_text()
        compile(program,name+'.py','exec')
        modules[name]=program
    # In-memory imports only. No path search for privileged project modules.
    payload=json.dumps([modules,index,reviewed],separators=(',',':'),sort_keys=True).encode()
    encoded=base64.b64encode(zlib.compress(payload,1))
    return ("""import sys,types,json,zlib,base64
sources,hashes,origin=json.loads(zlib.decompress(base64.b64decode(EMBEDDED)))
for name in ('boundary','seed','provenance','runtime07','custody','evidence','synology','recovery10'):
    module=types.ModuleType(name)
    sys.modules[name]=module
    exec(compile(sources[name],name+'.py','exec'),module.__dict__)
sys.modules['evidence'].GITHUB=origin
raise SystemExit(sys.modules['synology'].main(sys.argv[1:],hashes))
""".replace('EMBEDDED',repr(encoded))).encode()


if __name__=='__main__':
    check=seed.check
    check(SOURCE.is_dir() and SOURCE.resolve()==SOURCE and PACKAGE.parent.resolve()==PACKAGE.parent,'physical seed')
    # No automatic enrollment and no discovery of production authorities from this clone.
    # A standalone build is intentionally inert. The private reviewed build uses
    # review_scope() and the version-matched offline product reader.
    data=render(seed.manifest(SOURCE))
    check(len(data)<512*1024,'private kit cap')
    with PACKAGE.open('xb') as f:
        f.write(data)
    print('REVIEW_ONLY RELEASE_HOLD')
