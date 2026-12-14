#!/usr/bin/env python3
"""Local-only visual workbench for the same compiler modules as cminorcc.
AI-assisted teaching scaffold. No external web assets or packages.
"""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import runpy
import resource
import os
from dataclasses import asdict

ROOT = Path(__file__).resolve().parent
MAX_SOURCE = 128 * 1024
EXAMPLES = {'demo': 'demo.cm', 'factorial': 'factorial.cm', 'short_circuit': 'short_circuit.cm', 'semantic_error': 'semantic_error.cm'}
STAGES = ['Lexer', 'Parser / AST', 'Semantics', 'Student IR', 'LLVM IR', 'Assembly', 'Object', 'Link', 'Execute']

def compile_source(source, mode):
    from compiler.lexer import Lexer
    from compiler.parser import Parser
    from compiler.ast_nodes import dump_ast
    from compiler.semantics import SemanticAnalyzer
    from compiler.ir_builder import IRBuilder
    from compiler.llvm_backend import LLVMLowering
    driver = runpy.run_path(str(ROOT / 'cminorcc'))
    result = {'stages': [{'name': s, 'status': 'pending'} for s in STAGES], 'outputs': {}, 'stats': {'lines': len(source.splitlines())}, 'diagnostic': None, 'exit': None, 'commands': []}
    out, stats = result['outputs'], result['stats']
    start = time.perf_counter()
    idx = 0
    def stage(i, fn):
        nonlocal idx
        idx = i
        t = time.perf_counter()
        val = fn()
        result['stages'][i].update(status='ok', ms=round((time.perf_counter()-t)*1000, 2))
        return val
    def command(args, timeout=8):
        result['commands'].append(' '.join(map(str,args)))
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        if p.returncode != 0:
            raise RuntimeError(f'{args[0]}: exit {p.returncode}: {p.stderr.strip()}')
        return p
    try:
        if len(source.encode('utf-8')) > MAX_SOURCE:
            raise ValueError('LIMIT_ERROR: Studio source exceeds 128 KiB')
        tokens = stage(0, lambda: Lexer(source, 'workspace.cm').scan())
        out['tokens'] = [asdict(t) for t in tokens]; stats['tokens'] = len(tokens)-1
        ast = stage(1, lambda: Parser(tokens).parse())
        out['ast'] = ast.to_dict(); out['ast_text'] = dump_ast(ast)
        def count(x):
            if isinstance(x, dict): return int('kind' in x and 'span' in x) + sum(count(v) for v in x.values())
            if isinstance(x, list): return sum(count(v) for v in x)
            return 0
        stats['ast_nodes'] = count(out['ast'])
        sem = stage(2, lambda: SemanticAnalyzer().analyze(ast)); out['symbols'] = sem.to_dict()
        stats['symbols'] = len(sem.symbols)
        ir = stage(3, lambda: IRBuilder().build(ast)); out['ir'] = ir.dump()
        stats['functions'] = len(ir.functions); stats['instructions'] = sum(len(b.instructions) for f in ir.functions for b in f.blocks)
        out['cfg'] = [{'name': f.name, 'blocks': [{'label': b.label, 'instructions': [str(x) for x in b.instructions], 'edges': ([{'target': b.instructions[-1].args[0], 'kind': 'jump'}] if b.instructions[-1].op == 'jump' else [{'target': b.instructions[-1].args[1], 'kind':'true'}, {'target': b.instructions[-1].args[2], 'kind':'false'}] if b.instructions[-1].op == 'branch' else [])} for b in f.blocks]} for f in ir.functions]
        llvm = stage(4, lambda: LLVMLowering().lower(ir)); out['llvm'] = llvm
        if mode != 'analyze':
            with tempfile.TemporaryDirectory(prefix='cminor-studio-') as tmp:
                tmp = Path(tmp); asm, obj, exe = tmp/'workspace.s', tmp/'workspace.o', tmp/'workspace'
                result['commands'].append('llc -O0 -mtriple=x86_64-pc-linux-gnu -filetype=asm module.ll -o workspace.s')
                stage(5, lambda: driver['emit_assembly'](llvm, asm)); out['assembly'] = asm.read_text()
                stage(6, lambda: command(['gcc','-c',str(asm),'-o',str(obj)])); stats['object_bytes'] = obj.stat().st_size
                stage(7, lambda: command(['gcc','-no-pie',str(obj),'-o',str(exe)])); stats['executable_bytes'] = exe.stat().st_size
                if mode == 'run':
                    def execute():
                        # No shell, no user-supplied command line. Restrict child resources.
                        def limit():
                            resource.setrlimit(resource.RLIMIT_CORE, (0,0))
                            resource.setrlimit(resource.RLIMIT_CPU, (2,2))
                            resource.setrlimit(resource.RLIMIT_AS, (256*1024*1024,)*2)
                        result['commands'].append('./workspace')
                        return subprocess.run([str(exe)], cwd=tmp, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3, preexec_fn=limit).returncode
                    status = stage(8, execute); result['exit'] = status
                    if status < 0:
                        raise RuntimeError(f'program terminated by signal {-status}')
    except Exception as exc:
        result['stages'][idx]['status'] = 'error'
        result['diagnostic'] = str(exc) or type(exc).__name__
    stats['elapsed_ms'] = round((time.perf_counter()-start)*1000, 2)
    return result

