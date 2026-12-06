# ROM address: IIIIITTT (5-bit instruction code, 3-bit step).
# Configure control lines below from ../1208_Overview.md and instruction codes
# from ../1208_Instruction_decoder.md / decode_rom_a.py, then run this script.
# Unconfigured addresses (including step 0 for every instruction) output zero.
# Each generated text file has 256 lines, ordered by address 0x00..0xFF;
# bit 0 is the first control line listed for that output.

from pathlib import Path


# Output filename -> control lines stored in that ROM. For one ROM, list all
# lines under rom_b.txt. To split it, divide the lines between rom_b1.txt and
# rom_b2.txt; each file will still contain all 256 addresses.
OUTPUTS = {
    "ROMs/microcode_rom_1.txt": [
        "RD_PC_H", "RD_PC_L", "WR_PC_H", "WR_PC_L",
        "INC_PC", "WR_VEC", "INC_SP", "DEC_SP",
        "RD_MAR", "WR_MAR_H", "WR_MAR_L", "INC_MAR",
        "CLS"   , "RST"   , "HLT"
        ],
    "ROMs/microcode_rom_2.txt": [
        "RD_IN" , "RD_ALU", "SET_C" , "UPD_C" , "UPD_NZ", "WR_IR" ,
        "WR_OUT", "SET_IE", "CLR_IE", "RSTC"  ,
        "RD_ACC", "WR_ACC", "RD_TMP", "WR_TMP",
        "RD_MEM", "WR_MEM"
        ]
    # "rom_b1.txt": ["CONTROL_LINE_A", "CONTROL_LINE_B"],
    # "rom_b2.txt": ["CONTROL_LINE_C"],
}

FETCH = ["RD_PC_H", "RD_PC_L", "RD_MEM", "WR_IR", "INC_PC"]
RD_PC = ["RD_PC_H", "RD_PC_L"]
WR_PC = ["WR_PC_H", "WR_PC_L"]
WR_MAR = ["WR_MAR_H", "WR_MAR_L"]

# Instruction code -> step -> active control-line names, in ROM A opcode order.
# Step 0 fetches the instruction; RST resets the step counter.
# Added RD_MAR and RD_MEM at steps where no soucres where selected cause DLS doesn't like high-z state

