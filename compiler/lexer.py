"""Handwritten scanner for the course-defined C Minor profile.

Study the rules against SRS CM-LEX-001..007. This is an AI-assisted
learning scaffold, not an independently authored student submission.
"""
from dataclasses import dataclass
import re

KEYWORDS = set('int void if else while for break continue return'.split())
RESERVED = set('''alignas alignof auto bool case char const constexpr default do
 double enum extern false float goto inline long nullptr register restrict
 short signed sizeof static static_assert struct switch thread_local true typedef
 typeof typeof_unqual union unsigned volatile _Alignas _Alignof _Atomic _BitInt
 _Bool _Complex _Decimal32 _Decimal64 _Decimal128 _Generic _Imaginary _Noreturn
 _Static_assert _Thread_local'''.split())
SUPPORTED = set('(){};, + - * / % < <= > >= == != ! && || ='.split())
# Separate punctuation characters in the compact list.
SUPPORTED.discard('(){};,')
SUPPORTED.update('(){};,')
UNSUPPORTED = set('''++ -- += -= *= /= %= <<= >>= << >> &= |= ^= -> ...
 & | ^ ~ ? : [ ] . <: :> <% %> %:%: ##'''.split())
OPERATORS = sorted(SUPPORTED | UNSUPPORTED, key=lambda s: (-len(s), s))
IDENT = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
# Consume malformed numeric spellings as a unit, including exponent signs.
NUMBER = re.compile(r'(?:[0-9]|\.[0-9])(?:[eEpP][+-]|[A-Za-z0-9_.\'])*')
VALID_NUMBER = re.compile(r'(?:0|[1-9][0-9]*)\Z')

@dataclass(frozen=True)
class Token:
    kind: str
    text: str
    path: str
    line: int
    column: int

class LexError(Exception):
    def __init__(self, code, path, line, column, message):
        super().__init__(f'{path}:{line}:{column}: error [{code}]: {message}')
        self.code, self.line, self.column = code, line, column

class Lexer:
    def __init__(self, source, path='<input>'):
        self.source = source.replace('\r\n', '\n')
        self.path = path
        self.i, self.line, self.column = 0, 1, 1
        self.line_has_token = False

    def fail(self, code, message, location=None):
        line, column = location or (self.line, self.column)
        raise LexError(code, self.path, line, column, message)

    def advance(self, count=1):
        for c in self.source[self.i:self.i + count]:
            if ord(c) > 127:
                self.fail('LEXICAL_ERROR', 'non-ASCII source character')
            if c == '\n':
                self.line += 1
                self.column = 1
                self.line_has_token = False
            else:
                self.column += 1
            self.i += 1

    def scan(self):
        result = []
        s = self.source
        while self.i < len(s):
            c = s[self.i]
            if ord(c) > 127:
                self.fail('LEXICAL_ERROR', 'non-ASCII source character')
            if c in ' \t\v\f\n':
                self.advance(); continue
            if s.startswith('//', self.i):
                end = s.find('\n', self.i)
                self.advance((len(s) if end == -1 else end) - self.i)
                continue
            if s.startswith('/*', self.i):
                start = (self.line, self.column)
                end = s.find('*/', self.i + 2)
                if end == -1:
                    self.fail('LEXICAL_ERROR', 'unterminated block comment', start)
                self.advance(end + 2 - self.i)
                continue
            if s.startswith('\\\n', self.i):
                self.fail('UNSUPPORTED_LINE_SPLICING', 'source line splicing is disabled')
            if c == '#' or s.startswith('%:', self.i):
                code = 'LEXICAL_ERROR' if self.line_has_token else 'UNSUPPORTED_PREPROCESSING_DIRECTIVE'
                self.fail(code, 'preprocessing syntax is not accepted')
            line, col = self.line, self.column
            match = IDENT.match(s, self.i)
            if match:
                value = match.group()
                if value in RESERVED:
                    self.fail('UNSUPPORTED_FEATURE', f'keyword {value!r} is outside C Minor')
                kind = 'KEYWORD' if value in KEYWORDS else 'IDENTIFIER'
            else:
                match = NUMBER.match(s, self.i)
                if match:
                    value = match.group()
                    if (not VALID_NUMBER.fullmatch(value) or len(value) > 10
                        or int(value) > 2147483647):
                        self.fail('UNSUPPORTED_FEATURE', f'invalid C Minor integer literal {value[:80]!r}')
                    kind = 'INTEGER'
                else:
                    if c in '\"\'':
                        self.fail('UNSUPPORTED_FEATURE', 'string and character literals are outside C Minor')
                    value = next((op for op in OPERATORS if s.startswith(op, self.i)), None)
                    if value in UNSUPPORTED:
                        self.fail('UNSUPPORTED_FEATURE', f'operator or punctuator {value!r} is outside C Minor')
                    if value is None:
                        self.fail('LEXICAL_ERROR', f'unrecognized character {c!r}')
                    kind = 'PUNCTUATION' if value in '(){};,' else 'OPERATOR'
            result.append(Token(kind, value, self.path, line, col))
            self.advance(len(value))
            self.line_has_token = True
        result.append(Token('EOF', '', self.path, self.line, self.column))
        return result
