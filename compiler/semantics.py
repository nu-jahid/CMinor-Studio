"""M3 learning scaffold: ordered name resolution, scopes and expression typing.
Review and adapt this AI-assisted code under the course's ownership policy.
"""
import json


class SemanticError(Exception):
    def __init__(self, node, code, message):
        self.code = code
        self.token = node.start
        t = self.token
        super().__init__(f'{t.path}:{t.line}:{t.column}: error [{code}]: {message}')


def location(node):
    t = node.start
    return {'path': t.path, 'line': t.line, 'column': t.column}


def location_text(loc):
    return f"{loc['path']}:{loc['line']}:{loc['column']}"


class SemanticAnalyzer:
    """One analysis per instance. AST fields receive stable semantic annotations."""
    def __init__(self):
        self.scopes = []
        self.symbols = []
        self.resolutions = []
        self.stack = []
        self.bindings = {}
        self.return_type = None
        self.loop_depth = 0
        self.push_scope('file', None)

    def fail(self, node, code, message):
        raise SemanticError(node, code, message)

    def push_scope(self, kind, node):
        sid = len(self.scopes)
        self.scopes.append({'id': sid, 'kind': kind,
                            'parent': self.stack[-1] if self.stack else None,
                            'location': location(node) if node else None})
        self.bindings[sid] = {}
        self.stack.append(sid)
        if node is not None:
            node.fields['scope_id'] = sid
        return sid

    def pop_scope(self):
        self.stack.pop()

    def new_symbol(self, name, kind, typ, node, **extra):
        sid = self.stack[-1]
        current = self.bindings[sid]
        if name in current:
            previous = self.symbols[current[name]]
            self.fail(node, 'NAME_ERROR', f'duplicate declaration of {name!r}; previous at {location_text(previous["location"])}')
        record = {'id': len(self.symbols), 'name': name, 'kind': kind,
                  'type': typ, 'scope': sid, 'location': location(node), **extra}
        self.symbols.append(record)
        current[name] = record['id']
        node.fields['symbol_id'] = record['id']
        return record

    def resolve(self, node, name, use):
        for sid in reversed(self.stack):
            if name in self.bindings[sid]:
                record = self.symbols[self.bindings[sid][name]]
                node.fields['symbol_id'] = record['id']
                self.resolutions.append({'name': name, 'use': use, 'scope': self.stack[-1],
                                         'location': location(node), 'symbol_id': record['id'],
                                         'declaration': record['location']})
                return record
        self.fail(node, 'NAME_ERROR', f'undeclared name {name!r}')

    def analyze(self, program):
        # Process externals in source order: a later definition cannot make an
        # earlier call visible unless an earlier prototype already exists.
        for node in program.fields['functions']:
            self.external(node)
        main_id = self.bindings[0].get('main')
        if main_id is None:
            self.fail(program, 'NAME_ERROR', 'missing definition of int main(void)')
        for record in self.symbols:
            if record['kind'] == 'function' and record['definition'] is None:
                node = next(n for n in program.fields['functions'] if n.fields['symbol_id'] == record['id'])
                self.fail(node, 'NAME_ERROR', f'function {record["name"]!r} has no definition in this file')
        return self

    def external(self, node):
        f = node.fields
        name, ret, params = f['name'], f['return_type'], f['params']
        arity = len(params)
        definition = node.kind == 'Function'
        if arity > 6:
            self.fail(node, 'CALL_ERROR', 'functions may have at most six parameters')
        if name == 'main' and (ret != 'int' or arity != 0):
            self.fail(node, 'CALL_ERROR', 'main must have signature int main(void)')
        previous_id = self.bindings[0].get(name)
        if previous_id is None:
            record = self.new_symbol(name, 'function', ret, node,
                                     parameter_types=['int'] * arity,
                                     declarations=[], definition=None)
        else:
            record = self.symbols[previous_id]
            if record['type'] != ret or len(record['parameter_types']) != arity:
                self.fail(node, 'TYPE_ERROR', f'incompatible declaration of {name!r}; previous at {location_text(record["location"])}')
            node.fields['symbol_id'] = previous_id
        if definition and record['definition'] is not None:
            self.fail(node, 'NAME_ERROR', f'duplicate definition of {name!r}; previous at {location_text(record["definition"])}')
        record['declarations'].append(location(node))
        if definition:
            record['definition'] = location(node)
        self.push_scope('function' if definition else 'prototype', node)
        for param in params:
            if param.fields['name'] is not None:
                self.new_symbol(param.fields['name'], 'parameter', 'int', param)
        if definition:
            self.return_type = ret
            body = f['body']
            # Parameters and the outermost function block share one scope.
            body.fields['scope_id'] = self.stack[-1]
            for item in body.fields['items']:
                self.statement(item)
            items = body.fields['items']
            if ret == 'int' and (not items or items[-1].kind != 'Return' or items[-1].fields['value'] is None):
                self.fail(body, 'RETURN_ERROR', 'int function must end with an explicit top-level return expression')
            self.return_type = None
        self.pop_scope()

    def require_int(self, node):
        typ, _ = self.expression(node)
        if typ != 'int':
            self.fail(node, 'TYPE_ERROR', 'int value required; void expression is not a value')

    def expression(self, node):
        f, k = node.fields, node.kind
        typ, lvalue = 'int', False
        if k == 'Integer':
            pass
        elif k == 'Identifier':
            record = self.resolve(node, f['name'], 'variable')
            if record['kind'] == 'function':
                self.fail(node, 'TYPE_ERROR', 'function name is not an int object; use a direct call')
            lvalue = True
        elif k == 'Group':
            typ, lvalue = self.expression(f['value'])
            if 'symbol_id' in f['value'].fields:
                f['symbol_id'] = f['value'].fields['symbol_id']
        elif k == 'Unary':
            self.require_int(f['operand'])
        elif k == 'Binary':
            self.require_int(f['left'])
            self.require_int(f['right'])
        elif k == 'Assign':
            target_type, target_lvalue = self.expression(f['target'])
            if target_type != 'int' or not target_lvalue:
                self.fail(f['target'], 'TYPE_ERROR', 'assignment target must be a modifiable int identifier')
            self.require_int(f['value'])
        elif k == 'Call':
            record = self.resolve(node, f['name'], 'call')
            if record['kind'] != 'function':
                self.fail(node, 'CALL_ERROR', f'{f["name"]!r} is not a function')
            expected = len(record['parameter_types'])
            if len(f['args']) != expected:
                self.fail(node, 'CALL_ERROR', f'{f["name"]!r} expects {expected} arguments, got {len(f["args"])}')
            for arg in f['args']:
                self.require_int(arg)
            typ = record['type']
        else:
            raise AssertionError(f'unknown expression kind: {k}')
        f['result_type'] = typ
        f['lvalue'] = lvalue
        return typ, lvalue

    def statement(self, node):
        f, k = node.fields, node.kind
        if k == 'Block':
            self.push_scope('block', node)
            for item in f['items']:
                self.statement(item)
            self.pop_scope()
        elif k == 'Local':
            self.new_symbol(f['name'], 'local', 'int', node)
            if f['init'] is not None:
                self.require_int(f['init'])
        elif k == 'ExpressionStatement':
            self.expression(f['value'])  # discarded void is permitted
        elif k == 'Empty':
            pass
        elif k == 'If':
            self.require_int(f['condition'])
            self.statement(f['then'])
            if f['otherwise'] is not None:
                self.statement(f['otherwise'])
        elif k == 'While':
            self.require_int(f['condition'])
            self.loop_depth += 1
            self.statement(f['body'])
            self.loop_depth -= 1
        elif k == 'For':
            self.push_scope('for', node)
            if f['init'] is not None:
                if f['init'].kind == 'Local':
                    self.statement(f['init'])
                else:
                    self.expression(f['init'])
            if f['condition'] is not None:
                self.require_int(f['condition'])
            if f['update'] is not None:
                self.expression(f['update'])
            self.loop_depth += 1
            self.statement(f['body'])
            self.loop_depth -= 1
            self.pop_scope()
        elif k in ('Break', 'Continue'):
            if self.loop_depth == 0:
                self.fail(node, 'CONTROL_FLOW_ERROR', f'{k.lower()} is only allowed inside a loop')
        elif k == 'Return':
            value = f['value']
            if self.return_type == 'void':
                if value is not None:
                    self.fail(node, 'RETURN_ERROR', 'void function must use return without a value')
            else:
                if value is None:
                    self.fail(node, 'RETURN_ERROR', 'int function must return an int expression')
                typ, _ = self.expression(value)
                if typ != 'int':
                    self.fail(value, 'RETURN_ERROR', 'int function cannot return void')
        else:
            raise AssertionError(f'unknown statement kind: {k}')

    def to_dict(self):
        return {'scopes': self.scopes, 'symbols': self.symbols, 'resolutions': self.resolutions}

    def dump_symbols(self):
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=True)