INSTRUCTION_STEPS = {
    0b00000: {  # NOP
        0: FETCH,
        1: ["RD_MAR", "RD_MEM", "RSTC"]  # ajout RD_MAR et RD_MEM
    },
    0b00001: {  # SEI
        0: FETCH,
        1: ["RD_MAR", "RD_MEM", "SET_IE", "RSTC"]  # ajout RD_MAR et RD_MEM
    },
    0b00010: {  # CLI
        0: FETCH,
        1: ["RD_MAR", "RD_MEM", "CLR_IE", "RSTC"]  # ajout RD_MAR et RD_MEM
    },
    0b00011: {  # TBA
        0: FETCH,
        1: ["RD_TMP", "WR_ACC", "RSTC"]
    },
    0b00100: {  # CLS
        0: FETCH,
        1: ["RD_MAR", "RD_MEM", "CLS", "RSTC"]  # ajout RD_MAR et RD_MEM
    },
    0b00101: {  # RST
        0: FETCH,
        1: ["RD_MAR", "RD_MEM", "RST", "RSTC"]  # ajout RD_MAR et RD_MEM
    },
    0b00110: {  # HLT
        0: FETCH,
        1: ["RD_MAR", "RD_MEM", "HLT", "RSTC"]  # ajout RD_MAR et RD_MEM
    },
    0b00111: {  # ALU 1
        0: FETCH,
        1: ["RD_MAR", "RD_ALU", "WR_ACC", "UPD_C", "UPD_NZ", "RSTC"]  # ajout RD_MAR
    },
    0b01000: {  # IN
        0: FETCH,
        1: ["RD_MAR", "RD_IN", "WR_ACC", "UPD_NZ", "RSTC"]  # ajout RD_MAR
    },
    0b01001: {  # OUT
        0: FETCH,
        1: ["RD_MAR", "RD_ACC", "WR_OUT", "RSTC"]  # ajout RD_MAR
    },
    0b01010: {  # PSH
        0: FETCH,
        1: ["INC_SP", "RD_ACC", "WR_MEM", "RSTC"]
    },
    0b01011: {  # POP
        0: FETCH,
        1: ["DEC_SP", "RD_MEM", "WR_ACC", "RSTC"]
    },
    0b01100: {  # RET / RTI (RTI additionally asserts SET_IE through ROM A)
        0: FETCH,
        1: ["DEC_SP", "RD_MEM", "WR_PC_H"],
        2: ["DEC_SP", "RD_MEM", "WR_PC_L", "SET_IE", "RSTC"]
    },
    0b01101: {  # SEC
        0: FETCH,
        1: ["RD_MAR", "RD_MEM", "SET_C", "RSTC"]  # ajout RD_MAR et RD_MEM
    },
    0b01110: {  # CLC
        0: FETCH,
        1: ["RD_MAR", "RD_MEM", "UPD_C", "RSTC"]  # ajout RD_MAR et RD_MEM
    },
    0b01111: {  # JMP (conditional variants are resolved before ROM B)
        0: FETCH,
        1: RD_PC + ["RD_MEM"] + WR_PC + ["RSTC"]
    },
    0b10000: {  # JSR
        0: FETCH,
        1: RD_PC + ["RD_MEM", "WR_TMP", "INC_PC"],
        2: ["INC_SP", "RD_PC_L", "WR_MEM"],
        3: ["INC_SP", "RD_PC_H", "WR_MEM"],
        4: ["RD_MAR", "RD_TMP"] + WR_PC + ["RSTC"],  # ajout RD_MAR
    },
    0b10001: {  # INP [abs10]
        0: FETCH,
        1: RD_PC + ["RD_MEM"] + WR_MAR + ["INC_PC"],
        2: ["RD_MAR", "RD_MEM", "WR_MEM", "RSTC"],
    },
    0b10010: {  # DEP [abs10]
        0: FETCH,
        1: ["RD_MAR", "RD_MEM", "RSTC"],  # ajout RD_MAR et RD_MEM
    },
    0b10011: {  # STA [abs]
        0: FETCH,
        1: RD_PC + ["RD_MEM"] + WR_MAR + ["INC_PC"],
        2: ["RD_MAR", "RD_ACC", "WR_MEM", "RSTC"],
    },
    0b10100: {  # STA [ptr]
        0: FETCH,
        1: RD_PC + ["RD_MEM"] + WR_MAR + ["INC_PC"],
        2: ["RD_MAR", "RD_MEM", "WR_TMP", "INC_MAR"],
        3: ["RD_MAR", "RD_MEM", "WR_MAR_H"],
        4: ["RD_MAR", "RD_TMP", "WR_MAR_L"],  # ajout RD_MAR
        5: ["RD_MAR", "RD_ACC", "WR_MEM", "RSTC"],
    },
    0b10101: {  # LDA [abs]
        0: FETCH,
        1: RD_PC + ["RD_MEM"] + WR_MAR + ["INC_PC"],
        2: ["RD_MAR", "RD_MEM", "WR_ACC", "UPD_NZ", "RSTC"],
    },
    0b10110: {  # LDA [ptr]
        0: FETCH,
        1: RD_PC + ["RD_MEM"] + WR_MAR + ["INC_PC"],
        2: ["RD_MAR", "RD_MEM", "WR_TMP", "INC_MAR"],
        3: ["RD_MAR", "RD_MEM", "WR_MAR_H"],
        4: ["RD_MAR", "RD_TMP", "WR_MAR_L"],  # ajout RD_MAR
        5: ["RD_MAR", "RD_MEM", "WR_ACC", "UPD_NZ", "RSTC"],
    },
    0b10111: {  # LDA #imm
        0: FETCH,
        1: RD_PC + ["RD_MEM", "WR_ACC", "UPD_NZ", "INC_PC", "RSTC"],
    },
    0b11000: {  # ALU 2 [abs]
        0: FETCH,
        1: RD_PC + ["RD_MEM"] + WR_MAR + ["INC_PC"],
        2: ["RD_MAR", "RD_MEM", "WR_TMP"],
        3: ["RD_MAR", "RD_ALU", "WR_ACC", "UPD_C", "UPD_NZ", "RSTC"],  # ajout RD_MAR
    },
    0b11001: {  # ALU 2 [ptr]
        0: FETCH,
        1: RD_PC + ["RD_MEM"] + WR_MAR + ["INC_PC"],
        2: ["RD_MAR", "RD_MEM", "WR_TMP", "INC_MAR"],
        3: ["RD_MAR", "RD_MEM", "WR_MAR_H"],
        4: ["RD_MAR", "RD_TMP", "WR_MAR_L"],  # ajout RD_MAR
        5: ["RD_MAR", "RD_MEM", "WR_TMP"],
        6: ["RD_MAR", "RD_ALU", "WR_ACC", "UPD_C", "UPD_NZ", "RSTC"],  # ajout RD_MAR
    },
    0b11010: {  # ALU 2 #imm
        0: FETCH,
        1: RD_PC + ["RD_MEM", "WR_TMP", "INC_PC"],
        2: ["RD_MAR", "RD_ALU", "WR_ACC", "UPD_C", "UPD_NZ", "RSTC"],  # ajout RD_MAR
    },
    0b11011: {  # CMP [abs]
        0: FETCH,
        1: RD_PC + ["RD_MEM"] + WR_MAR + ["INC_PC"],
        2: ["RD_MAR", "RD_MEM", "WR_TMP"],
        3: ["RD_MAR", "RD_ALU", "UPD_C", "UPD_NZ", "RSTC"],  # ajout RD_MAR
    },
    0b11100: {  # CMP [ptr]
        0: FETCH,
        1: RD_PC + ["RD_MEM"] + WR_MAR + ["INC_PC"],
        2: ["RD_MAR", "RD_MEM", "WR_TMP", "INC_MAR"],
        3: ["RD_MAR", "RD_MEM", "WR_MAR_H"],
        4: ["RD_MAR", "RD_TMP", "WR_MAR_L"],  # ajout RD_MAR
        5: ["RD_MAR", "RD_MEM", "WR_TMP"],
        6: ["RD_MAR", "RD_ALU", "UPD_C", "UPD_NZ", "RSTC"],  # ajout RD_MAR
    },
    0b11101: {  # CMP #imm
        0: FETCH,
        1: RD_PC + ["RD_MEM", "WR_TMP", "INC_PC"],
        2: ["RD_MAR", "RD_ALU", "UPD_C", "UPD_NZ", "RSTC"],  # ajout RD_MAR
    },
    0b11110: {  # CJS (conditional jump skipped)
        0: FETCH,
        1: ["RD_MAR", "RD_MEM", "INC_PC", "RSTC"]  # ajout RD_MAR et RD_MEM
    },
    0b11111: {  # IRQ
        0: ["INC_SP", "RD_PC_L", "WR_MEM", "CLR_IE"],
        1: ["INC_SP", "RD_PC_H", "WR_MEM"],
        2: ["RD_MAR", "RD_MEM", "WR_VEC", "RSTC"]  # ajout RD_MAR et RD_MEM
    },
}

