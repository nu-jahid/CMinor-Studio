import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from compiler.lexer import Lexer
from compiler.parser import Parser
from compiler.semantics import SemanticAnalyzer, SemanticError


def analyze(source):
    tree = Parser(Lexer(source, 'test.cm').scan()).parse()
    return tree, SemanticAnalyzer().analyze(tree)


class SemanticTests(unittest.TestCase):
    def test_valid_programs(self):
        for s in [
            'int main(void){return 0;}',
            'int f(int); int main(void){return f(3);} int f(int x){return x;}',
            'int f(int x){if(x) return f(x-1);return 0;} int main(void){return f(3);}',
            'int a(int); int b(int); int a(int n){if(n)return b(n-1);return 0;} int b(int n){if(n)return a(n-1);return 0;} int main(void){return a(4);}',
            'void f(void){} int main(void){f();(f());return 0;}',
            'void f(void){return;} int main(void){for(f();0;f());return 0;}',
            'int main(void){int x=0; int y; (x)=y=1;return x-y;}',
            'int main(void){for(int i=0;i<2;i=i+1){int i=2;while(i){break;}continue;}return 0;}',
            'int f(int a,int b,int c,int d,int e,int f){return a+b+c+d+e+f;} int main(void){return f(1,2,3,4,5,6);}',
            'int main(void){int x=1;{int x=2;}return x-1;}',
            'int f(void); int f(void){return 0;} int f(void); int main(void){return f();}',
            'int main(void){return 0;}',
        ]:
            with self.subTest(source=s): analyze(s)

    def test_names(self):
        for s in [
            'int main(void){return x;}',
            'int main(void){x=1;int x;return 0;}',
            'int main(void){int x;int x;return 0;}',
            'int f(int x,int x){return x;} int main(void){return 0;}',
            'int f(int x){int x;return 0;} int main(void){return 0;}',
            'int main(void){for(int i=0;i<1;i=i+1);return i;}',
            'int main(void){{int x;}return x;}',
            'int main(void){return f();} int f(void){return 0;}',
            'int f(void); int main(void){return 0;}',
            'int main(void);',
            'int f(void){return 0;}',
            'int main(void){return 0;} int main(void){return 0;}',
            'int f(int x,int x); int main(void){return 0;}',
        ]:
            self.bad(s, 'NAME_ERROR')

    def bad(self, source, code):
        with self.subTest(source=source):
            with self.assertRaises(SemanticError) as cm:
                analyze(source)
            self.assertEqual(cm.exception.code, code)
            self.assertRegex(str(cm.exception), r'test\.cm:\d+:\d+: error')

    def test_types(self):
        for body in ['int x=f();return 0;', 'return f()+1;', 'if(f());return 0;',
                     'int x; x=f();return 0;', '1=2;return 0;', '(1+2)=3;return 0;',
                     'f=1;return 0;', 'return f;', 'return !f();', 'while(f());return 0;']:
            self.bad('void f(void){} int main(void){'+body+'}', 'TYPE_ERROR')
        self.bad('int f(int); void f(int x){} int main(void){return 0;}', 'TYPE_ERROR')
        self.bad('int f(int); int f(void){return 0;} int main(void){return 0;}', 'TYPE_ERROR')
        self.bad('void f(void){} int g(int x){return x;} int main(void){return g(f());}', 'TYPE_ERROR')

    def test_calls(self):
        for s in [
            'int f(int x){return x;} int main(void){return f();}',
            'int f(void){return 0;} int main(void){return f(1);}',
            'int main(void){int x=1;return x();}',
            'int f(void){return 0;} int main(void){int f=1;return f();}',
            'int f(int a,int b,int c,int d,int e,int f,int g){return a;} int main(void){return 0;}',
            'int main(int x){return x;}', 'void main(void){}',
        ]: self.bad(s, 'CALL_ERROR')

    def test_return_rules(self):
        for s in ['int main(void){return;}', 'int main(void){if(1)return 0;}',
                  'int main(void){{return 0;}}', 'int main(void){return 0;;}',
                  'int main(void){}', 'void f(void){return 1;} int main(void){return 0;}',
                  'void f(void){} int main(void){return f();}']:
            self.bad(s, 'RETURN_ERROR')

    def test_loop_control(self):
        for body in ['break;return 0;', 'continue;return 0;', 'while(0);break;return 0;']:
            self.bad('int main(void){'+body+'}', 'CONTROL_FLOW_ERROR')

    def test_shadowing_and_resolution(self):
        _, a = analyze('int main(void){int x=1;{int x=2;x=x+1;}return x;}')
        xs = [s for s in a.symbols if s['name']=='x']
        self.assertEqual(len(xs), 2)
        self.assertNotEqual(xs[0]['scope'], xs[1]['scope'])
        self.assertEqual([r['symbol_id'] for r in a.resolutions], [xs[1]['id'],xs[1]['id'],xs[0]['id']])

    def test_annotations(self):
        t, _ = analyze('int main(void){int x; (x)=2;return x;}')
        items = t.fields['functions'][0].fields['body'].fields['items']
        assignment = items[1].fields['value']
        self.assertEqual(assignment.fields['result_type'], 'int')
        self.assertFalse(assignment.fields['lvalue'])
        self.assertTrue(assignment.fields['target'].fields['lvalue'])
        self.assertEqual(assignment.fields['target'].fields['symbol_id'], items[0].fields['symbol_id'])

    def test_deterministic_symbols(self):
        s = 'int f(int); int f(int n){return n;} int main(void){return f(0);}'
        self.assertEqual(analyze(s)[1].dump_symbols(), analyze(s)[1].dump_symbols())

    def test_minimum_scope_capacity(self):
        s = 'int main(void){' + ''.join(f'int x{i}=0;' for i in range(64)) + '{'*16 + ';' + '}'*16 + 'return x63;}'
        _, a = analyze(s)
        self.assertEqual(len(a.symbols),65)
        s = ''.join(f'int f{i}(void){{return {i};}}' for i in range(31))+'int main(void){return f0();}'
        self.assertEqual(len(analyze(s)[1].symbols),32)

    def test_cli_check_and_errors(self):
        cli = Path(__file__).resolve().parents[1] / 'cminorcc'
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/'test.cm'
            src.write_text('int main(void){return 0;}')
            run = lambda *args: subprocess.run([sys.executable, str(cli), *args, str(src)], capture_output=True, text=True, timeout=5)
            good = run('--check')
            self.assertEqual(good.returncode, 0)
            self.assertEqual(good.stdout,'')
            self.assertFalse(src.with_suffix('.s').exists())
            self.assertIn('"symbols"',run('--dump-symbols').stdout)
            self.assertEqual(run('--check','--dump-symbols').returncode,2)
            src.write_text('int main(void){return x;}')
            bad = run('--check')
            self.assertEqual(bad.returncode,1)
            self.assertIn('NAME_ERROR',bad.stderr)
            self.assertFalse(src.with_suffix('.s').exists())


if __name__ == '__main__': unittest.main()
