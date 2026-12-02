import argparse
import re
import sys
from pathlib import Path

OPCODES = {
    "ADD":  0b000,
    "SUB":  0b001,
    "NOT":  0b010,
    "AND":  0b011,
    "OR":   0b100,
    "XOR":  0b101,
    "LDI":  0b110,
    "ADDI": 0b111,
}

REGISTER_RE = re.compile(r"^[Rr]([0-3])$")
NUMBER_RE = re.compile(r"^(?:0[xX][0-9a-fA-F]+|0[bB][01]+|[0-9]+)$")


class AssemblyError(Exception):
    pass


def parse_register(token, line_number):
    match = REGISTER_RE.fullmatch(token.strip())
    if not match:
        raise AssemblyError(
            f"line {line_number}: expected a register R0-R3, got {token!r}"
        )
    return int(match.group(1))


def parse_immediate(token, line_number):
    token = token.strip()
    if not NUMBER_RE.fullmatch(token):
        raise AssemblyError(
            f"line {line_number}: invalid immediate {token!r}; "
            "use decimal, 0x... hex, or 0b... binary"
        )
    value = int(token, 0) if token.lower().startswith(("0x", "0b")) else int(token)
    if not 0 <= value <= 255:
        raise AssemblyError(
            f"line {line_number}: immediate must be between 0 and 255, got {value}"
        )
    return value


def split_operands(text, line_number):
    if not text.strip():
        return []
    return [part.strip() for part in text.split(",")]


def encode_instruction(mnemonic, operands, line_number):
    mnemonic = mnemonic.upper()

    if mnemonic not in OPCODES:
        raise AssemblyError(f"line {line_number}: unknown instruction {mnemonic!r}")

    opcode = OPCODES[mnemonic]

    if mnemonic in {"ADD", "SUB", "AND", "OR", "XOR"}:
        if len(operands) != 3:
            raise AssemblyError(
                f"line {line_number}: {mnemonic} needs 3 operands: "
                f"{mnemonic} Rd, Rs1, Rs2"
            )
        rd = parse_register(operands[0], line_number)
        rs1 = parse_register(operands[1], line_number)
        rs2 = parse_register(operands[2], line_number)
        return (opcode << 13) | (rd << 11) | (rs1 << 9) | (rs2 << 7)

    if mnemonic == "NOT":
        if len(operands) != 2:
            raise AssemblyError(
                f"line {line_number}: NOT needs 2 operands: NOT Rd, Rs1"
            )
        rd = parse_register(operands[0], line_number)
        rs1 = parse_register(operands[1], line_number)
        # RS2 and the seven reserved low bits are encoded as zero.
        return (opcode << 13) | (rd << 11) | (rs1 << 9)

    if mnemonic == "LDI":
        if len(operands) != 2:
            raise AssemblyError(
                f"line {line_number}: LDI needs 2 operands: LDI Rd, immediate"
            )
        rd = parse_register(operands[0], line_number)
        immediate = parse_immediate(operands[1], line_number)
        # Unused RS1 field and unused bit 8 are all zero.
        return (opcode << 13) | (rd << 11) | immediate

    if mnemonic == "ADDI":
        if len(operands) != 3:
            raise AssemblyError(
                f"line {line_number}: ADDI needs 3 operands: ADDI Rd, Rs1, immediate"
            )
        rd = parse_register(operands[0], line_number)
        rs1 = parse_register(operands[1], line_number)
        immediate = parse_immediate(operands[2], line_number)
        # Unused bit 8 is zero.
        return (opcode << 13) | (rd << 11) | (rs1 << 9) | immediate

    raise AssertionError("unreachable")


def assemble(source_text):
    words = []
    source_lines = []

    for line_number, original_line in enumerate(source_text.splitlines(), start=1):
        # Support both # and ; comments.
        line = re.split(r"[#;]", original_line, maxsplit=1)[0].strip()
        if not line:
            continue

        pieces = line.split(None, 1)
        mnemonic = pieces[0]
        operand_text = pieces[1] if len(pieces) == 2 else ""
        operands = split_operands(operand_text, line_number)

        # MOV Rd, Rs is a pseudo-instruction:
        # ADD Rd, Rs, R0 (assuming R0 is kept at zero).
        if mnemonic.upper() == "MOV":
            if len(operands) != 2:
                raise AssemblyError(
                    f"line {line_number}: MOV needs 2 operands: MOV Rd, Rs"
                )
            operands = [operands[0], operands[1], "R0"]
            word = encode_instruction("ADD", operands, line_number)
        else:
            word = encode_instruction(mnemonic, operands, line_number)

        words.append(word)
        source_lines.append((line_number, original_line.strip(), word))

    return words, source_lines


def main():
    parser = argparse.ArgumentParser(
        description="Assemble the custom 8-bit CPU instruction set into a Logisim hex file."
    )
    parser.add_argument("input", type=Path, help="assembly source file (.asm)")
    parser.add_argument(
        "-o", "--output", type=Path,
        help="output hex file (default: input filename with .hex extension)"
    )
    args = parser.parse_args()

    output_path = args.output or args.input.with_suffix(".hex")

    try:
        source = args.input.read_text(encoding="utf-8")
        words, listing = assemble(source)
    except (OSError, AssemblyError) as exc:
        print(f"Assembler error: {exc}", file=sys.stderr)
        return 1

    # Logisim v2.0 raw: one 16-bit hexadecimal word per line.
    with output_path.open("w", encoding="ascii", newline="\n") as output:
        output.write("v2.0 raw\n")
        for word in words:
            output.write(f"{word:04X}\n")

    print(f"Assembled {len(words)} instruction(s) -> {output_path}")
    if listing:
        print("\nAddress  Machine code  Source")
        for address, (line_number, source_line, word) in enumerate(listing):
            print(f"{address:04X}     {word:04X}         {source_line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
