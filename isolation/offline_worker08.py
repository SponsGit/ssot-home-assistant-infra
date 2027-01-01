"""RELEASE-08: disposable Linux worker only. No engine control, NAS clients or production state."""
import contextlib
import importlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import platform
import socket
import subprocess
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import boundary as b
import custody as c
import evidence as ev
import runtime07 as rt
import runtime_reference as ref
import synology as m

check=b.check
SRC=Path('/inputs')
OUT=Path('/result')
CACHE=Path('/archives')
APP=Path(m.APP)
SEED=SRC/'seed'
PROJECT=Path(b.ROOT)/APP
CONSOLE=APP.name
ENV=PROJECT/'.venv'
CASES=(
    'test_charging_boundaries.py',
    'test_charging_live_session.py',
    'test_charging_live_session_adapter.py',
    'test_charging_live_session_config_state.py',
    'test_charging_live_session_conservation.py',
    'test_charging_live_session_evidence.py',
    'test_charging_live_session_finalization.py',
    'test_charging_live_session_hardening.py',
    'test_charging_live_session_safety.py',
    'test_charging_meter_tail.py',
    'test_charging_reimbursement_policy.py',
    'test_charging_segmentation_clamps.py',
    'test_charging_session_detection.py',
    'test_charging_session_policy.py',
    'test_charging_session_scope.py',
    'test_energy_registration_cycle_capture_boundary.py',
    'test_live_charging_registration_cycle_static.py',
)


def sandbox():
    check(os.geteuid()>0 and sys.version_info[:2]==(3,12) and platform.machine()=='x86_64',
          'wrong interpreter or user')
    check(socket.if_nameindex()==[(1,'lo')] and not any(os.path.lexists(p) for p in
           (m.TREE.parent,'/var/run/docker.sock','/run/docker.sock','/root/.ssh','/run/secrets')),
          'worker isolation')
    check(os.statvfs(SRC).f_flag & os.ST_RDONLY and os.statvfs(CACHE).f_flag & os.ST_RDONLY,
          'read-only inputs required')
    check(not any(k.startswith(('PG','GH_','GITHUB_','AWS_','SSH_','HA_','MQTT_','DOCKER_')) for k in os.environ),
          'unexpected environment')
    check(not os.environ.get('DATABASE_URL') and all(int(row.split()[1],16)==0 for row in
          Path('/proc/self/status').read_text().splitlines() if row.startswith(('CapPrm:','CapEff:','CapBnd:'))),
          'unexpected database or process privileges')


def aggregate():
    inventory=json.loads((SRC/'inventory.json').read_text(),object_pairs_hook=b.unique)
    check(inventory['baseline']==m.BASE and inventory['recipe']==rt.recipe_id(),'review scope')
    index=inventory['bootstrap']
    records={key:rt.payload(CACHE,row[0],row) for key,row in rt.LOCK.items()}
    prediction,nfiles,ndirs=ref.expected(SEED,index,records)
    check((nfiles,ndirs)==(3485,410) and prediction==inventory['projection'],'input reference mismatch')
    return index,prediction


def build():
    sandbox()
    check(not os.path.lexists(m.CODE),'unexpected runtime tree on offline builder')
    index,proof=aggregate()
    check(not any(OUT.iterdir()),'scratch output exists')
    # Synthetic worker authority only. The reviewed release kit has an independent private reference.
    ev.GITHUB={'projection':proof}
    ev.offline(['rebuild',str(CACHE),str(SEED),str(OUT)],index)
    tree=OUT/'python'
    c.validate_python(tree)
    doc=json.loads((OUT/'runtime.json').read_bytes(),object_pairs_hook=b.unique)
    check(doc['baseline']==m.BASE and doc['version']==ev.PROTOCOL and doc['recipe']==rt.recipe_id()
          and doc['runtime']==proof==c.snapshot(tree,purpose='venv'),'build or receipt mismatch')
    print('OFFLINE_BUILD=PASS ARCHIVES=22 FILES_LINKS=3485 DIRS=410 NETWORK=NONE',flush=True)


