# Architecture

## Data and Address Busses

The 12-bit **address bus** selects a memory location. **PC**, **SP** and **MAR** are the main address sources.

The 8-bit **data bus** transfers values between memory, registers, the ALU and I/O.

## Program Counter (PC)

PC is an 11-bit counter whose 12-bit output is `1AAA AAAA AAAA`. Instruction fetch is therefore restricted to ROM, `0x800..0xFFF`.  
Internal multiplexers allows to either increment or write to low byte or to high nibble or both at the same time.

- *`RD PC` (`RD PCH` & `RD PCL`)* : output the full 12-bit address to the address bus.
- `RD PCH` : output the PC high bits to the data bus (4 lsb)
- `RD PCL` : output the 8 low bits to the data bus.
- *`WR PC` (`WR PCH` & `WR PCL`)* : load the high bits from DECODER and the low 8 bits from the data bus.
- `WR PCH` : load the PC high bits from the data bus (4 lsb)
- `WR PCL` : load the 8 low bits from the data bus.
- `INC PC` : increment the 11-bit PC with at next falling edge.
- `WR VEC` : loads interrupt vector into PC (`0xFFE`)
- `RST` : resets PC to `0x800`

## Stack Pointer (SP)

SP is an 8-bit counter whose address output is `0111 LLLL LLLL`, restricting stack accesses to `0x700..0x7FF`.

- `INC_SP` : output 12-bit address to the address bus and increments at clock rising edge.
- `DEC_SP` : decrements directly and output 12-bit address to the address bus.

## Memory Address Register (MAR)

MAR is the 12-bit register holding the address used for memory access. The only full 12-bit register.

- `RD MAR` : output 12-bit to the address bus.
- *`WR MAR` (`WR MAH` + `WR MAL`)* : load the high 4 bits from DECODER and the low 8 bits from the data bus.
- `WR MAH` : load the high 4 bits from the data bus (4 lsb)
- `WR MAL` : load the low 8 bits from the data bus.
- `INC MAR` : increments at clock rising edge.

## Accumulator (ACC)

8-bit register holding the main operand and ALU result.
- `RD ACC` : output ACC to the data bus.
- `WR ACC` : load ACC from the data bus.

## Temporary Register (TMP)
8-bit register used as temporary storage and as an ALU input.
- `RD TMP` : output TMP to the data bus.
- `WR TMP` : load TMP from the data bus.

## Arithmetic and Logic Unit (ALU)
8-bit unit supporting 16 operations, see [instruction set](#instruction-set). ACC and TMP are hardwired to its inputs.
- `RD ALU` : output the ALU result to the data bus.

## Instruction Register (IR)
8-bit register holding the current instruction. Its low 4 bits feed DECODER and can provide the high address nibble for MAR or PC loading.
- `WR IR` : load the instruction byte from ROM.

## Flags Register (FLG)
4-bit register holding Carry (C), Negative (N), Zero (Z) and Overflow (V, not implemented to ALU yet).
- `SET C` : set carry flag = 1.
- `UPD C` : update carry flag from ALU
- `UPD NZ` : update negative and zero flags from BUS

## Memory (MEM)
4096 × 8-bit memory, see [memory layout](./Overview.md#memory-layout).
- `RD MEM` : output the addressed byte to the data bus.
- `WR MEM` : stores data bus to the addressed RAM location.
- *`INC MEM` (`RD MEM` + `WR MEM`)* : increment value at memory location. Data bus is used to feed back.
- `CLR_VM` : clear VRAM; hardware reset of memory for the VRAM region only.


## Instruction and Addressing Decoder (DECODER)

It takes 8-bit instruction from IR and flags. Internal 3 bit counter generates timing.  
It manages interrupts with two internal registers (IE interrupt enable and IH interrupt handle).  
Outputs Hi nibble for addressing, some instructions can modify it.  
- *`IRQ`* : interrupt request input, not a real control line from decoder
- `SET_IE` : set interrupt enable
- `CLR_IE` : clear interrupt enable
- `RSTC` : reset step counter 

### Clock, Halt and Reset

**Clock and Halt (CLK)** is responsible of generating a clock signal that can be stopped using HLT instruction. It also makes reset possible with a precise timing sequence.
- `RST` : engages reset all sequence and restarts clock signal
- `HLT` : stops clock signal in high position

### ROM A: Compression and Addressing

**ROM A** converts the raw 8-bit instruction into a 5-bit instruction class and also outputs flag-check bits, an address mask, ALU-nibble routing and a special modifier used by interrupt-enable handling.

### Intermediate logic (Conditional jumps and interrupts)

**Intermediate logic** resolves conditional jumps and interrupt arbitration.

### ROMs B: Microcodes

**ROM B** maps the 5-bit instruction class and 3-bit step to control signals.

