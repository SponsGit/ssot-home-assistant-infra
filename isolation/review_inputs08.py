"""Assemble disposable, credential-free Linux test inputs from an immutable Git commit."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
import urllib.request
import urllib.parse

LAB=Path(__file__).resolve().parent
sys.path.insert(0,str(LAB))
import synology as m
import runtime07 as rt
import runtime_reference as ref
import boundary as b
import offline_worker08 as test
import seed

check=b.check
PROBE=(
    ("pytest==8.3.5","pytest-8.3.5-py3-none-any.whl",343634,"c69214aa47deac29fad6c2a4f590b9c4a9fdb16a403176fe154b79c0b4d4d820"),
    ("pluggy==1.5.0","pluggy-1.5.0-py3-none-any.whl",20556,"44e1ad92c8ca002de6377e165f3e0f1be63266ab4d554740532335b9d75ea669"),
    ("iniconfig==2.1.0","iniconfig-2.1.0-py3-none-any.whl",6050,"9deba5723312380e77435581c6bf4935c94cbfab9b1ed33ef8d238ea168eb760"),
    ("packaging==24.2","packaging-24.2-py3-none-any.whl",65451,"09abb1bccd265c01f4a3aa3f7a7db064b36514d2cba19a2f694fe6150451a759"),
)


def roots(output):
    check(output.is_absolute() and output==output.resolve(strict=True) and output.is_dir() and
          not any(output.iterdir()),'scratch output scope')
    for area in ('payload','app','cache','built','base'):
        (output/area).mkdir()


def review_config(data):
    import re
    keys=(b'recently_closed_max_age_hours',b'active_charger_power_threshold_w',
          b'signal_correlation_window_seconds')
    lines=data.splitlines()
    check(lines.count(b'live_processing:')==1,'policy section')
    result=[b'live_processing:']
    for row in lines[lines.index(result[0])+1:]:
        if not row.strip() or row.lstrip().startswith(b'#'):
            continue
        if not row.startswith(b' '):
            break
        match=re.fullmatch(rb'  ([a-z_]+): +([0-9]{1,8}) *(?:#.*)?',row)
        check(match and match[1] in keys,'policy shape')
        result.append(b'  '+match[1]+b': '+match[2])
    check(sorted(row.strip().split(b':')[0] for row in result[1:])==sorted(keys),'policy fields')
    return b'\n'.join(result)+b'\n'


def load_source(src,out):
    def git(*args):
        return subprocess.check_output(['/usr/bin/git','--no-optional-locks','--no-replace-objects',
                '-c','core.fsmonitor=false',*args],cwd=src,timeout=30,stderr=subprocess.DEVNULL)
    check(git('rev-parse','HEAD').decode().strip()==m.BASE==seed.PIN,'review revision')
    tree=git('ls-tree','-rz',m.BASE,'--',m.APP)
    starter={'bin/activate','bin/python','bin/python3','bin/python3.12',
             'bin/'+test.CONSOLE,'lib64','pyvenv.cfg'}
    picked={}
    objects={}
    for record in tree.rstrip(b'\0').split(b'\0'):
        metadata,name=record.split(b'\t',1)
        mode,kind,oid=metadata.split()
        name=name.decode('utf-8')
        rel=Path(name).relative_to(m.APP)
        if rel.parts[0]=='.venv':
            if rel.relative_to('.venv').as_posix() not in starter:
                continue
            path=out/'payload'/'seed'/name
        elif rel.as_posix()=='configs/charging.yaml':
            check(mode in (b'100644',b'100755'),'runtime policy mode')
            path=out/'app'/rel
        elif (rel.parts[0] in ('src','tests','scripts') and rel.suffix in ('.py','.sh','.toml','.xml','.yaml')
              or rel.as_posix()=='pyproject.toml'):
            path=out/'app'/rel
        else:
            continue
        check(not rel.is_absolute() and '..' not in rel.parts and not any(x.startswith('.env') for x in rel.parts)
              and kind==b'blob' and name not in objects and mode in (b'120000',b'100644',b'100755'),
              'unexpected review object')
        objects[name]=mode,oid,path
    check(100<len(objects)<1200,'input budget')
    with subprocess.Popen(['/usr/bin/git','--no-optional-locks','--no-replace-objects','cat-file','--batch'],
            cwd=src,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as reader:
        for name,(mode,oid,path) in sorted(objects.items()):
            reader.stdin.write(oid+b'\n')
            reader.stdin.flush()
            info=reader.stdout.readline(128).split()
            check(info[:2]==[oid,b'blob'] and len(info)==3 and 0<=int(info[2])<4*1024**2+1,'bootstrap framing')
            data=reader.stdout.read(int(info[2]))
            check(reader.stdout.read(1)==b'\n' and
                  hashlib.sha1(b'blob '+info[2]+b'\0'+data).hexdigest().encode()==oid,'Git content')
            if path==out/'app/configs/charging.yaml':
                data=review_config(data)
            path.parent.mkdir(parents=True,exist_ok=True)
            if mode==b'120000':
                link=data.decode()
                check('/.venv/' in name and link in ('python3','/usr/bin/python3','lib'),'unexpected symlink')
                path.symlink_to(link)
                picked[name]='L'+link
            else:
                with path.open('xb') as f:
                    f.write(data)
                if '/.venv/' in name:
                    picked[name]=('X' if mode==b'100755' else 'F')+hashlib.sha256(data).hexdigest()
        reader.stdin.close()
        check(reader.wait(timeout=15)==0 and len(picked)==7,'Git submanifest')
    check((out/'app/configs/charging.yaml').is_file(),'missing test policy')
    for item in test.CASES:
        check((out/'app/tests'/item).is_file(),'test not at approved pin')
    check((out/'app/src').is_dir() and not (out/'app/.venv').exists(),'fresh source export')
    (out/'app/.venv').mkdir()
    return picked


def probe(folder):
    # Test-only pure wheels. Never put pytest into the 22-package runtime.
    folder.mkdir()
    for module,archive,size,wanted in PROBE:
        name,version=module.split('==')
        with urllib.request.urlopen('https://pypi.org/pypi/'+name+'/'+version+'/json',timeout=18) as res:
            check(res.status==200 and urllib.parse.urlsplit(res.url).hostname=='pypi.org','test authority')
            rows=json.loads(res.read(4000000))['urls']
        row,=[r for r in rows if r['filename']==archive and not r['yanked'] and r['size']==size and
              r['digests']['sha256']==wanted]
        link=row['url']
        check(link.startswith('https://files.pythonhosted.org/packages/'),'test archive authority')
        with urllib.request.urlopen(link,timeout=32) as res:
            check(res.geturl()==link and res.status==200,'unexpected test location')
            data=res.read(size+1)
        check(len(data)==size and hashlib.sha256(data).hexdigest()==wanted,'test archive mismatch')
        for path,raw,mode in rt.entries(data):
            target=folder/path.relative_to(rt.ENV)
            check(not mode or not str(target).endswith('.so'),'test binary')
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as stream:
                stream.write(raw)


def prepare(src,out):
    check(os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
          and os.geteuid()>0 and out.parent==Path(os.environ['RUNNER_TEMP']).resolve()
          and not os.path.lexists(m.TREE.parent) and not os.path.lexists(m.CODE),'dedicated remote CI only')
    roots(out)
    idx=load_source(src,out)
    probe(out/'payload'/'test-only')
    rt.get_wheels(out/'cache')
    held={k:rt.payload(out/'cache',p[0],p) for k,p in rt.LOCK.items()}
    prediction,nfiles,ndirs=ref.expected(out/'payload/seed',idx,held)
    check((nfiles,ndirs)==(3485,410),'dependency size drift')
    with (out/'payload'/'inventory.json').open('x') as outdoc:
        json.dump(dict(bootstrap=idx,recipe=rt.recipe_id(),projection=prediction,baseline=m.BASE),outdoc)
    print('INPUT_AUTHORITY=PASS LOCK=22 DISTINCT_TEST_LIBRARIES=4 PINNED_BOOTSTRAP=7')


if __name__=='__main__':
    try:
        prepare(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception as exc:
        tb=exc.__traceback__
        while tb.tb_next:
            tb=tb.tb_next
        print('REVIEW_INPUT_HOLD',type(exc).__name__,'line',tb.tb_lineno,flush=True)
        raise SystemExit(2) from None
