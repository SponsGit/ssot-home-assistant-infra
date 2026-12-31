"""Build the owner's private hash-pinned Python command file, independent of host Git."""
from pathlib import Path
import base64
import hashlib
import json
import sys
import zlib

import seed
import synology

SOURCE=Path.home()/synology.GIT_SOURCE
PACKAGE=Path.home()/('dsm06-02-'+seed.PIN[:8]+'.py')
PARTS=('boundary','seed','custody','synology')


def render(index):
    modules={}
    for name in PARTS:
        program=Path(__file__).with_name(name+'.py').read_text()
        compile(program,name+'.py','exec')
        modules[name]=program
    # In-memory imports only. No path search for privileged project modules.
    payload=json.dumps([modules,index],separators=(',',':'),sort_keys=True).encode()
    encoded=base64.b64encode(zlib.compress(payload,1))
    return ("""import sys,types,json,zlib,base64
sources,hashes=json.loads(zlib.decompress(base64.b64decode(EMBEDDED)))
for name in ('boundary','seed','custody','synology'):
    module=types.ModuleType(name)
    sys.modules[name]=module
    exec(compile(sources[name],name+'.py','exec'),module.__dict__)
raise SystemExit(module.main(sys.argv[1:],hashes))
""".replace('EMBEDDED',repr(encoded))).encode()


if __name__=='__main__':
    check=seed.check
    check(SOURCE.is_dir() and SOURCE.resolve()==SOURCE and PACKAGE.parent.resolve()==PACKAGE.parent,'physical seed')
    data=render(seed.manifest(SOURCE))
    check(len(data)<512*1024,'private kit cap')
    with PACKAGE.open('xb') as f:
        f.write(data)
    print(PACKAGE.name,len(data),hashlib.sha256(data).hexdigest())
