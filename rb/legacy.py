#!/usr/bin/env python3
"""Rootbit 0.1. Assemble a byte-oriented language and compile it to Solana sBPFv3."""
import argparse
from pathlib import Path
import re
from struct import iter_unpack, pack

ACCEPT, INPUT, MATCH, STATE, XOR = range(5)
MAX_OPS = 1024  # Prototype limit on match and xor instructions.


def lines(text):
    for number, raw in enumerate(text.splitlines(), 1):
        words = raw.partition("#")[0].split()
        if words:
            yield number, words


def decimal(word):
    if not re.fullmatch(r"[0-9]{1,3}", word) or int(word) > 255:
        raise ValueError(f"expected a decimal byte, got {word!r}")
    return int(word)


def bits(word):
    if not re.fullmatch("[01]{8}", word):
        raise ValueError(f"expected eight bits, got {word!r}")
    return int(word, 2)


def parse_bits(text: str) -> bytes:
    return bytes(bits(w) for _, words in lines(text) for w in words)


def assemble(text: str) -> bytes:
    """Translate the mnemonic spelling to the canonical packed program."""
    out = bytearray()
    for line, words in lines(text):
        try:
            match words:
                case ["input" | "state" as mode, n]:
                    out.extend((INPUT if mode == "input" else STATE, decimal(n)))
                case ["match", index, pattern, "else", error]:
                    if not re.fullmatch("[01?]{8}", pattern):
                        raise ValueError("expected eight characters from 0, 1, ?")
                    mask = bits(pattern.replace("0", "1").replace("?", "0"))
                    value = bits(pattern.replace("?", "0"))
                    out.extend((MATCH, decimal(index), mask, value, decimal(error)))
                case ["xor", index, mask]:
                    out.extend((XOR, decimal(index), bits(mask)))
                case ["accept"]:
                    out.append(ACCEPT)
                case _:
                    raise ValueError("expected input, state, match, xor or accept")
        except ValueError as exc:
            raise ValueError(f"line {line}: {exc}") from exc
    program = bytes(out)
    decode(program)
    return program


def decode(program: bytes):
    """Validate all three source formats at a common binary boundary."""
    if program == bytes([ACCEPT]):
        return None, 0, []
    if len(program) < 2 or program[0] not in (INPUT, STATE):
        raise ValueError("start with input N, state N or a single accept")
    mode, size = program[:2]
    if mode == STATE and size == 0:
        raise ValueError("state requires at least one byte")
    ops = []
    pos = 2
    writing = False
    while pos < len(program):
        opcode = program[pos]
        if opcode == ACCEPT:
            if pos + 1 != len(program):
                raise ValueError(f"byte {pos}: trailing bytes after accept")
            return mode, size, ops
        if len(ops) >= MAX_OPS:
            raise ValueError(f"program exceeds {MAX_OPS} operations")
        width = {MATCH: 5, XOR: 3}.get(opcode)
        if width is None or pos + width > len(program):
            raise ValueError(f"byte {pos}: unknown or incomplete operation")
        op = program[pos:pos + width]
        if op[1] >= size:
            raise ValueError(f"byte {pos}: index {op[1]} outside {size}-byte buffer")
        if opcode == MATCH:
            _, _, mask, value, error = op
            if writing:
                raise ValueError(f"byte {pos}: all matches must precede writes")
            if not mask or (value & ~mask):
                raise ValueError(f"byte {pos}: empty mask or impossible match")
            if error < 7:
                raise ValueError(f"byte {pos}: use an error from 7 to 255")
        else:
            if mode != STATE or op[2] == 0:
                raise ValueError(f"byte {pos}: xor requires state and a nonzero mask")
            writing = True
        ops.append(op)
        pos += width
    raise ValueError("missing accept")


# sBPFv3 uses the original memory opcodes. Each instruction is eight bytes.
LDXB, LDXDW, STXB = 0x71, 0x79, 0x73
AND, XOR64, MOV = 0x57, 0xa7, 0xb7
JEQ, JEQ_REG, EXIT = 0x15, 0x1d, 0x95


def emit_code(program: bytes) -> bytes:
    mode, size, ops = decode(program)
    code = bytearray()

    def emit(op, dst=0, src=0, off=0, imm=0):
        code.extend(pack("<BBhi", op, (src << 4) | dst, off, imm))

    def finish(status):
        emit(MOV, 0, imm=status)
        emit(EXIT)

    def guard(load, offset, expected, error):
        emit(load, 2, 1, offset)  # r1 points to the Solana input buffer.
        emit(JEQ, 2, off=2, imm=expected)  # On a match skip the error return.
        finish(error)

    if mode is None:
        finish(0)
        return bytes(code)

    if mode == INPUT:
        guard(LDXDW, 0, 0, 1)   # Account count must be zero.
        guard(LDXDW, 8, size, 2)
        base = 16
    else:
        # Aligned Solana loader ABI, exactly one non-duplicate account.
        guard(LDXDW, 0, 1, 1)
        guard(LDXB, 9, 1, 3)   # Signer
        guard(LDXB, 10, 1, 4)  # Writable
        guard(LDXDW, 88, size, 5)
        base = 96
        # Padded data, 10 KiB realloc space and 8 bytes for rent epoch.
        data_len = base + ((size + 7) & ~7) + 10240 + 8
        guard(LDXDW, data_len, 0, 2)  # Empty instruction data
        program_id = data_len + 8
        for i in range(0, 32, 8):  # Compare all four words of owner and program ID.
            emit(LDXDW, 2, 1, 48 + i)
            emit(LDXDW, 3, 1, program_id + i)
            emit(JEQ_REG, 2, 3, off=2)
            finish(6)

    for op in ops:
        opcode, index, mask = op[:3]
        emit(LDXB, 2, 1, base + index)
        if opcode == MATCH:
            if mask != 255:
                emit(AND, 2, imm=mask)
            emit(JEQ, 2, off=2, imm=op[3])
            finish(op[4])
        else:
            emit(XOR64, 2, imm=mask)
            emit(STXB, 1, 2, base + index)
    finish(0)
    return bytes(code)


