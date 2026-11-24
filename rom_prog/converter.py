from __future__ import annotations

ROM_NAMES = ("A", "B", "C", "D")
ROM_SIZE = 256
BYTES_PER_ROM = ROM_SIZE * 2
IMAGE_SIZE = len(ROM_NAMES) * BYTES_PER_ROM


def convert_binary(binary: bytes) -> dict[str, str]:
    """Split a 2 KiB CPU image into four 256-line DLS ROM contents.

    CPU bytes are stored in address order. DLS expects each pair in reverse
    order on each line, with the higher-addressed byte written first.
    """
    if len(binary) != IMAGE_SIZE:
        raise ValueError(f"binary must be exactly {IMAGE_SIZE} bytes, got {len(binary)}")

    rom_files: dict[str, str] = {}
    for rom_index, name in enumerate(ROM_NAMES):
        start = rom_index * BYTES_PER_ROM
        chunk = binary[start:start + BYTES_PER_ROM]
        lines = [
            f"{chunk[offset + 1]:02X} {chunk[offset]:02X}"
            for offset in range(0, BYTES_PER_ROM, 2)
        ]
        rom_files[name] = "\n".join(lines) + "\n"
    return rom_files
