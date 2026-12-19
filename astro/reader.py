"""Decode a trusted M4A1 archive. Python 3.12, standard library only."""
import json
import lzma
import math
import re
import sys
from pathlib import Path


def predict(columns, row, fmt, program):
    if fmt == '=':
        return columns[program[0]][row]
    stack = []
    try:
        for op in program:
            if isinstance(op, int):
                stack.append(float(columns[op][row]))
            elif isinstance(op, float):
                stack.append(op)
            elif op == 'sqrt':
                stack[-1] = math.sqrt(stack[-1])
            elif op == 'abs':
                stack[-1] = abs(stack[-1])
            else:
                b, a = stack.pop(), stack.pop()
                stack.append(a+b if op == '+' else a-b if op == '-' else
                             a*b if op == '*' else a/b)
        v, = stack
        if math.isnan(v):
            return 'NaN'
        if fmt.startswith('~'):
            return str(round(v, int(fmt[1:])))
        return format(v, fmt)
    except (ValueError, ArithmeticError):
        return ''


def render(header, row):
    if '\t' in header:
        return '\t'.join(row)
    ends = [0] + [m.end() for m in re.finditer(r'\S+', header)]
    return ''.join(x.rjust(b-a) for x, a, b in zip(row, ends, ends[1:]))


def unpack(data):
    if data[:4] != b'M4A1':
        raise ValueError('invalid archive')
    stream = iter(lzma.decompress(data[4:]).decode('ascii').split('\n'))
    files = {}
    for name, header, rows, plan, patches in json.loads(next(stream)):
        if Path(name).name != name or name in ('', '.', '..'):
            raise ValueError('invalid name')
        columns = [next(stream).split('\t') for _ in header.split()]
        for j, fmt, program in plan:
            for i, token in enumerate(columns[j]):
                pred = predict(columns, i, fmt, program)
                if token:
                    pred = pred[:len(pred)-int(token[0])] + token[1:] if token[0] != '!' else token[1:]
                columns[j][i] = pred
        lines = [render(header, row) for row in zip(*columns)]
        for i, line in patches:
            lines[i] = line
        if len(lines) != rows:
            raise ValueError('row count mismatch')
        files[name] = ('\n'.join([header]+lines)+'\n').encode('ascii')
    return files


if __name__ == '__main__':
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for name, raw in unpack(Path(sys.argv[1]).read_bytes()).items():
        (out/name).write_bytes(raw)
