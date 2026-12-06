# Overview

## Intro

**1208** is an experimental 8-bit microprocessor designed as a personal learning project to explore the fundamental principles of CPU architectures and digital logic.

The processor is implemented entirely in Digital Logic Sim, a digital circuit simulator created by Sebastian Lague. The project is intended for simulation only, with no physical hardware implementation planned.

Learn more about **1208** internal [architecture](./Architecture.md) and [instruction set](./Instruction_Set.md).

## Features

**8-bit data path** and **12-bit address bus**, providing a 4 KiB address space.

**Accumulator-based architecture**: most arithmetic and logical operations use an 8-bit accumulator (ACC), with a temporary register (TMP) and an ALU supporting many operations.

**ROM/RAM separation**: instructions and constants are stored in ROM, while RAM holds variables, pointers, the stack and video data.

**Memory-mapped display**: a 256-byte region of RAM acts as a framebuffer for a built-in 16×16 pixel display. Each pixel uses an `0bBBGGGRRR` 8-bit color format.

**I/O**: 1208 interfaces with external peripherals through direct I/O ports. The current implementation features an 8-button gamepad and a 1602-like LCD display.

**Interrupts**: an interrupt request pin is available, interrupts are maskable and can be enabled/disabled within code.

### Future upgrades

- replace IN/OUT with memory mapped ports
- improve ISA
- simplify instruction decoding

## Memory layout

| range | size | usage |
|:-----:|:-----:|---|
| `0x000..0x3FF` | 1 KiB | **RAM** General purpose, pointers |
| `0x400..0x5FF` | 512 B | **RAM** General purpose |
| `0x600..0x6FF` | 256 B | **VRAM** 16x16 display |
| `0x700..0x7FF` | 256 B | **RAM** Stack |
| `0x800..0xFFF` | 2 KiB | **ROM** Program code and constants |

`0xFFE..0xFFF` are reserved for the interrupt vector. The two bytes at this location contain the instruction executed when an interrupt is handled.

## Diagram

```
   ┌────────────────────────────────────────────────────────┐                                   
   │                     ADDRESS BUS 12b                    │                                   
   └──────▲───────────────▲───────────────▲──────────│──────┘                                   
          │               │               │          │                                   ╭─────╮
   ╭──────│───╮    ╭──────│───╮    ╭──────│───╮    ╭─▼───────────────────────╮    ╭──────│──╮  │
   │  PC 12b  │    │  SP 12b  │    │  MAR 12b │    │      MEM 4096 x 8b      │    │  IR 8b  │  │
   │   1HHH   │    │   0111   │    │   HHHH   │    │   RAM 2KiB + ROM 2KiB   │    │         │  │
   │   LLLL   │    │   LLLL   │    │   LLLL   │    │   0x000 > 0x7ff : RAM   │    │         │  │
   │   LLLL   │    │   LLLL   │    │   LLLL   │    │   0x800 > 0xfff : ROM   │    │         │  │
   ╰──▲────▲──╯    ╰──────────╯    ╰──▲────▲──╯    ╰──────────────────────▲──╯    ╰──────▲──╯  │
      │    │                          │    │                              │              │     │
╭─────╯────│───[HI 4b FROM DECODER]───╯    │                              │              │     │
│          │                               │                              │              │     │
│  ┌───────▼───────────────────────────────│──────────────────────────────▼──────────────│──┐  │
│  │                                          DATA BUS 8b                                   │  │
│  └───────────────────────▲───────────────▲──────────────────────────────▲──────────────│──┘  │
│                          │               │                              │              │     │
│                  ╭───────▼──╮    ╭───────▼──╮    ╭──────────────────────│──╮    ╭──────▼──╮  │
│                  │  ACC 8b  │    │  TMP 8b  │    │          ALU 8b         │    │   FLG   │  │
│                  │          │    │          │    │      16 operations      ─────►         │  │
│                  ╰───────│──╯    ╰────────│─╯    ╰──▲───────────────────▲──╯    ╰──────│──╯  │
│                          │                ╰─────────│───────────────────╯              │     │
│                          ╰──────────────────────────╯                                  │     │
│                                                                                        │     │
│  ╔═════════════════════════════════════════════════════════════════════════════════════▼══╗  │
╰───                             INSTRUCTION & ADDRESSING DECODER                           ◄──╯
   ╚════════════════════════════════════════════════════════════════════════════════════════╝   
```