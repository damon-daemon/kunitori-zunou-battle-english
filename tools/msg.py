"""Message files in media_m/res.bin.
File  : u32 count, u32 offset[count], then the messages back to back.
Message: bytecode, then NUL-terminated strings. String offsets and jump targets are relative to the message start.
Only the string offsets (op 02) move when a text changes length: the code comes first and keeps its size."""
import struct
# opcode -> operand bytes (names are guesses except STR, VAR, JMP, JZ, CALL, END)
OPS = {0x01: ('HDR', 1), 0x02: ('STR', 2), 0x03: ('VAR', 2), 0x04: ('DUP', 0), 0x05: ('PUSH', 4), 0x06: ('LOAD', 2),
       0x07: ('POP', 2), 0x08: ('JMP', 2), 0x09: ('CALL', 4), 0x0a: ('JZ', 2), 0x0c: ('EQ', 0), 0x10: ('CMP', 0), 0x11: ('CMP2', 0), 0x13: ('OP13', 0), 0x18: ('END', 0)}
class Bad(Exception): pass
def split(d):
    n = struct.unpack_from('<I', d)[0]
    o = list(struct.unpack_from('<%dI' % n, d, 4)) + [len(d)]
    if o[0] != 4 + 4 * n or o != sorted(o): raise Bad('offset table')
    return [d[a:b] for a, b in zip(o, o[1:])]
def join(msgs):
    p = 4 + 4 * len(msgs); o = []
    for m in msgs: o.append(p); p += len(m)
    return struct.pack('<%dI' % (1 + len(o)), len(o), *o) + b''.join(msgs)
def parse(m):
    """-> (code list [(op, operand bytes)], strings [bytes])"""
    p = 0; code = []
    while True:
        op = m[p]
        if op not in OPS: raise Bad('op %02x at %x: %s' % (op, p, m[max(0, p-12):p+12].hex(' ')))
        n = OPS[op][1]; code.append((op, m[p + 1:p + 1 + n])); p += 1 + n
        if op == 0x18: break
    refs = [struct.unpack('<H', a)[0] for o, a in code if o == 2]
    strs = []; q = p; at = {}
    while q < len(m):
        e = m.index(0, q); at[q] = len(strs); strs.append(m[q:e]); q = e + 1
    if any(r not in at for r in refs): raise Bad('string offset')
    code = [(o, at[struct.unpack('<H', a)[0]] if o == 2 else a) for o, a in code]
    if sorted({a for o, a in code if o == 2}) != list(range(len(strs))): raise Bad('unused string')
    return code, strs
def build(code, strs):
    p = sum(1 + OPS[o][1] for o, _ in code); at = []
    for s in strs: at.append(p); p += len(s) + 1
    if p > 0xffff: raise Bad('message too long')
    return b''.join(bytes([o]) + (struct.pack('<H', at[a]) if o == 2 else a) for o, a in code) + b''.join(s + b'\0' for s in strs)
