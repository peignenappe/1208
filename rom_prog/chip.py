from __future__ import annotations

import json
import re
from json import JSONDecoder
from pathlib import Path

from .converter import ROM_NAMES, ROM_SIZE

CHIP_DIRECTORY = Path(__file__).resolve().parents[1] / "chip"
_ROM_LINE_PATTERN = re.compile(r"([0-9A-Fa-f]{2}) ([0-9A-Fa-f]{2})")


def find_chip_path() -> Path:
    """Return the sole JSON chip file in the chip directory."""
    chip_paths = sorted(CHIP_DIRECTORY.glob("*.json"))
    if len(chip_paths) != 1:
        raise ValueError(
            f"{CHIP_DIRECTORY} must contain exactly one .json file, "
            f"found {len(chip_paths)}"
        )
    return chip_paths[0]


def _rom_words(rom_contents: str, label: str) -> list[int]:
    lines = rom_contents.splitlines()
    if len(lines) != ROM_SIZE:
        raise ValueError(
            f"ROM {label} must contain exactly {ROM_SIZE} lines, got {len(lines)}"
        )

    words = []
    for line_number, line in enumerate(lines, start=1):
        match = _ROM_LINE_PATTERN.fullmatch(line)
        if match is None:
            raise ValueError(
                f"ROM {label} line {line_number} must contain two hexadecimal bytes"
            )
        high_byte, low_byte = match.groups()
        words.append(int(high_byte + low_byte, 16))
        
    """if label in ("C", "D"):
        words.append(0x0000)"""
    return words


def update_chip_internal_data(
    chip_path: Path, rom_contents: dict[str, str], binary_name: str
) -> None:
    """Update ROM data and the LED label while preserving the JSON formatting."""
    missing_roms = set(ROM_NAMES) - rom_contents.keys()
    if missing_roms:
        raise ValueError(f"missing ROM contents for: {', '.join(sorted(missing_roms))}")
    if not binary_name:
        raise ValueError("binary name must not be empty")

    words_by_label = {
        label: _rom_words(rom_contents[label], label) for label in ROM_NAMES
    }

    text = chip_path.read_text(encoding="utf-8")
    document = json.loads(text)
    if not isinstance(document, dict) or not isinstance(document.get("SubChips"), list):
        raise ValueError(f"{chip_path} must contain a JSON object with a SubChips list")

    found_labels: dict[str, int] = {}
    led_count = 0
    for chip in document["SubChips"]:
        if isinstance(chip, dict):
            if chip.get("Label") in ROM_NAMES:
                label = chip["Label"]
                found_labels[label] = found_labels.get(label, 0) + 1
            if chip.get("Name") == "LED":
                led_count += 1
    invalid_labels = {
        label: found_labels.get(label, 0)
        for label in ROM_NAMES
        if found_labels.get(label, 0) != 1
    }
    if invalid_labels:
        details = ", ".join(f"{label}: {count}" for label, count in invalid_labels.items())
        raise ValueError(f"{chip_path} must contain exactly one subchip for each ROM label ({details})")
    if led_count != 1:
        raise ValueError(f"{chip_path} must contain exactly one LED subchip, found {led_count}")

    subchips_match = re.search(r'"SubChips"\s*:\s*\[', text)
    if subchips_match is None:
        raise ValueError(f"{chip_path} does not contain a SubChips array")

    decoder = JSONDecoder()
    replacements: list[tuple[int, int, str]] = []
    cursor = subchips_match.end()
    labels_to_update = set(ROM_NAMES)
    led_updated = False
    while labels_to_update or not led_updated:
        while cursor < len(text) and (text[cursor].isspace() or text[cursor] == ","):
            cursor += 1
        if cursor >= len(text) or text[cursor] == "]":
            break

        chip, chip_end = decoder.raw_decode(text, cursor)
        if isinstance(chip, dict) and chip.get("Label") in labels_to_update:
            label = chip["Label"]
            chip_text = text[cursor:chip_end]
            internal_data_match = re.search(r'"InternalData"\s*:\s*', chip_text)
            if internal_data_match is None:
                raise ValueError(f"subchip {label} has no InternalData field")

            data_start = cursor + internal_data_match.end()
            current_data, data_end = decoder.raw_decode(text, data_start)
            if not isinstance(current_data, list):
                raise ValueError(f"subchip {label} InternalData must be an array")

            replacement = json.dumps(words_by_label[label], separators=(",", ":"))
            replacements.append((data_start, data_end, replacement))
            labels_to_update.remove(label)
        if isinstance(chip, dict) and chip.get("Name") == "LED":
            chip_text = text[cursor:chip_end]
            label_match = re.search(r'"Label"\s*:\s*', chip_text)
            if label_match is None:
                raise ValueError("LED subchip has no Label field")

            label_start = cursor + label_match.end()
            current_label, label_end = decoder.raw_decode(text, label_start)
            if not isinstance(current_label, str):
                raise ValueError("LED subchip Label must be a string")

            replacements.append(
                (label_start, label_end, json.dumps(binary_name, ensure_ascii=True))
            )
            led_updated = True
        cursor = chip_end

    if labels_to_update:
        raise ValueError(f"could not locate subchips: {', '.join(sorted(labels_to_update))}")
    if not led_updated:
        raise ValueError("could not locate the LED subchip")

    for start, end, replacement in reversed(replacements):
        text = text[:start] + replacement + text[end:]

    with chip_path.open("w", encoding="utf-8", newline="") as chip_file:
        chip_file.write(text)
