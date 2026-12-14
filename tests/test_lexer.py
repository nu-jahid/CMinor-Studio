import unittest
from compiler.lexer import Lexer, LexError

class LexerTests(unittest.TestCase):
    def texts(self, source):
        return [t.text for t in Lexer(source).scan() if t.kind != 'EOF']

    def test_valid(self):
        cases = [
            ('int main(void) { return 0; }', ['int','main','(','void',')','{','return','0',';','}']),
            ('a/**/b', ['a','b']), ('// #include\nint', ['int']),
            ('/* %:define */ int', ['int']), ('a<=b && c!=d || !e', ['a','<=','b','&&','c','!=','d','||','!','e']),
            ('0 2147483647 -1', ['0','2147483647','-','1']), ('// at EOF', []),
            ('\t\v\f x\r\ny', ['x','y']), ('int _x2;', ['int','_x2',';']),
            ('// \\\nint', ['int']),
        ]
        for source, expected in cases:
            with self.subTest(source=source): self.assertEqual(self.texts(source), expected)

    def test_locations(self):
        tokens = Lexer('/* a\r\nb */\tint\r\nx').scan()
        self.assertEqual([(t.line, t.column) for t in tokens], [(2,6),(3,1),(3,2)])

    def test_errors(self):
        cases = [
            ('#include <x>', 'UNSUPPORTED_PREPROCESSING_DIRECTIVE'),
            ('/* comment */ %:define X 2', 'UNSUPPORTED_PREPROCESSING_DIRECTIVE'),
            ('int #', 'LEXICAL_ERROR'), ('/*', 'LEXICAL_ERROR'),
            ('\\\n', 'UNSUPPORTED_LINE_SPLICING'), ('\\\r\n', 'UNSUPPORTED_LINE_SPLICING'),
            ('é', 'LEXICAL_ERROR'), ('@', 'LEXICAL_ERROR'),
            *[(x, 'UNSUPPORTED_FEATURE') for x in ['00','012','0x10','0b10','4u','1.0','2147483648','1e+2','.5','++','--','+=','<<','?','[','float','bool','"x"',"'x'"]],
        ]
        for source, code in cases:
            with self.subTest(source=source):
                with self.assertRaises(LexError) as ctx: Lexer(source).scan()
                self.assertEqual(ctx.exception.code, code)

if __name__ == '__main__': unittest.main()
