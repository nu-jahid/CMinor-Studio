import unittest
from compiler.lexer import Lexer
from compiler.parser import Parser, ParseError
from compiler.ast_nodes import dump_ast


def parse(s):
    return Parser(Lexer(s).scan()).parse()


def expr(s):
    return parse('int main(void) { return ' + s + '; }').fields['functions'][0].fields['body'].fields['items'][0].fields['value']


class ParserTests(unittest.TestCase):
    def test_precedence(self):
        n = expr('1 + 2 * 3')
        self.assertEqual(n.fields['op'], '+')
        self.assertEqual(n.fields['right'].fields['op'], '*')
        n = expr('1 || 2 && 3 == 4 < 5 + 6 * -7')
        for op in ('||', '&&', '==', '<', '+', '*'):
            self.assertEqual(n.fields['op'], op)
            n = n.fields['right']
        self.assertEqual(n.kind, 'Unary')

    def test_associativity(self):
        self.assertEqual(expr('a-b-c').fields['left'].fields['op'], '-')
        self.assertEqual(expr('a=b=c').fields['value'].kind, 'Assign')

    def test_group_and_span(self):
        n = expr('(1+2)*3')
        self.assertEqual(n.fields['left'].kind, 'Group')
        self.assertEqual(n.fields['left'].start.text, '(')
        self.assertEqual(n.fields['left'].end.text, ')')
        self.assertEqual(n.to_dict()['span']['start'], [1, 25])

    def test_dangling_else(self):
        n = parse('int main(void){if(1)if(0);else;return 0;}').fields['functions'][0].fields['body'].fields['items'][0]
        self.assertIsNone(n.fields['otherwise'])
        self.assertEqual(n.fields['then'].fields['otherwise'].kind, 'Empty')

    def test_prototypes(self):
        p = parse('int f(int, int b); int f(int a,int b){return a+b;} int main(void){return f(1,2);}')
        f = p.fields['functions']
        self.assertEqual([n.kind for n in f], ['Prototype','Function','Function'])
        self.assertIsNone(f[0].fields['params'][0].fields['name'])

    def test_valid_forms(self):
        for s in [
            'void f(void){return;} int main(void){f();return 0;}',
            'int main(void){int x; x=1; while(x){break;continue;}return x;}',
            'int main(void){for(;;)break;return 0;}',
            'int main(void){int x=0;for(x=0;x<2;x=x+1){}return 0;}',
            'int main(void){for(int i=0;i<3;i=i+1)if(i)continue;return 0;}',
            'int main(void){if(1){int x=1;}else;return +!(-1);}',
            'int main(void){return (1)=2;}', # syntax allows; semantics must reject
            'int f(int a,int b,int c,int d,int e,int f){return a;} int main(void){return f(1,2,3,4,5,6);}',
        ]:
            with self.subTest(source=s):
                self.assertEqual(parse(s).kind, 'Program')

    def test_invalid_forms(self):
        for s in [
            'int main(){return 0;}', 'int main(void){return 0}',
            'int main(void){if(1)int x;return 0;}', 'int x;',
            'int *f(void);', 'int f(int){return 0;}',
            'int main(void){int x,y;return 0;}',
            'int main(void){return (int)2;}', 'int main(void){',
            'int main(void){return f(1,);}', 'int main(void){return 1,2;}',
            'int main(void){for(;; {} return 0;}',
        ]:
            with self.subTest(source=s):
                with self.assertRaises(ParseError):
                    parse(s)

    def test_nesting_minimum(self):
        parse('int main(void){' + '{'*16 + ';' + '}'*16 + 'return ' + '('*16 + '0' + ')'*16 + ';}')

    def test_deterministic_dump(self):
        s = 'int main(void){return 1+2*3;}'
        self.assertEqual(dump_ast(parse(s)), dump_ast(parse(s)))


if __name__ == '__main__':
    unittest.main()
