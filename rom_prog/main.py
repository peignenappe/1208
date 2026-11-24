from __future__ import annotations

import argparse
from pathlib import Path

from .converter import convert_binary
from .chip import find_chip_path, update_chip_internal_data


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert a 2 KiB CPU 1208 .bin image and update the 2KiB ROM chip."
    )
    parser.add_argument("binary", type=Path, help="input 2048-byte .bin file")
    arguments = parser.parse_args()
    binary_path: Path = arguments.binary

    try:
        rom_files = convert_binary(binary_path.read_bytes())
        update_chip_internal_data(find_chip_path(), rom_files, binary_path.name)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
