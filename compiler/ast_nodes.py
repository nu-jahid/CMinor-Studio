"""Stage M2: source-located AST. AI-assisted scaffold; review before submission."""
from dataclasses import dataclass
from compiler.lexer import Token


@dataclass
class Node:
    kind: str
    start: Token
    end: Token
    fields: dict

    def to_dict(self):
        def convert(value):
            if isinstance(value, Node):
                return value.to_dict()
            if isinstance(value, list):
                return [convert(x) for x in value]
            return value
        return {'kind': self.kind, 'span': {
            'path': self.start.path,
            'start': [self.start.line, self.start.column],
            'end': [self.end.line, self.end.column + len(self.end.text)]},
            **{key: convert(value) for key, value in self.fields.items()}}


def dump_ast(node):
    """Readable deterministic tree. End columns are exclusive."""
    lines = []
    def walk(value, depth=0, label=''):
        indent = '  ' * depth
        if isinstance(value, Node):
            lines.append(f'{indent}{label}{value.kind} [{value.start.line}:{value.start.column}-{value.end.line}:{value.end.column + len(value.end.text)}]')
            for key, item in value.fields.items():
                walk(item, depth + 1, key + ': ')
        elif isinstance(value, list):
            lines.append(f'{indent}{label}[{len(value)}]')
            for item in value:
                walk(item, depth + 1)
        else:
            lines.append(f'{indent}{label}{value!r}')
    walk(node)
    return '\n'.join(lines)
