#!/usr/bin/env python3
"""Acceptance/robustness runner. Results are observed locally, not assumed.
AI-assisted scaffold; review each expected outcome against the course SRS.
"""
import argparse
import csv
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
from test_ir_backend import CASES
from compiler.lexer import Lexer


def body(s): return 'int main(void){'+s+'}'

POS = dict(CASES)
POS.update({
    'crlf_comment': ('// #include <x>\r\nint main(void){int/**/a=1;\r\nreturn a-1;}\r\n',0),
    'long_line': (body(' '*2048+'return 0;'),0),
    'large_input_tokens': ('/*'+'a'*32768+'*/\n'+body('int x=0;'+'x=x+1;\n'*700+'return x-700;'),0),
    'nesting': (body('{'*16+';'+'}'*16+'return '+'('*16+'0'+')'*16+';'),0),
    'locals_64': (body(''.join(f'int v{i}={i};' for i in range(64))+'return v63-63;'),0),
    'functions_32': (''.join(f'int f{i}(void){{return {i};}}\n' for i in range(31))+body('return f30()-30;'),0),
    'prototype_names': ('int f(int, int y);int f(int a,int b){return a+b;}'+body('return f(2,3)-5;'),0),
    'max_int': (body('return 2147483647-2147483647;'),0),
    'unary_and_null': (body(';int x=0; if(1)if(0)x=1;else x=2;return +x-2;'),0),
})
NEG = {
    'directive': ('#include <stdio.h>\n'+body('return 0;'),'UNSUPPORTED_PREPROCESSING_DIRECTIVE'),
    'digraph_directive': ('/*x*/ %:define X 1\n'+body('return 0;'),'UNSUPPORTED_PREPROCESSING_DIRECTIVE'),
    'inline_hash': (body('return #0;'),'LEXICAL_ERROR'),
    'splice': (body('ret\\\nurn 0;'),'UNSUPPORTED_LINE_SPLICING'),
    'splice_crlf': (body('ret\\\r\nurn 0;'),'UNSUPPORTED_LINE_SPLICING'),
    'comment': (body('return 0;')+'/*','LEXICAL_ERROR'),
    'non_ascii': (body('int café=0;return 0;'),'LEXICAL_ERROR'),
    'unknown': (body('return @0;'),'LEXICAL_ERROR'),
    'leading_zero': (body('return 012;'),'UNSUPPORTED_FEATURE'),
    'hex': (body('return 0x10;'),'UNSUPPORTED_FEATURE'),
    'binary': (body('return 0b1;'),'UNSUPPORTED_FEATURE'),
    'suffix': (body('return 4u;'),'UNSUPPORTED_FEATURE'),
    'float_literal': (body('return 1.0;'),'UNSUPPORTED_FEATURE'),
    'overflow_literal': (body('return 2147483648;'),'UNSUPPORTED_FEATURE'),
    'minus_min_literal': (body('return -2147483648;'),'UNSUPPORTED_FEATURE'),
    'array': (body('int a[2];return 0;'),'UNSUPPORTED_FEATURE'),
    'pointer': (body('int *p;return 0;'),'UNSUPPORTED_FEATURE'),
    'float_type': (body('float x;return 0;'),'UNSUPPORTED_FEATURE'),
    'string': (body('return "x";'),'UNSUPPORTED_FEATURE'),
    'increment': (body('int x=1;x++;return 0;'),'UNSUPPORTED_FEATURE'),
    'shift': (body('return 1<<2;'),'UNSUPPORTED_FEATURE'),
    'global': ('int x;'+body('return 0;'),'UNSUPPORTED_FEATURE'),
    'missing_semicolon': (body('return 0'),'SYNTAX_ERROR'),
    'unbraced_decl': (body('if(1)int x;return 0;'),'SYNTAX_ERROR'),
    'missing_param_name': ('int f(int){return 0;}'+body('return 0;'),'SYNTAX_ERROR'),
    'duplicate': (body('int x;int x;return 0;'),'NAME_ERROR'),
    'undeclared': (body('return missing;'),'NAME_ERROR'),
    'scope_escape': (body('for(int i=0;i<1;i=i+1);return i;'),'NAME_ERROR'),
    'forward_call': (body('return f();')+'int f(void){return 0;}','NAME_ERROR'),
    'unresolved': ('int f(void);'+body('return 0;'),'NAME_ERROR'),
    'invalid_assign': (body('1=2;return 0;'),'TYPE_ERROR'),
    'void_value': ('void f(void){}'+body('int x=f();return 0;'),'TYPE_ERROR'),
    'incompatible': ('int f(int);void f(int x){}'+body('return 0;'),'TYPE_ERROR'),
    'wrong_arity': ('int f(int x){return x;}'+body('return f();'),'CALL_ERROR'),
    'main_signature': ('int main(int x){return x;}','CALL_ERROR'),
    'break_outside': (body('break;return 0;'),'CONTROL_FLOW_ERROR'),
    'continue_outside': (body('continue;return 0;'),'CONTROL_FLOW_ERROR'),
    'final_return': (body('if(1)return 0;'),'RETURN_ERROR'),
    'empty_return': (body('return;'),'RETURN_ERROR'),
    'void_return': ('void f(void){return 1;}'+body('return 0;'),'RETURN_ERROR'),
}
# Controlled malformed mutations: each invalid input is distinct and has a known rejection category.
MUT = {f'mutation_{i:03}': (body(f'int x{i}=0;'+['return @0;', 'return 0', 'return missing;', 'break;return 0;', 'return 00;'][i%5]), ['LEXICAL_ERROR','SYNTAX_ERROR','NAME_ERROR','CONTROL_FLOW_ERROR','UNSUPPORTED_FEATURE'][i%5]) for i in range(100)}