class Handler(BaseHTTPRequestHandler):
    def send_data(self, body, content_type, status=200):
        self.send_response(status); self.send_header('Content-Type', content_type); self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; object-src 'none'; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(body)
    def send_json(self, obj, status=200): self.send_data(json.dumps(obj, ensure_ascii=True).encode(), 'application/json; charset=utf-8', status)
    def local_host(self):
        return self.headers.get('Host','') in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}
    def do_GET(self):
        if not self.local_host(): return self.send_json({'error':'Local host required'},403)
        files = {'/': ('index.html','text/html'), '/style.css': ('style.css','text/css'), '/app.js': ('app.js','text/javascript')}
        if self.path in files:
            name, typ = files[self.path]; return self.send_data((ROOT/'studio'/name).read_bytes(),typ+'; charset=utf-8')
        if self.path == '/api/examples': return self.send_json({k:(ROOT/'examples'/v).read_text() for k,v in EXAMPLES.items()})
        if self.path == '/api/evidence':
            entries = {}
            for name, path in [('Native regression', ROOT/'evidence/m45/test_results.txt'),('Acceptance / robustness',ROOT/'evidence/m6/results.txt'),('Release audit',ROOT/'evidence/release/summary.txt'),('Environment',ROOT/'evidence/m45/environment.txt')]:
                entries[name] = path.read_text()[-50000:] if path.is_file() else None
            return self.send_json(entries)
        return self.send_json({'error':'Not found'},404)
    def do_POST(self):
        allowed = {f'http://127.0.0.1:{self.server.server_port}', f'http://localhost:{self.server.server_port}'}
        if not self.local_host() or self.headers.get('Origin') not in allowed or self.headers.get_content_type() != 'application/json': return self.send_json({'error':'Local same-origin JSON required'},403)
        if self.path != '/api/compile': return self.send_json({'error':'Not found'},404)
        try:
            n = int(self.headers.get('Content-Length','0'))
            if not 0 < n <= MAX_SOURCE*6: raise ValueError('Request size limit')
            data = json.loads(self.rfile.read(n)); source, mode = data['source'], data['mode']
            if not isinstance(source,str) or mode not in ('analyze','compile','run'): raise ValueError('Invalid request')
            p = subprocess.run([sys.executable,str(ROOT/'studio.py'),'--worker'],input=json.dumps(data),capture_output=True,text=True,timeout=45,cwd=ROOT)
            if p.returncode: raise RuntimeError(p.stderr[-2000:] or 'Worker failed')
            return self.send_json(json.loads(p.stdout))
        except (ValueError, KeyError, TypeError) as e: return self.send_json({'error':str(e)},400)
        except (subprocess.TimeoutExpired, RuntimeError) as e: return self.send_json({'error':str(e)},500)

if __name__ == '__main__':
    if sys.argv[1:] == ['--worker']:
        data = json.load(sys.stdin); print(json.dumps(compile_source(data['source'],data['mode']),ensure_ascii=True)); sys.exit(0)
    parser = argparse.ArgumentParser(description='CMinor Studio local visual workbench'); parser.add_argument('--port',type=int,default=8765); args=parser.parse_args()
    with ThreadingHTTPServer(('127.0.0.1',args.port),Handler) as server:
        print(f'CMinor Studio: http://localhost:{args.port} (Ctrl+C to stop)',flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