#####################################################

def generate_roms():
    known_lines = [line for lines in OUTPUTS.values() for line in lines]
    if len(known_lines) != len(set(known_lines)):
        raise ValueError("A control line may only be assigned to one ROM")

    for filename, control_lines in OUTPUTS.items():
        line_bits = {name: bit for bit, name in enumerate(control_lines)}
        words = [0] * 256

        for instruction, steps in INSTRUCTION_STEPS.items():
            if not isinstance(instruction, int) or not 0 <= instruction < 32:
                raise ValueError(f"Instruction code must be in range 0..31: {instruction!r}")
            for step, active_lines in steps.items():
                if not isinstance(step, int) or not 0 <= step < 8:
                    raise ValueError(f"Step must be in range 0..7: {step!r}")
                address = (instruction << 3) | step
                for name in active_lines:
                    if name not in known_lines:
                        raise ValueError(f"Unknown control line: {name}")
                    if name in line_bits:
                        words[address] |= 1 << line_bits[name]

        bit_width = max(8, ((len(control_lines) + 7) // 8) * 8)
        output_path = Path(__file__).resolve().parent / filename
        lines = []
        for word in words:
            bits = f"{word:0{bit_width}b}"[::-1]
            lines.append(" ".join(bits[i:i + 8] for i in range(0, bit_width, 8)))
        output_path.write_text("\n".join(lines) + "\n", encoding="ascii")


if __name__ == "__main__":
    generate_roms()
