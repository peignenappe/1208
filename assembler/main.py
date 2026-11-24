from __future__ import annotations

import argparse
from pathlib import Path

from .assembler import assemble_text
from .errors import AssemblerError


def main() -> int:
    parser = argparse.ArgumentParser(description="Assemble CPU 1208 assembly source.")
    parser.add_argument("source", type=Path, help="input .asm file")
    parser.add_argument("-o", "--output-dir", type=Path, help="directory for .bin, .lst, and .sym files")
    arguments = parser.parse_args()
    source_path: Path = arguments.source
    output_dir: Path = arguments.output_dir or source_path.parent
    try:
        result = assemble_text(source_path.read_text(encoding="utf-8"), str(source_path))
        output_dir.mkdir(parents=True, exist_ok=True)
        base = source_path.stem
        (output_dir / f"{base}.bin").write_bytes(result.binary)
        (output_dir / f"{base}.lst").write_text(result.listing, encoding="utf-8")
        (output_dir / f"{base}.sym").write_text(result.symbol_table, encoding="utf-8")
    except (OSError, AssemblerError) as error:
        parser.exit(1, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
