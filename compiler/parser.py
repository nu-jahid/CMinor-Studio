"""Handwritten recursive-descent parser for SRS Appendix A.
AI-assisted learning scaffold. No semantic checks or backend translation here.
"""
from compiler.ast_nodes import Node


class ParseError(Exception):
    def __init__(self, token, message, code='SYNTAX_ERROR'):
        self.code = code
        self.token = token
        super().__init__(f'{token.path}:{token.line}:{token.column}: error [{code}]: {message}')


class Parser:
    # Ordered from weakest to strongest binding. Assignment is separate.
    LEVELS = ({'||'}, {'&&'}, {'==', '!='}, {'<', '<=', '>', '>='},
              {'+', '-'}, {'*', '/', '%'})

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    @property
    def current(self):
        return self.tokens[self.pos]

    def at(self, text):
        return self.current.text == text and self.current.kind != 'EOF'

    def take(self):
        token = self.current
        if token.kind != 'EOF':
            self.pos += 1
        return token

    def match(self, text):
        if self.at(text):
            return self.take()
        return None

    def expect(self, text):
        if not self.at(text):
            raise ParseError(self.current, f'expected {text!r}, found {self.current.text or "end of file"!r}')
        return self.take()

    def identifier(self):
        if self.at('*'):
            raise ParseError(self.current, 'pointer declarators are outside C Minor', 'UNSUPPORTED_FEATURE')
        if self.current.kind != 'IDENTIFIER':
            raise ParseError(self.current, 'expected identifier')
        return self.take()

    def node(self, kind, start, **fields):
        end = self.tokens[max(0, self.pos - 1)]
        return Node(kind, start, end, fields)

    def parse(self):
        start = self.current
        functions = []
        while self.current.kind != 'EOF':
            functions.append(self.external())
        return Node('Program', start, self.current, {'functions': functions})

    def external(self):
        start = self.current
        if start.text not in ('int', 'void'):
            raise ParseError(start, 'expected function return type int or void')
        self.take()
        name = self.identifier()
        if not self.at('('):
            raise ParseError(self.current, 'only function declarations and definitions are allowed at file scope', 'UNSUPPORTED_FEATURE')
        self.expect('(')
        params = []
        if self.match('void'):
            pass
        else:
            if self.at(')'):
                raise ParseError(self.current, 'use (void) for an empty parameter list', 'UNSUPPORTED_FEATURE')
            while True:
                pstart = self.expect('int')
                pname = self.identifier() if self.current.kind == 'IDENTIFIER' or self.at('*') else None
                params.append(self.node('Parameter', pstart, name=pname.text if pname else None, type='int'))
                if not self.match(','):
                    break
        self.expect(')')
        if self.match(';'):
            return self.node('Prototype', start, name=name.text, return_type=start.text, params=params)
        if not self.at('{'):
            raise ParseError(self.current, 'expected ; or function body')
        for param in params:
            if param.fields['name'] is None:
                raise ParseError(param.start, 'function definition parameters require names')
        body = self.block()
        return self.node('Function', start, name=name.text, return_type=start.text, params=params, body=body)

    def block(self):
        start = self.expect('{')
        items = []
        while not self.at('}'):
            if self.current.kind == 'EOF':
                raise ParseError(self.current, 'expected } before end of file')
            items.append(self.local() if self.at('int') else self.statement())
        self.expect('}')
        return self.node('Block', start, items=items)

    def local(self):
        start = self.expect('int')
        name = self.identifier()
        init = self.expression() if self.match('=') else None
        if self.at(','):
            raise ParseError(self.current, 'declare one local per declaration', 'UNSUPPORTED_FEATURE')
        self.expect(';')
        return self.node('Local', start, name=name.text, type='int', init=init)

    def statement(self):
        start = self.current
        if self.at('{'):
            return self.block()
        if self.match(';'):
            return self.node('Empty', start)
        if self.match('if'):
            self.expect('(')
            cond = self.expression()
            self.expect(')')
            yes = self.statement()
            no = self.statement() if self.match('else') else None
            return self.node('If', start, condition=cond, then=yes, otherwise=no)
        if self.match('while'):
            self.expect('(')
            cond = self.expression()
            self.expect(')')
            return self.node('While', start, condition=cond, body=self.statement())
        if self.match('for'):
            self.expect('(')
            if self.at('int'):
                init = self.local()
            else:
                init = None if self.at(';') else self.expression()
                self.expect(';')
            cond = None if self.at(';') else self.expression()
            self.expect(';')
            update = None if self.at(')') else self.expression()
            self.expect(')')
            return self.node('For', start, init=init, condition=cond, update=update, body=self.statement())
        if self.match('break'):
            self.expect(';')
            return self.node('Break', start)
        if self.match('continue'):
            self.expect(';')
            return self.node('Continue', start)
        if self.match('return'):
            value = None if self.at(';') else self.expression()
            self.expect(';')
            return self.node('Return', start, value=value)
        value = self.expression()
        self.expect(';')
        return self.node('ExpressionStatement', start, value=value)

    def expression(self):
        left = self.binary(0)
        if self.match('='):
            right = self.expression()
            return self.node('Assign', left.start, target=left, value=right)
        return left

    def binary(self, level):
        if level == len(self.LEVELS):
            return self.unary()
        left = self.binary(level + 1)
        while self.current.text in self.LEVELS[level]:
            op = self.take().text
            right = self.binary(level + 1)
            left = self.node('Binary', left.start, op=op, left=left, right=right)
        return left

    def unary(self):
        if self.current.text in ('+', '-', '!'):
            start = self.take()
            return self.node('Unary', start, op=start.text, operand=self.unary())
        return self.primary()

    def primary(self):
        start = self.current
        if start.kind == 'INTEGER':
            self.take()
            return self.node('Integer', start, value=int(start.text))
        if start.kind == 'IDENTIFIER':
            self.take()
            if self.match('('):
                args = []
                if not self.at(')'):
                    args.append(self.expression())
                    while self.match(','):
                        args.append(self.expression())
                self.expect(')')
                return self.node('Call', start, name=start.text, args=args)
            return self.node('Identifier', start, name=start.text)
        if self.match('('):
            if self.current.text in ('int', 'void'):
                raise ParseError(self.current, 'casts are outside C Minor', 'UNSUPPORTED_FEATURE')
            value = self.expression()
            self.expect(')')
            return self.node('Group', start, value=value)
        raise ParseError(start, f'expected expression, found {start.text or "end of file"!r}')
