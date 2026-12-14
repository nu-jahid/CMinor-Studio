#!/usr/bin/env python3
"""Supplemental CLI verification; writes actual observations and does not certify student ownership."""
import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, str(ROOT/'cminorcc')]
OUT = ROOT/'evidence/release'
OUT.mkdir(parents=True, exist_ok=True)
rows = []

def run(*args, env=None):
    return subprocess.run([str(x) for x in args], cwd=ROOT, capture_output=True, text=True, timeout=5, env=env)

def check(name, expected, fn):
    try:
        ok, observed = fn()
        status = 'PASS' if ok else 'FAIL'
    except Exception as e:
        status, observed = 'FAIL', repr(e)
    rows.append((name, expected, observed, status))
    print(f'{status}: {name} — {observed}')

with tempfile.TemporaryDirectory(prefix='cminor-release-') as temp:
    d = Path(temp); p = d/'demo.cm'; p.write_text((ROOT/'examples/demo.cm').read_text())
    asm = p.with_suffix('.s')
    def cli(*args, **kw): return run(*CLI, *args, **kw)
    def expected_status(args, status, code=None, env=None):
        r=cli(*args, env=env)
        return r.returncode==status and (code is None or code in r.stderr), f'exit {r.returncode}; {r.stderr.strip()[:200]}'
    check('help', 'exit 0, usage', lambda: (lambda r:(r.returncode==0 and 'usage:' in r.stdout, f'exit {r.returncode}'))(cli('--help')))
    check('version', 'exit 0, 0.6', lambda: (lambda r:(r.returncode==0 and '0.6' in r.stdout,r.stdout.strip()))(cli('--version')))
    check('capabilities', 'LLVM and target and limits reported', lambda: (lambda r:(r.returncode==0 and all(s in r.stdout for s in ['backend_version','x86-64','resource_limits','llvm','preprocessing']),r.stdout.strip().replace('\n',' ')[:350]))(cli('--capabilities')))
    check('missing source file', 'exit 1 IO_ERROR', lambda:expected_status([d/'absent.cm'],1,'IO_ERROR'))
    check('two input files', 'exit 2 COMMAND_ERROR', lambda:expected_status([p,p],2,'COMMAND_ERROR'))
    check('mutually exclusive actions', 'exit 2 COMMAND_ERROR', lambda:expected_status(['--check','--dump-ast',p],2,'COMMAND_ERROR'))
    check('unsupported backend', 'exit 2 COMMAND_ERROR', lambda:expected_status(['--backend=qbe',p],2,'COMMAND_ERROR'))
    check('check without backend', 'exit 0', lambda:expected_status(['--check',p],0,env={**os.environ,'PATH':str(d)}))
    def deterministic():
        flags=['--dump-tokens','--dump-ast','--dump-symbols','--dump-ir','--emit-backend-ir']
        for flag in flags:
            a,b=cli(flag,p),cli(flag,p)
            if a.returncode or b.returncode or not a.stdout or a.stdout!=b.stdout: return False,flag+' failed'
        return not asm.exists(),'five identical stage outputs; no .s created'
    check('deterministic stage dumps', 'identical outputs and no assembly', deterministic)
    def preserve():
        asm.write_text('old assembly'); r=cli(p,env={**os.environ,'PATH':str(d)})
        return r.returncode==1 and 'BACKEND_ERROR' in r.stderr and asm.read_text()=='old assembly' and not list(d.glob('.cminor-*')),f'exit {r.returncode}; preserved={asm.read_text()=="old assembly"}'
    check('backend output preservation', 'exit 1 BACKEND_ERROR; old .s unchanged; no temp files', preserve)
    def invalid_output():
        r=cli(p,'-o',d/'missing_directory'/'out.s')
        return r.returncode==1 and 'IO_ERROR' in r.stderr, f'exit {r.returncode}; {r.stderr.strip()[:200]}'
    check('invalid output directory', 'exit 1 IO_ERROR', invalid_output)
    def permission():
        folder=d/'readonly';folder.mkdir();out=folder/'out.s';out.write_text('previous');folder.chmod(0o555)
        try:
            if os.access(folder,os.W_OK): return False,'permission test cannot be demonstrated as a privileged user; rerun as regular user'
            r=cli(p,'-o',out)
            return r.returncode==1 and 'IO_ERROR' in r.stderr and out.read_text()=='previous',f'exit {r.returncode}; old output preserved={out.read_text()=="previous"}'
        finally: folder.chmod(0o755)
    check('unwritable output preserves old file', 'exit 1 IO_ERROR, old .s unchanged (regular user)', permission)
    if shutil.which('llc') and shutil.which('gcc'):
        def assembly():
            a=cli(p); first=asm.read_bytes() if asm.exists() else b''; b=cli(p)
            return a.returncode==b.returncode==0 and bool(first) and first==asm.read_bytes(),f'exits {a.returncode}/{b.returncode}; {len(first)} bytes'
        check('deterministic default assembly', 'two successful identical .s outputs',assembly)
        def filename():
            weird=d/'test ; $name.c';weird.write_text('int main(void){return 0;}');r=cli(weird)
            return r.returncode==0 and weird.with_suffix('.s').exists(),f'exit {r.returncode}; metacharacter filename compiled as data'
        check('structured filename handling', 'valid .c path with shell metacharacters compiles',filename)
    else:
        rows.append(('deterministic default assembly','two identical .s outputs','llc or gcc unavailable','NOT RUN'))
        rows.append(('structured filename handling','valid .c path compiles','llc or gcc unavailable','NOT RUN'))

with (OUT/'audit.csv').open('w', newline='') as f:
    w=csv.writer(f);w.writerow(['check','expected','observed','status']);w.writerows(rows)
summary=f'{sum(r[-1]=="PASS" for r in rows)}/{len(rows)} supplemental checks passed; review {OUT.relative_to(ROOT)}/audit.csv'
(OUT/'summary.txt').write_text(summary+'\n')
print(summary)
sys.exit(0 if all(r[-1]=='PASS' for r in rows) else 1)
