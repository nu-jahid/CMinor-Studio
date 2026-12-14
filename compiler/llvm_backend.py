"""M5: translate only student IR to textual LLVM IR (opaque pointers)."""

ARITHMETIC = {'add':'add', 'subtract':'sub', 'multiply':'mul', 'divide':'sdiv', 'remainder':'srem'}
COMPARE = {'less':'slt', 'less_equal':'sle', 'greater':'sgt', 'greater_equal':'sge', 'equal':'eq', 'not_equal':'ne'}

class LLVMLowering:
    def lower(self, program):
        # Internal source names are mangled to avoid conflicts with system startup.
        self.names = {f.symbol_id: ('main' if f.name == 'main' else f'cm.fn.{f.symbol_id}') for f in program.functions}
        self.lines = ['target triple = "x86_64-pc-linux-gnu"', '']
        for f in program.functions:
            self.function(f)
        return '\n'.join(self.lines) + '\n'

    def out(self, text):
        self.lines.append('  ' + text)

    def function(self, f):
        self.aux_count = 0
        self.values = {}
        ret = 'i32' if f.return_type == 'int' else 'void'
        params = ', '.join(f'i32 %arg{i}' for i in range(len(f.parameters)))
        linkage = '' if f.name == 'main' else 'internal '
        self.lines.append(f'define {linkage}{ret} @{self.names[f.symbol_id]}({params}) {{')
        for index, block in enumerate(f.blocks):
            self.lines.append(block.label + ':')
            if index == 0:
                for slot in f.slots:
                    self.out(f'%{slot} = alloca i32, align 4')
                for i, slot in enumerate(f.parameters):
                    self.out(f'store i32 %arg{i}, ptr %{slot}, align 4')
            for instruction in block.instructions:
                self.instruction(instruction)
        self.lines.extend(['}', ''])

    def aux(self):
        self.aux_count += 1
        return f'%aux{self.aux_count}'

    def instruction(self, i):
        op, a, d = i.op, i.args, i.dest
        if op == 'constant':
            self.values[d] = str(a[0])
            return
        dst = '%' + d if d else None
        def v(name): return self.values[name]
        if op == 'read': self.out(f'{dst} = load i32, ptr %{a[0]}, align 4')
        elif op == 'write': self.out(f'store i32 {v(a[1])}, ptr %{a[0]}, align 4')
        elif op in ARITHMETIC: self.out(f'{dst} = {ARITHMETIC[op]} i32 {v(a[0])}, {v(a[1])}')
        elif op == 'positive':
            self.values[d] = v(a[0]); return
        elif op == 'negate': self.out(f'{dst} = sub i32 0, {v(a[0])}')
        elif op in COMPARE or op in ('truth', 'not'):
            bit = self.aux()
            pred = COMPARE.get(op, 'ne' if op == 'truth' else 'eq')
            rhs = v(a[1]) if op in COMPARE else '0'
            self.out(f'{bit} = icmp {pred} i32 {v(a[0])}, {rhs}')
            self.out(f'{dst} = zext i1 {bit} to i32')
        elif op == 'jump': self.out(f'br label %{a[0]}')
        elif op == 'branch':
            bit = self.aux()
            self.out(f'{bit} = icmp ne i32 {v(a[0])}, 0')
            self.out(f'br i1 {bit}, label %{a[1]}, label %{a[2]}')
        elif op == 'call':
            args = ', '.join(f'i32 {v(x)}' for x in a[1:])
            self.out((f'{dst} = call i32' if d else 'call void') + f' @{self.names[a[0]]}({args})')
        elif op == 'return': self.out(f'ret i32 {v(a[0])}' if a else 'ret void')
        else: raise AssertionError(op)
        if d:
            self.values[d] = dst