def close_bootstrap(paths):
    # The reader must attest the interpreter's original search path.
    expected=str(Path(__file__).resolve().parent)
    check(paths[:1]==[expected],'review bootstrap changed')
    paths.pop(0)
    check(expected not in paths,'duplicate review bootstrap')


class Totals:
    def __init__(self):
        self.passed=self.skipped=self.failed=self.collected=0
        self.errors=0
    def pytest_collectreport(self,report):
        if not report.failed:
            return
        self.errors+=1
        if self.errors>4:
            return
        name=Path(report.nodeid).name
        case=CASES.index(name)+1 if name in CASES else 0
        crash=getattr(report.longrepr,'reprcrash',None)
        line=getattr(crash,'lineno',0)
        if type(line)!=int or not 0<line<=99999:
            line=0
        msg=str(getattr(crash,'message',''))
        kind=next((k for k in ('FileNotFoundError','ModuleNotFoundError','ImportError',
                  'PermissionError','SyntaxError','ValueError','AssertionError','OSError',
                  'TypeError','RuntimeError','KeyError','AttributeError')
                  if msg.startswith((k+':','E   '+k+':'))),'other')
        origin=Path(str(getattr(crash,'path',''))).name
        if origin!=CONSOLE and origin not in CASES and origin!='sync_home_charging_sessions_from_allocation.py':
            origin='dependency'
        print('COLLECTION_ERROR case',case,'origin',origin,'line',line,'kind',kind,
              file=sys.__stdout__,flush=True)
    def pytest_runtest_logreport(self,report):
        if report.when=='call' and report.passed:
            self.passed+=1
        if report.skipped:
            self.skipped+=1
        if report.failed:
            self.failed+=1
    def pytest_collection_finish(self,session):
        self.collected=len(session.items)


def candidate():
    close_bootstrap(sys.path)
    sandbox()
    index,proof=aggregate()
    check(not os.access(PROJECT,os.W_OK) and not os.access(ENV,os.W_OK)
          and not os.path.lexists(PROJECT/'.env') and not os.path.lexists(Path(b.ROOT)/'.env'),
          'writeable or non-synthetic test input')
    c.validate_python(ENV)
    check(c.snapshot(ENV,purpose='venv')==proof,'runtime transport mismatch')
    site=ENV/rt.ENV
    roots=(PROJECT/'src',site)
    check(Path(sys.prefix).resolve()==ENV and all(str(folder) in sys.path for folder in roots),
          'incorrect interpreter or pth')
    check(all(Path(p).is_absolute() and (p.startswith('/usr/lib/python3') or
          p in map(str,roots)) for p in sys.path),'foreign interpreter search path')
    with contextlib.redirect_stdout(io.StringIO()):
        check(rt.inventory(ENV,index),'distribution inventory changed')
    installed={p.metadata['Name'].lower().replace('_','-'):p.version
               for p in importlib.metadata.distributions(path=[str(site)])}
    expected={name.lower().replace('_','-'):version for name,version in
              (raw.split('==') for raw in rt.LOCK)}
    check(installed==expected,'unexpected dependency')
    modules=['paho.mqtt.client','psycopg','psycopg_binary','sqlalchemy','dotenv','alembic',
             'numpy','pandas','openpyxl','yaml','requests','greenlet','dateutil','certifi',
             'mako','markupsafe','charset_normalizer','et_xmlfile','typing_extensions','idna',
             'six','urllib3']
    for name in modules:
        module=importlib.import_module(name)
        check(site in Path(module.__file__).resolve(strict=True).parents,'wrong library authority')
    import tomllib
    project=tomllib.loads((PROJECT/'pyproject.toml').read_text())['project']
    console=project['scripts'][CONSOLE]
    package=console.split(':')[0].split('.')[0]
    for suffix in ('','.cli','.services.charging_boundaries','.services.charging_live_session',
                   '.services.charging_live_session_adapter'):
        module=importlib.import_module(package+suffix)
        check(PROJECT/'src' in Path(module.__file__).resolve(strict=True).parents,'wrong application authority')
    result=subprocess.run([ENV/'bin'/CONSOLE,'--help'],cwd=PROJECT,stdin=subprocess.DEVNULL,
                  stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=25,check=False)
    check(result.returncode==0 and b'usage:' in result.stdout.lower(),'console load')
    print('INTERPRETER_ABI=PASS PYTHON=3.12 MODULES=22 CANDIDATE_CLI=PASS',flush=True)
    check(not any(x in sys.modules for x in ('pytest','pluggy','iniconfig')),'test code in the new runtime')
    # Test libraries are introduced after the import gate and never touch the measured environment.
    sys.path.append(str(SRC/'test-only'))
    import pytest
    counter=Totals()
    os.chdir(PROJECT)
    approved=[PROJECT/'tests'/name for name in CASES]
    check(len(approved)==17 and all(path.is_file() and path.resolve()==path for path in approved),'test set')
    log=open(os.devnull,'w')
    with log,contextlib.redirect_stderr(log),contextlib.redirect_stdout(log):
        rc=pytest.main(['-q','-o','addopts=','-p','no:cacheprovider','--disable-warnings','--tb=no',
                        '--maxfail=4']+[str(p) for p in approved],plugins=[counter])
    print('PYTEST_EXIT',int(rc),'collection_errors',counter.errors,flush=True)
    print('APPLICATION collected',counter.collected,'passed',counter.passed,
          'skipped',counter.skipped,'failed',counter.failed,flush=True)
    check(rc==0 and counter.errors==0 and counter.passed>=200 and counter.failed==0 and
          counter.skipped==0 and counter.collected==counter.passed,'application acceptance')
    check(proof==c.snapshot(ENV,purpose='venv'),'candidate changed by import or test')
    print('APPLICATION=PASS LOCK_AFTER=PASS',flush=True)


