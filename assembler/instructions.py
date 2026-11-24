from __future__ import annotations

SHORT_INSTRUCTIONS = {
    "NOP": 0x00,
    "SEI": 0x0A,
    "CLI": 0x0B,
    "TBA": 0x0C,
    "CLS": 0x0D,
    "RST": 0x0E,
    "HLT": 0x0F,
    "INC": 0x10,
    "DEC": 0x11,
    "SHL": 0x12,
    "ROL": 0x13,
    "SHR": 0x14,
    "ROR": 0x15,
    "NOT": 0x16,
    "RND": 0x17,
    "IN": 0x18,
    "OUT": 0x19,
    "PSH": 0x1A,
    "POP": 0x1B,
    "RET": 0x1C,
    "RTI": 0x1D,
    "SEC": 0x1E,
    "CLC": 0x1F,
}

JUMP_INSTRUCTIONS = {
    "JC": 0x20,
    "JN": 0x28,
    "JZ": 0x30,
    "JV": 0x38,
    "JMP": 0x40,
    "JSR": 0x48,
}

ALU_INSTRUCTIONS = {
    "ADD": 0x80,
    "ADC": 0x90,
    "SUB": 0xA0,
    "SBC": 0xB0,
    "AND": 0xC0,
    "OR": 0xD0,
    "XOR": 0xE0,
    "CMP": 0xF0,
}

MEMORY_INSTRUCTIONS = {"STA": 0x60, "LDA": 0x70, **ALU_INSTRUCTIONS}
