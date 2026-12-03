# Instruction info

operand_counts = {
    'ADD': 3,
    'SUB': 3,
    'NOT': 2,
    'AND': 3,
    'OR': 3,
    'XOR': 3,
    'LDI': 2,
    'ADDI': 3
}

register_counts = {
    'ADD': 3,
    'SUB': 3,
    'NOT': 2,
    'AND': 3,
    'OR': 3,
    'XOR': 3,
    'LDI': 1,
    'ADDI': 2
}

opcodes = {
    'ADD':  0b000,
    'SUB':  0b001,
    'NOT':  0b010,
    'AND':  0b011,
    'OR':   0b100,
    'XOR':  0b101,
    'LDI':  0b110,
    'ADDI': 0b111
}


# Register Parser

def parse_register(token):
    token = token.strip().upper()

    if len(token) != 2 or token[0] != 'R' or token[1] not in '0123':
        raise ValueError("Invalid register: " + token)

    return int(token[1])


# Immediate Parser

def parse_immediate(token):
    number = int(token)

    if number < 0 or number > 255:
        raise ValueError("Immediate value must be between 0 and 255")

    return number

# Line Parser

def line_parser(line):
    separated = line.split(None, 1)

    operator = separated[0]
    registerlist = separated[1].split(',')

    register = []

    for x in registerlist:
        register.append(x.strip())

    return operator, register


# Instruction Validator

def validate_instruction(operator, operands):

    if operator not in operand_counts:
        raise ValueError("Unknown instruction: " + operator)

    elif operand_counts[operator] == len(operands):
        return True

    else:
        return False


# Operand Validator

def validate_operands(operator, operands):

    for x in operands[:register_counts[operator]]:
        parse_register(x)

    for x in operands[register_counts[operator]:]:
        parse_immediate(x)

    return True


# R-type encoder

def encode_r_type(opcode, rd, rs1, rs2):

    instruction = (opcode << 13) | (rd << 11) | (rs1 << 9) | (rs2 << 7)

    return instruction


# LDI encoder

def encode_ldi(opcode, rd, immediate):

    instruction = (opcode << 13) | (rd << 11) | immediate

    return instruction


# ADDI encoder

def encode_addi(opcode, rd, rs1, immediate):

    instruction = (opcode << 13) | (rd << 11) | (rs1 << 9) | immediate

    return instruction


# Main instruction encoder

def encode_instruction(operator, operands):

    if operator in ['ADD', 'SUB', 'AND', 'OR', 'XOR']:

        rd = parse_register(operands[0])
        rs1 = parse_register(operands[1])
        rs2 = parse_register(operands[2])

        return encode_r_type(opcodes[operator], rd, rs1, rs2)

    elif operator == 'NOT':

        rd = parse_register(operands[0])
        rs1 = parse_register(operands[1])

        return encode_r_type(opcodes[operator], rd, rs1, 0)

    elif operator == 'LDI':

        rd = parse_register(operands[0])
        immediate = parse_immediate(operands[1])

        return encode_ldi(opcodes[operator], rd, immediate)

    elif operator == 'ADDI':

        rd = parse_register(operands[0])
        rs1 = parse_register(operands[1])
        immediate = parse_immediate(operands[2])

        return encode_addi(opcodes[operator], rd, rs1, immediate)


# single-line assembler

def assemble_line(line):

    operator, operands = line_parser(line)

    if not validate_instruction(operator, operands):
        raise ValueError("Incorrect number of operands")

    validate_operands(operator, operands)

    instruction = encode_instruction(operator, operands)

    return format(instruction, '04X')


# muti-line assembler

def assemble_program(lines):

    machine_code = []

    for line in lines:

        line = line.split(';')[0].strip()

        if not line:
            continue

        instruction = assemble_line(line)
        machine_code.append(instruction)

    return machine_code


# file assembler

def assemble_file(source_filename, output_filename):

    with open(source_filename, 'r') as file:
        lines = file.readlines()

    machine_code = assemble_program(lines)

    with open(output_filename, 'w') as file:

        for instruction in machine_code:
            file.write(instruction + '\n')

    return machine_code

result = assemble_file('program.asm', 'program.hex')

print("Assembly successful!")
print(result)