def run(args, timeout=5):
    return subprocess.run([str(x) for x in args], cwd=ROOT, text=True, capture_output=True, timeout=timeout)


def main():
    p=argparse.ArgumentParser();p.add_argument('--frontend-only',action='store_true');a=p.parse_args()
    evidence=ROOT/'evidence/m6';evidence.mkdir(parents=True,exist_ok=True)
    rows=[]; cli=[sys.executable,ROOT/'cminorcc']
    if not a.frontend_only and not all(shutil.which(x) for x in ['llc','gcc']):
        print('ERROR: llc and gcc are required for full verification');return 1
    def record(group,name,expected,observed,ok):
        rows.append([group,name,expected,observed,'PASS' if ok else 'FAIL']);print(f'{"PASS" if ok else "FAIL"} {group:10} {name}: {observed}')
    with tempfile.TemporaryDirectory(prefix='cminor-m6-') as d:
        d=Path(d)
        for name,(src,expected) in POS.items():
            f=d/(name+'.cm');f.write_bytes(src.encode()); asm=f.with_suffix('.s');obj=f.with_suffix('.o');exe=f.with_suffix('')
            try:
                commands=[cli+['--check',f],cli+['--emit-backend-ir',f]] if a.frontend_only else [cli+[f,'-o',asm],['gcc','-c',asm,'-o',obj],['gcc','-no-pie',obj,'-o',exe]]
                for command in commands:
                    r=run(command)
                    if r.returncode: raise RuntimeError(f'{command[0]} exit {r.returncode}: {r.stderr.strip()}')
                if a.frontend_only: record('positive',name,'front end + IL','front end + IL OK',True)
                else:
                    r=run([exe]);record('positive',name,f'exit {expected}',f'exit {r.returncode}',r.returncode==expected)
            except (RuntimeError,subprocess.TimeoutExpired,OSError) as e: record('positive',name,str(expected),str(e),False)
        for group,cases in [('negative',NEG),('robustness',MUT)]:
            for name,(src,code) in cases.items():
                f=d/(name+'.cm');f.write_bytes(src.encode());asm=f.with_suffix('.s')
                try:
                    r=run(cli+[f,'-o',asm]); found=re.search(r'error \[([A-Z_]+)\]',r.stderr); loc=re.search(r':\d+:\d+: error',r.stderr)
                    observed=found.group(1) if found else r.stderr.strip();record(group,name,code,f'exit {r.returncode}, {observed}',r.returncode==1 and observed==code and bool(loc) and not asm.exists())
                except (subprocess.TimeoutExpired,OSError) as e: record(group,name,code,str(e),False)
    with (evidence/('frontend_cases.csv' if a.frontend_only else 'cases.csv')).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['group','case','expected','observed','status']);w.writerows(rows)
    summary=['FRONTEND-ONLY (native execution NOT verified)' if a.frontend_only else 'FULL NATIVE CASE RUN',f'Large test source: {len(POS["large_input_tokens"][0].encode())} bytes; {len(Lexer(POS["large_input_tokens"][0]).scan())-1} tokens']
    for group in ['positive','negative','robustness']:
        subset=[r for r in rows if r[0]==group];summary.append(f'{group}: {sum(r[-1]=="PASS" for r in subset)}/{len(subset)} passed')
    summary.append(f'TOTAL: {sum(r[-1]=="PASS" for r in rows)}/{len(rows)} passed')
    print('\n'+'\n'.join(summary));return int(any(r[-1]!='PASS' for r in rows))

if __name__=='__main__': sys.exit(main())
