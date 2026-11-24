from pathlib import Path


NOP = 0b00000000

SEI = 0b1

ALU_1 = 0b01
ALU_2 = 0b10

MASK_ABS = 0b1111
MASK_10 = 0b0011

FLAG_C = 0b0001
FLAG_N = 0b0010
FLAG_Z = 0b0100
FLAG_V = 0b1000



def encode(instruction: int, flags: int = 0, mask: int = 0, alu: int = 0, sei: int = 0) -> str:
	# ROM output format: FFFFHHHH AASIIIII
	if not 0 <= instruction < 32:
		raise ValueError(f"Instruction code must be in range 0..31: {instruction}")
	if not 0 <= flags < 16 or not 0 <= mask < 16 or not 0 <= alu < 4:
		raise ValueError("Flags, address mask, or ALU routing does not fit its ROM field")
	return f"{flags:04b}{mask:04b} {alu:02b}{sei:01b}{instruction:05b}"

rom = [encode(NOP) for _ in range(256)]

def set_range(
	start: int, end: int, instruction: int, mask: int = 0, flags: int = 0, alu: int = 0, sei: int = 0
) -> None:
	for address in range(start, end + 1):
		rom[address] = encode(instruction, flags=flags, mask=mask, alu=alu, sei=sei)




# Single-byte instructions
rom[0x0A] = encode(0b00001, sei=SEI)	# SEI
rom[0x0B] = encode(0b00010)				# CLI
rom[0x0C] = encode(0b00011)				# TBA
rom[0x0D] = encode(0b00100)				# CLS
rom[0x0E] = encode(0b00101)				# RST
rom[0x0F] = encode(0b00110)				# HLT

# ALU 1
set_range(0x10, 0x17, 0b00111, alu=ALU_1)

# Remaining single-byte instructions
rom[0x18] = encode(0b01000)				# IN
rom[0x19] = encode(0b01001)				# OUT
rom[0x1A] = encode(0b01010)				# PSH
rom[0x1B] = encode(0b01011)				# POP
rom[0x1C] = encode(0b01100)				# RET
rom[0x1D] = encode(0b01100, sei=SEI)	# RTI = RET + SEI
rom[0x1E] = encode(0b01101)				# SEC
rom[0x1F] = encode(0b01110)				# CLC

# Conditional and unconditional jumps
for start, end, flags in (
	(0x20, 0x27, FLAG_C), (0x28, 0x2F, FLAG_N),
	(0x30, 0x37, FLAG_Z), (0x38, 0x3F, FLAG_V),
):
	set_range(start, end, 0b01111, MASK_ABS, flags=flags)

set_range(0x40, 0x47, 0b01111, MASK_ABS)  # JMP
set_range(0x48, 0x4F, 0b10000, MASK_ABS)  # JSR

# INP and DEP [abs10]
set_range(0x50, 0x53, 0b10001, MASK_10)
set_range(0x54, 0x57, 0b10010, MASK_10)

# STA [abs] / [ptr]
set_range(0x60, 0x67, 0b10011, MASK_ABS)
set_range(0x68, 0x6B, 0b10100, MASK_10)

# LDA [abs], [ptr], and immediate
set_range(0x70, 0x77, 0b10101, MASK_ABS)
set_range(0x78, 0x7B, 0b10110, MASK_10)
rom[0x7C] = encode(0b10111)
set_range(0x7D, 0x7F, 0b10101, MASK_ABS)

# ALU 2 addressing modes (the wildcard ranges cover 0x80..0xEF).
for high_nibble in range(0x8, 0xF):
	base = high_nibble << 4
	set_range(base, base + 0x7, 0b11000, MASK_ABS, alu=ALU_2)
	set_range(base + 8, base + 0xB, 0b11001, MASK_10, alu=ALU_2)
	rom[base + 0xC] = encode(0b11010, alu=ALU_2)
	set_range(base + 0xD, base + 0xF, 0b11000, MASK_ABS, alu=ALU_2)

# CMP [abs], [ptr], and immediate
set_range(0xF0, 0xF7, 0b11011, MASK_ABS, alu=ALU_2)
set_range(0xF8, 0xFB, 0b11100, MASK_10, alu=ALU_2)
rom[0xFC] = encode(0b11101, alu=ALU_2)
set_range(0xFD, 0xFF, 0b11011, MASK_ABS, alu=ALU_2)




Path(__file__).resolve().with_name("compression_rom.txt").write_text(
	"\n".join(rom) + "\n", encoding="ascii"
)
