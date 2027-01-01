"""Independent, data-only runtime reference for the reviewed CPython 3.12 release.

Run on the review side. Never import an application, install a package, read
a DSM interpreter, materialize a venv, or accept an owner-built receipt as input.
"""
from pathlib import Path
import hashlib
import json
import os
import stat

import boundary as b
import custody as c
import runtime07 as rt


def projection(rows):
    """Derive the sealed venv serialization from components rather than an existing directory."""
    files={}
    children={Path():set()}
    remaining=c.LIMIT
    for name,value,executable in rows:
        b.check(name.parts and not name.is_absolute() and '..' not in name.parts and
                len(name.parts)<48 and name not in files and name not in children,
                'duplicate or unsafe recipe item')
        b.check((type(executable) is bool and type(value) is bytes) or
                (executable is None and type(value) is str),'recipe item framing')
        if executable is None:
            b.check((str(name) in ('bin/python','bin/python3','bin/python3.12') and
                     value in ('python3','python3.12','/usr/bin/python3','/usr/bin/python3.12')) or
                    (str(name)=='lib64' and value=='lib'),'reference link scope')
        remaining-=len(value)
        b.check(remaining>=0,'reference limit')
        parent=Path()
        for part in name.parts:
            node=parent/part
            b.check(node not in files,'file as ancestor')
            children[parent].add(part)
            if node!=name:
                children.setdefault(node,set())
            parent=node
        files[name]=(value,executable)
        b.check(len(files)+len(children)<=c.MAX_FILES,'reference count')
    b.check(files,'empty runtime proposal')
    digest=hashlib.sha256()

    def frame(value):
        digest.update(json.dumps(value,ensure_ascii=True,separators=(',',':')).encode()+bytes([10]))

    def consume(node):
        if node in children:
            frame([str(node),stat.S_IFDIR,True])
            for name in sorted(children[node]):
                consume(node/name)
        else:
            body,exe=files[node]
            if exe is None:
                frame([str(node),stat.S_IFLNK,True])
                frame(body)
            else:
                frame([str(node),stat.S_IFREG,exe])
                frame(len(body))
                digest.update(body)

    consume(Path())
    return digest.hexdigest(),len(files),len(children)


def independent_inputs(seed,index,artifacts):
    """Read pinned bootstrap objects and independently supplied wheel bytes, with no installed modules."""
    import synology as m
    prefix=m.APP+'/.venv/'
    console=m.APP.split('/')[-1]
    for part in ('bin/activate','bin/python','bin/python3','bin/python3.12','bin/'+console,
                 'lib64','pyvenv.cfg'):
        ref=index[prefix+part]
        node=seed/(prefix+part)
        b.check(node.parent.resolve(strict=True)==node.parent,'indirect seed')
        if ref.startswith('L'):
            b.check(node.is_symlink() and os.readlink(node)==ref[1:],'reference link')
            yield Path(part),ref[1:],None
        else:
            b.check(node.resolve(strict=True)==node and node.is_file() and node.stat().st_size<=65536,
                    'reference code location')
            data=node.read_bytes()
            b.check(ref[0] in ('X','F') and hashlib.sha256(data).hexdigest()==ref[1:],
                    'reference Python content mismatch')
            yield Path(part),data,ref[0]=='X'
    yield Path(rt.ENV)/'production-source.pth',(b.ROOT+'/'+m.APP+'/src\n').encode(),False
    b.check(set(artifacts)==set(rt.LOCK),'incomplete independent inputs')
    for key in sorted(rt.LOCK):
        name,wanted,amount=rt.LOCK[key]
        body=artifacts[key]
        b.check(type(body) is bytes and len(body)==amount and amount<=rt.LIMIT
                and hashlib.sha256(body).hexdigest()==wanted,'untrusted wheel')
        yield from rt.entries(body)


def expected(seed,index,artifacts):
    return projection(independent_inputs(seed,index,artifacts))