def compile_program(binary: bytes) -> bytes:
    """Wrap the machine instructions in a stripped, single-segment v3 ELF."""
    code = emit_code(binary)
    entry = 1 << 32  # MM_BYTECODE_START
    ident = b"\x7fELF\x02\x01\x01"  # ELF64, little-endian, version 1
    header = pack("<16sHHIQQQIHHHHHH", ident, 3, 247, 1, entry, 64, 0,
                  3, 64, 56, 1, 0, 0, 0)  # ET_DYN, EM_BPF, e_flags = 3
    segment = pack("<IIQQQQQQ", 1, 1, 120, entry, entry, len(code), len(code), 8)
    return header + segment + code


def preview(program: bytes, data: bytes) -> tuple[int, bytes]:
    """Evaluate the byte rules locally, assuming correct account permissions."""
    mode, size, ops = decode(program)
    if mode is not None and len(data) != size:
        return (5 if mode == STATE else 2), data
    result = bytearray(data)
    for op in ops:
        opcode, index, mask = op[:3]
        if opcode == MATCH:
            if (result[index] & mask) != op[3]:
                return op[4], data
        else:
            result[index] ^= mask
    return 0, bytes(result)


def listing(elf: bytes):
    """Decode the sBPF subset emitted by this compiler."""
    for pc, (op, regs, off, imm) in enumerate(iter_unpack("<BBhi", elf[120:])):
        dst, src = regs & 15, regs >> 4
        if op in (LDXB, LDXDW):
            name = "ldxb" if op == LDXB else "ldxdw"
            asm = f"{name} r{dst}, [r{src}+{off}]"
        elif op == STXB:
            asm = f"stxb [r{dst}+{off}], r{src}"
        elif op in (JEQ, JEQ_REG):
            rhs = str(imm) if op == JEQ else f"r{src}"
            asm = f"jeq r{dst}, {rhs}, {off:+d}"
        elif op == EXIT:
            asm = "exit"
        else:
            name = {MOV: "mov64", AND: "and64", XOR64: "xor64"}[op]
            asm = f"{name} r{dst}, {imm}"
        start = 120 + 8 * pc
        yield f"{pc:04d}  {elf[start:start+8].hex(' ')}  {asm}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help=".root (text), .bits (bits) or .rbb (packed)")
    parser.add_argument("-o", "--output", type=Path, help="default uses the emitted format's extension")
    parser.add_argument("--emit", choices=["so", "rbb", "bits"], default="so")
    parser.add_argument("--dump", action="store_true", help="print Rootbit and sBPF bytes")
    parser.add_argument("--try", dest="samples", nargs="+", default=[], metavar="HEX",
                        help="preview independent input or account values, e.g. --try a4 a5")
    args = parser.parse_args()
    src = args.source
    dest = args.output or src.with_suffix("." + args.emit)
    try:
        if src.resolve() == dest.resolve() or (dest.exists() and dest.samefile(src)):
            raise ValueError("choose an output file different from the input")
        if src.suffix == ".root":
            program = assemble(src.read_text(encoding="utf-8"))
        elif src.suffix == ".bits":
            program = parse_bits(src.read_text(encoding="utf-8"))
        elif src.suffix == ".rbb":
            program = src.read_bytes()
        else:
            raise ValueError("source must end in .root, .bits or .rbb")
        elf = compile_program(program)
        samples = [bytes.fromhex(sample) for sample in args.samples]
        if args.emit == "so":
            result = elf
        elif args.emit == "rbb":
            result = program
        else:
            result = (" ".join(f"{b:08b}" for b in program) + "\n").encode("ascii")
        dest.write_bytes(result)
        unit = "byte" if len(result) == 1 else "bytes"
        print(f"{dest}  ({len(result)} {unit})")
        if args.dump:
            print("Rootbit  ", program.hex(" "))
            print("PC    sBPFv3 bytes             Assembly")
            print(*listing(elf), sep="\n")
        for sample in samples:
            status, after = preview(program, sample)
            message = f"error {status}" if status else "accept"
            print(f"Preview  {sample.hex() or '(empty)'} -> {after.hex() or '(empty)'}  {message}")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
