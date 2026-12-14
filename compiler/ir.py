"""M4: independent, storage-based three-address IR with explicit basic blocks.
AI-assisted teaching scaffold. No LLVM-specific instructions or types here.
"""
from dataclasses import dataclass, field

@dataclass(frozen=True)
class Instruction:
    op: str
    args: tuple = ()
    dest: str | None = None

    def __str__(self):
        operands = ', '.join(str(a) for a in self.args)
        return (f'{self.dest} = ' if self.dest else '') + self.op + (' ' + operands if operands else '')

@dataclass
class Block:
    label: str
    instructions: list[Instruction] = field(default_factory=list)

    @property
    def terminated(self):
        return bool(self.instructions and self.instructions[-1].op in ('jump', 'branch', 'return'))

@dataclass
class FunctionIR:
    name: str
    symbol_id: int
    return_type: str
    parameters: list[str]
    slots: dict[str, str] = field(default_factory=dict)
    blocks: list[Block] = field(default_factory=list)

@dataclass
class ProgramIR:
    functions: list[FunctionIR]

    def dump(self):
        lines = []
        for f in self.functions:
            lines.append(f'function {f.name}({", ".join(f.parameters)}) -> {f.return_type} [symbol {f.symbol_id}]')
            for slot, name in f.slots.items():
                lines.append(f'  slot {slot}: {name}')
            for b in f.blocks:
                lines.append(b.label + ':')
                lines.extend('  ' + str(i) for i in b.instructions)
            lines.extend(['end function', ''])
        return '\n'.join(lines).rstrip()