def exercise():
    sandbox()
    tests=['test_recovery08','test_release06.Release06.test_fenced_state_handoff_keeps_source_and_receipts',
           'test_release06.Release06.test_prepared_executor_receives_history_month_and_flags_in_one_scope',
           'test_release06.Release06.test_writer_cannot_start_after_transfer_failure',
           'test_review75','test_reference75']
    suite=unittest.defaultTestLoader.loadTestsFromNames(tests)
    result=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    print('ROLLBACK_OFFLINE count',result.testsRun,'failures',len(result.failures),'errors',len(result.errors),
          'skipped',len(result.skipped),'engine=SIMULATED data=SYNTHETIC',flush=True)
    check(result.wasSuccessful() and not result.skipped and result.testsRun>=20,'recovery mismatch')
    print('ROLLBACK_BOUNDARIES=PASS',flush=True)


def main(argv):
    check(len(argv)==1 and os.environ.get('RELEASE_LAB_ONLY')=='yes','disposable fixture only')
    check(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:2]==(3,12),
          'worker process settings')
    tasks={'wheelhouse':lambda:ev.offline(['wheelhouse',str(CACHE)],{}),'build':build,
           'test':candidate,'recovery':exercise}
    check(argv[0] in tasks,'review operation scope')
    tasks[argv[0]]()


if __name__=='__main__':
    try:
        main(sys.argv[1:])
    except Exception as exc:
        # Never echo application output, tokens, user inputs, paths or failure details.
        where=exc.__traceback__
        while where.tb_next and where.tb_next.tb_frame.f_code.co_filename==__file__:
            where=where.tb_next
        line=where.tb_lineno
        kind='worker' if where.tb_frame.f_code.co_filename==__file__ else 'dependency'
        print('REHEARSAL_HOLD',type(exc).__name__ if type(exc).__name__.isidentifier() else 'error',
              'line',line,kind,flush=True)
        raise SystemExit(2) from None
