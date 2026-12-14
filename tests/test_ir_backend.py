"""M4/M5 regression suite. Native tests use the approved llc -> gcc path only."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantics import SemanticAnalyzer
from compiler.ir_builder import IRBuilder
from compiler.llvm_backend import LLVMLowering

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'cminorcc'

# All tests use defined C Minor behavior. Nonzero expected exit demonstrates
# that the native test runner compares the actual program result.
CASES = {
    'demo': ((ROOT / 'examples/demo.cm').read_text(), 0),
    'precedence': ('int main(void){int a=10;int/**/b=2;return a+b*3-16;}', 0),
    'factorial': ('int fact(int);int main(void){return fact(5)-120;}int fact(int n){if(n<=1)return 1;return n*fact(n-1);}', 0),
    'mutual': ('int odd(int);int even(int x){if(x==0)return 1;return odd(x-1);}int odd(int x){if(x==0)return 0;return even(x-1);}int main(void){return even(8)-1;}', 0),
    'void_calls': ('void noop(void){} void other(void){noop();return;} int main(void){other();(noop());return 0;}', 0),
    'six_args': ('int add(int a,int b,int c,int d,int e,int f){return a+b+c+d+e+f;}int main(void){return add(1,2,3,4,5,6)-21;}', 0),
    'shadow_continue': ('int main(void){int sum=0;for(int i=1;i<=5;i=i+1){if(i==3)continue;{int sum=9;sum=sum+1;}sum=sum+i;}return sum-12;}', 0),
    'short_circuit': ('int main(void){int x=0;int a=0&&(x=1);int b=1||(x=2);if(a||!b)return 1;return x;}', 0),
    'nested_logic': ('int main(void){int x=1;int y=0;int r=(x&&(y=3))&&((y==3)|| (y=9));return (r-1)+(y-3);}', 0),
    'sequenced_binary': ('int main(void){int x=1;int y=x+(x=2);if(y!=3)return 1;return x-2;}', 0),
    'sequenced_args': ('int f(int a,int b){return 10*a+b;}int main(void){int x=1;return f(x,x=2)-12;}', 0),
    'assign_chain': ('int main(void){int x;int y;(x)=y=4;return x+y-8;}', 0),
    'signed': ('int main(void){if(-7/3!=-2)return 1;if(-7%3!=-1)return 2;if(7%-3!=1)return 3;if(-5>=-2)return 4;return 0;}', 0),
    'bool': ('int main(void){return (3<4)+(3<=3)+(5>2)+(5>=5)+(2==2)+(2!=3)+!0+!!3+(3&&4)+(0||4)-10;}', 0),
    'for_omissions': ('int main(void){int x=0;for(;;){x=x+1;if(x==4)break;}for(;x<6;)x=x+1;for(x=0;;x=x+1)if(x==2)break;return x-2;}', 0),
    'while_continue': ('int main(void){int i=0;int s=0;while(i<5){i=i+1;if(i==3)continue;s=s+i;}return s-12;}', 0),
    'nested_loops': ('int main(void){int s=0;for(int i=0;i<4;i=i+1){int j=0;while(j<5){j=j+1;if(j==2)continue;if(j==4)break;s=s+1;}}return s-8;}', 0),
    'early_returns': ('int f(int x){if(x)return 8;else return 9;int y=2;return y;}int main(void){return f(0)+f(1)-17;}', 0),
    'void_loop_clauses': ('void f(void){}int main(void){for(f();0;f());return 0;}', 0),
    'nonzero_exit': ('int main(void){return 30;}', 30),
    'int_min_computed': ('int main(void){int x=-2147483647-1;return x/2+1073741824;}', 0),
    'call_mangled': ('int _start(void){return 5;}int exit(int a){return a;}int main(void){return exit(_start())-5;}', 0),
}

def build(source):
    ast = Parser(Lexer(source, 'test.cm').scan()).parse()
    SemanticAnalyzer().analyze(ast)
    return IRBuilder().build(ast)

class IRTests(unittest.TestCase):
    def test_all_cases_lower(self):
        for name, (source, _) in CASES.items():
            with self.subTest(case=name):
                ir = build(source)
                self.assertIn('define i32 @main()', LLVMLowering().lower(ir))
                self.assertEqual(ir.dump(), build(source).dump())
                for f in ir.functions:
                    labels = {b.label for b in f.blocks}
                    self.assertEqual(len(labels), len(f.blocks))
                    self.assertEqual(f.blocks[0].label, 'entry')
                    for b in f.blocks:
                        self.assertTrue(b.terminated)
                        for i in b.instructions[:-1]:
                            self.assertNotIn(i.op, ('jump','branch','return'))
                        term = b.instructions[-1]
                        if term.op == 'jump': self.assertIn(term.args[0], labels)
                        if term.op == 'branch': self.assertTrue(set(term.args[1:]) <= labels)

    def test_sequencing(self):
        f = build(CASES['sequenced_binary'][0]).functions[0]
        ins = f.blocks[0].instructions
        read = next(i for i, x in enumerate(ins) if x.op == 'read')
        write = next(i for i, x in enumerate(ins) if x.op == 'write' and i > read)
        add = next(i for i, x in enumerate(ins) if x.op == 'add')
        self.assertLess(read, write); self.assertLess(write, add)
        self.assertEqual(ins[add].args[0], ins[read].dest)

    def test_short_circuit_blocks(self):
        f = build(CASES['short_circuit'][0]).functions[0]
        self.assertEqual(sum(s.startswith('h') for s in f.slots), 3)
        self.assertEqual(sum(b.label.startswith('logic.rhs') for b in f.blocks), 3)

    def test_llvm_signed_ops(self):
        llvm = LLVMLowering().lower(build(CASES['signed'][0]))
        for op in ('sdiv i32', 'srem i32', 'icmp sge', 'zext i1', 'br i1'):
            self.assertIn(op, llvm)

class DriverTests(unittest.TestCase):
    def run_cli(self, *args, env=None):
        return subprocess.run([sys.executable, str(CLI), *map(str,args)], capture_output=True, text=True, timeout=5, env=env)

    def test_dump_emit_and_options(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'test.cm'; p.write_text(CASES['demo'][0])
            ir = self.run_cli('--dump-ir', p)
            self.assertEqual(ir.returncode,0,ir.stderr); self.assertIn('loop.update', ir.stdout)
            llvm = self.run_cli('--emit-backend-ir', p)
            self.assertEqual(llvm.returncode,0,llvm.stderr); self.assertIn('define i32 @main()', llvm.stdout)
            ll = p.with_suffix('.ll')
            self.assertEqual(self.run_cli('--emit-backend-ir',p,'-o',ll).returncode,0)
            self.assertEqual(ll.read_text(),llvm.stdout)
            self.assertFalse(p.with_suffix('.s').exists())
            self.assertEqual(self.run_cli('--backend=qbe',p).returncode,2)
            self.assertEqual(self.run_cli('--dump-ir',p,'-o',ll).returncode,2)
            self.assertEqual(self.run_cli().returncode,2)
            self.assertIn('COMMAND_ERROR',self.run_cli().stderr)

    def test_source_error_preserves_assembly(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'test.cm'; p.write_text('int main(void){return missing;}')
            asm = p.with_suffix('.s'); asm.write_text('old assembly')
            r = self.run_cli(p)
            self.assertEqual(r.returncode,1); self.assertIn('NAME_ERROR',r.stderr)
            self.assertEqual(asm.read_text(),'old assembly')
            asm.unlink(); self.assertEqual(self.run_cli(p).returncode,1); self.assertFalse(asm.exists())

    def test_missing_backend_preserves_assembly(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'test.cm'; p.write_text('int main(void){return 0;}')
            asm = p.with_suffix('.s'); asm.write_text('old assembly')
            r = self.run_cli(p, env={**os.environ,'PATH':d})
            self.assertEqual(r.returncode,1); self.assertIn('BACKEND_ERROR',r.stderr)
            self.assertEqual(asm.read_text(),'old assembly')
            self.assertEqual(sorted(x.name for x in Path(d).iterdir()),['test.cm','test.s'])
            self.assertEqual(self.run_cli('--check',p,env={**os.environ,'PATH':d}).returncode,0)

@unittest.skipUnless(shutil.which('llc') and shutil.which('gcc'), 'requires approved native tools llc and gcc')
class NativeTests(unittest.TestCase):
    def test_native_cases(self):
        with tempfile.TemporaryDirectory() as d:
            for name,(source, expected) in CASES.items():
                with self.subTest(case=name):
                    p = Path(d)/(name+'.cm'); p.write_text(source)
                    s,o,exe = p.with_suffix('.s'),p.with_suffix('.o'),p.with_suffix('')
                    for args in ([sys.executable,str(CLI),str(p)], ['gcc','-c',str(s),'-o',str(o)], ['gcc','-no-pie',str(o),'-o',str(exe)]):
                        result = subprocess.run(args,capture_output=True,text=True,timeout=5)
                        self.assertEqual(result.returncode,0,f'{args}: {result.stderr}')
                    result = subprocess.run([str(exe)],capture_output=True,timeout=5)
                    self.assertEqual(result.returncode,expected)
                    print(f'  native {name}: exit={result.returncode}, expected={expected}',flush=True)

if __name__ == '__main__': unittest.main()
