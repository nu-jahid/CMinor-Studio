"""M4: annotated AST to independent three-address instructions and control flow."""
from compiler.ir import Instruction, Block, FunctionIR, ProgramIR

class IRBuilder:
    def build(self, program):
        return ProgramIR([self.function(n) for n in program.fields['functions'] if n.kind == 'Function'])

    def function(self, node):
        f = node.fields
        params = [self.slot_name(p.fields['symbol_id']) for p in f['params']]
        self.fn = FunctionIR(f['name'], f['symbol_id'], f['return_type'], params)
        self.temp_count = self.label_count = self.hidden_count = 0
        self.loops = []
        self.block = None
        for p, slot in zip(f['params'], params):
            self.fn.slots[slot] = p.fields['name'] + ' (parameter)'
        self.start('entry')
        self.statement(f['body'])
        if not self.block.terminated:
            # Only void functions may fall through after semantic validation.
            assert self.fn.return_type == 'void'
            self.emit('return')
        return self.fn

    @staticmethod
    def slot_name(symbol_id):
        return f'v{symbol_id}'

    def label(self, hint):
        self.label_count += 1
        return f'{hint}.{self.label_count}'

    def start(self, label):
        assert self.block is None or self.block.terminated
        self.block = Block(label)
        self.fn.blocks.append(self.block)

    def emit(self, op, *args, dest=None):
        assert not self.block.terminated
        self.block.instructions.append(Instruction(op, args, dest))
        return dest

    def value(self, op, *args):
        self.temp_count += 1
        return self.emit(op, *args, dest=f't{self.temp_count}')

    def jump(self, label):
        if not self.block.terminated:
            self.emit('jump', label)

    def expression(self, node):
        f, k = node.fields, node.kind
        if k == 'Integer':
            return self.value('constant', f['value'])
        if k == 'Identifier':
            # Snapshot before later side effects (e.g. x + (x = 2)).
            return self.value('read', self.slot_name(f['symbol_id']))
        if k == 'Group':
            return self.expression(f['value'])
        if k == 'Assign':
            val = self.expression(f['value'])
            self.emit('write', self.slot_name(f['target'].fields['symbol_id']), val)
            return val
        if k == 'Unary':
            val = self.expression(f['operand'])
            return self.value({'+':'positive', '-':'negate', '!':'not'}[f['op']], val)
        if k == 'Binary':
            if f['op'] in ('&&', '||'):
                return self.logical(f)
            left = self.expression(f['left'])
            right = self.expression(f['right'])
            op = {'+':'add', '-':'subtract', '*':'multiply', '/':'divide', '%':'remainder',
                  '<':'less', '<=':'less_equal', '>':'greater', '>=':'greater_equal',
                  '==':'equal', '!=':'not_equal'}[f['op']]
            return self.value(op, left, right)
        if k == 'Call':
            args = [self.expression(a) for a in f['args']]
            if f['result_type'] == 'void':
                self.emit('call', f['symbol_id'], *args)
                return None
            return self.value('call', f['symbol_id'], *args)
        raise AssertionError(k)

    def logical(self, f):
        # Internal result slot joins the two paths without a phi instruction.
        self.hidden_count += 1
        slot = f'h{self.hidden_count}'
        self.fn.slots[slot] = 'short-circuit result'
        rhs, skip, join = (self.label(s) for s in ('logic.rhs', 'logic.skip', 'logic.join'))
        left = self.expression(f['left'])
        is_and = f['op'] == '&&'
        self.emit('branch', left, rhs if is_and else skip, skip if is_and else rhs)
        self.start(skip)
        self.emit('write', slot, self.value('constant', 0 if is_and else 1))
        self.jump(join)
        self.start(rhs)
        right = self.expression(f['right'])
        self.emit('write', slot, self.value('truth', right))
        self.jump(join)
        self.start(join)
        return self.value('read', slot)

    def statement(self, node):
        f, k = node.fields, node.kind
        if self.block.terminated:
            # Keep an explicit (unreachable) block for subsequent source items;
            # semantic analysis has already checked those items.
            self.start(self.label('unreachable'))
        if k == 'Block':
            for item in f['items']:
                self.statement(item)
        elif k == 'Local':
            slot = self.slot_name(f['symbol_id'])
            self.fn.slots[slot] = f['name']
            if f['init'] is not None:
                self.emit('write', slot, self.expression(f['init']))
        elif k == 'ExpressionStatement':
            self.expression(f['value'])
        elif k == 'Empty':
            pass
        elif k == 'Return':
            if f['value'] is None:
                self.emit('return')
            else:
                self.emit('return', self.expression(f['value']))
        elif k == 'If':
            yes, no, end = (self.label(s) for s in ('if.then', 'if.else', 'if.end'))
            cond = self.expression(f['condition'])
            self.emit('branch', cond, yes, no if f['otherwise'] is not None else end)
            self.start(yes)
            self.statement(f['then'])
            self.jump(end)
            if f['otherwise'] is not None:
                self.start(no)
                self.statement(f['otherwise'])
                self.jump(end)
            self.start(end)
        elif k in ('While', 'For'):
            is_for = k == 'For'
            if is_for and f['init'] is not None:
                if f['init'].kind == 'Local': self.statement(f['init'])
                else: self.expression(f['init'])
            cond, body, end = (self.label(s) for s in ('loop.cond', 'loop.body', 'loop.end'))
            update = self.label('loop.update') if is_for else cond
            self.jump(cond)
            self.start(cond)
            test = self.expression(f['condition']) if f['condition'] is not None else self.value('constant', 1)
            self.emit('branch', test, body, end)
            self.start(body)
            self.loops.append((end, update))
            self.statement(f['body'])
            self.loops.pop()
            self.jump(update)
            if is_for:
                self.start(update)
                if f['update'] is not None:
                    self.expression(f['update'])
                self.jump(cond)
            self.start(end)
        elif k in ('Break', 'Continue'):
            self.jump(self.loops[-1][0 if k == 'Break' else 1])
        else:
            raise AssertionError(k)
