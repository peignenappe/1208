# Instruction Set

**Short instructions** occupy one byte:  
`[8-bit opcode]`

**Long instruction** are two bytes long:  
First Byte = `[4-bit opcode | 4-bit Hi field]`  
Second Byte = `[8-bit operand]`

The `Hi` nibble of first byte may represent part of an address, an addressing mode, or an instruction variant depending on the opcode.

## Opcodes list

### Short instructions

```
0x00..0x09  NOP   No operation
0x0A        SEI   IE = 1 (interrupts enabled)
0x0B        CLI   IE = 0 (interrupts disabled)
0x0C        TBA   ACC = TMP
0x0D        CLS   clear vram
0x0E        RST   reset all
0x0F        HLT   halt
0x10        INC   ACC = ACC+1
0x11        DEC   ACC = ACC-1
0x12        SHL   ACC = ACC<<
0x13        ROL   ACC = ACC<<
0x14        SHR   ACC = ACC>>
0x15        ROR   ACC = ACC>>
0x16        NOT   ACC = !ACC
0x17        RND   ACC = random
0x18        IN    ACC = [IN]
0x19        OUT   [OUT] = ACC
0x1A        PSH   SP = SP+1, [SP] = ACC
0x1B        POP   ACC = [SP-1], SP = SP-1
0x1C        RET   POP PC_H, POP PC_L
0x1D        RTI   RET + SEI
0x1E        SEC   Set Carry flag = 1
0x1F        CLC   Clear Carry flag = 0
```

### Jumps

```
0x20..0x27  JC    JMP if Carry
0x28..0x2F  JN    JMP if Negative
0x30..0x37  JZ    JMP if Zero
0x38..0x3F  JV    JMP if Overflow (not implemented in ALU)
0x40..0x47  JMP   PC = abs
0x48..0x4F  JSR   PSH PC_L, PSH PC_H, PC = abs
```

Jump instructions always target ROM (`0x800..0xFFF`). For jump opcodes, MSB of `Hi` selects the instruction variant (JC/JN, JZ/JV, JMP/JSR); the remaining three bits provide the target address.

### Pointer increment

```
0x50..0x53  INP   [abs10] = [abs]+1, set FLG
0x54..0x5F  nop
```

### Memory and ALU instructions

```
0x60..0x6B  STA   [abs/ptr] = ACC
0x6C..0x6F  nop
0x70..0x7F  LDA   ACC = [abs/ptr/imm], set FLG
0x80..0x8F  ADD   ACC = ACC + [abs/ptr/imm], set FLG
0x90..0x9F  ADC   ACC = ACC + [abs/ptr/imm] + FLG[c], set FLG
0xA0..0xAF  SUB   ACC = ACC - [abs/ptr/imm], set FLG
0xB0..0xBF  SBC   ACC = ACC - [abs/ptr/imm] + FLG[c], set FLG
0xC0..0xCF  AND   ACC = ACC && [abs/ptr/imm], set FLG
0xD0..0xDF  OR    ACC = ACC || [abs/ptr/imm], set FLG
0xE0..0xEF  XOR   ACC = ACC // [abs/ptr/imm], set FLG
0xF0..0xFF  CMP   ACC - [abs/ptr/imm], set FLG
```

## Addressing modes

**Data absolute addressing** :
```
Hi = 0x0..0x7 : RAM 0x000..0x7FF
Hi = 0xD..0xF : ROM 0xD00..0xFFF
Hi = 0x0..0x3, opcode 0x5 : increments 12 bit pointer in RAM range 0x000..0x3FF.
Hi = 0x4..0x7, opcode 0x5 : decrements 12 bit pointer in RAM range 0x000..0x3FF.
```
Absolute data addressing cannot directly access ROM addresses `0x800..0xCFF`, because `Hi` = `0x8..0xC` is reserved for indirect and immediate modes. This restriction does not prevent instruction fetches from those ROM addresses.

**Indirect addressing** :
```
Hi = 0x8..0xB : 12 bits pointer stored as 2 Bytes in RAM range 0x000..0x3FF.
```
**Immediate** :
```
Hi = 0xC, opcodes 0x7..0xF : next byte is immediate operand.
```

## Interrupts

If IE is set and an interrupt occurs, the decoder waits until the end of current instruction and switches to interrupt handling sequence.  
Interrupt handling sequence saves the PC on the stack, clears IE and jumps to 0xFFE.

0xFFE (2 bytes) must contain an instruction executed to handle interrupt request.  

```
.org $800
INIT:
   ...
   SEI ; enable interrupts
LOOP:
   ...
   JMP LOOP

ISR:
   PSH      ; save acc
   IN       ; read input to clear interrupt
   STA $000 ; store input at $000
   POP      ; restore acc
   RTI      ; return from interrupt

.org $FFE
   JMP ISR
```

At end of interruption service routine, you can use RET or RTI. As IE has been cleared at the start of interrupt you can choose to set it back or not.  
RET will not reset IE bit but RTI will.


## Opcodes table

```
+--------+----------------------+----------------------+----------------------+----------------------+
| Opcode | Hi = 0x0..0x7        | Hi = 0x8..0xB        | Hi = 0xC             | Hi = 0xD..0xF        |
+--------+----------------------+-----------+----------+----------------------+----------------------+
| 0x0    | NOP                              | ( Hi = 0xA..0xF) SEI, CLI, TBA, CLS, RST, HLT          |
+--------+----------------------------------+--------------------------------------------------------+
| 0x1    | INC, DEC, SHL, ROL, SHR, ROR, NOT, RND, IN, OUT, PSH, POP, RET, RTI, SEC, CLC             |
+--------+----------------------+--------------------------------------------------------------------+
| 0x2    | JC [abs]             | JN [abs]                                                           |
| 0x3    | JZ [abs]             | JV [abs]                                                           |
| 0x4    | JMP [abs]            | JSR [abs]                                                          |
|        | ROM 0x800..0xFFF                                                                          |
+--------+----------------------+--------------------------------------------------------------------+
| 0x5    | INP [abs] (Hi=0..3)  | Reserved                                                           |
|        | RAM 0x000..0x3FF     |                                                                    |
+--------+----------------------+----------------------+----------------------+----------------------+
| 0x6    | STA [abs]            | STA [ptr]            | Reserved                                    |
| 0x7    | LDA [abs]            | LDA [ptr]            | LDA #imm             | LDA [abs]            |
| 0x8    | ADD [abs]            | ADD [ptr]            | ADD #imm             | ADD [abs]            |
| 0x9    | ADC [abs]            | ADC [ptr]            | ADC #imm             | ADC [abs]            |
| 0xA    | SUB [abs]            | SUB [ptr]            | SUB #imm             | SUB [abs]            |
| 0xB    | SBC [abs]            | SBC [ptr]            | SBC #imm             | SBC [abs]            |
| 0xC    | AND [abs]            | AND [ptr]            | AND #imm             | AND [abs]            |
| 0xD    | OR  [abs]            | OR  [ptr]            | OR  #imm             | OR  [abs]            |
| 0xE    | XOR [abs]            | XOR [ptr]            | XOR #imm             | XOR [abs]            |
| 0xF    | CMP [abs]            | CMP [ptr]            | CMP #imm             | CMP [abs]            |
|        | RAM 0x000..0x7FF     | 2 Byte ptr in RAM    | Immediate 8-bit      | ROM 0xD00..0xFFF     |
|        |                      | 0x000..0x3FF         |                      |                      |
+--------+----------------------+----------------------+----------------------+----------------------+
```