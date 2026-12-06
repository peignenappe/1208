# 1208 BIN to DLS ROM converter

Convert the assembler's 2048-byte binary image and update the EEPROM JSON with:

```text
python -m rom_prog.main ./programs/demo/demo.bin
```

The command writes the converted data into the only `.json` file
in `/chip`; it exits with an error if that directory contains
zero or multiple JSON files.

DLS built-in **ROM 256x16** or **EEPROM 256x16** chips in the container
rom.json must be labelled A, B, C and D to be recognized by the ROM programmer.

The input image is split by address range into A (`0x800–0x9FF`), B
(`0xA00–0xBFF`), C (`0xC00–0xDFF`), and D (`0xE00–0xFFF`). The bytes on each
line are reversed to match DLS's right-to-left byte order, preserving the
previous conversion result.

Each ROM `InternalData` entry stores one 16-bit word per ROM line: the first
hexadecimal byte is the high byte and the second is the low byte.

The `Label` of the `LED` subchip is also set to the input binary's filename,
including the `.bin` extension.
