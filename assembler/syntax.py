from __future__ import annotations

from .errors import AssemblerError

ESCAPES = {
    "\\": "\\",
    '"': '"',
    "'": "'",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "0": "\0",
}


def strip_comment(text: str) -> str:
    quote: str | None = None
    escaped = False
    for index, character in enumerate(text):
        if escaped:
            escaped = False
        elif character == "\\" and quote:
            escaped = True
        elif quote:
            if character == quote:
                quote = None
        elif character in "\"'":
            quote = character
        elif character == ";":
            return text[:index]
    return text


def decode_quoted(text: str, source: str, line: int) -> str:
    if len(text) < 2 or text[0] not in "\"'" or text[-1] != text[0]:
        raise AssemblerError("malformed string or character literal", source, line)
    quote = text[0]
    result: list[str] = []
    index = 1
    while index < len(text) - 1:
        character = text[index]
        if character == "\\":
            index += 1
            if index >= len(text) - 1 or text[index] not in ESCAPES:
                raise AssemblerError("unknown or incomplete escape sequence", source, line)
            result.append(ESCAPES[text[index]])
        else:
            if character == quote:
                raise AssemblerError("unescaped quote in literal", source, line)
            result.append(character)
        index += 1
    decoded = "".join(result)
    if quote == "'" and (len(decoded) != 1 or ord(decoded) > 127):
        raise AssemblerError("character literal must contain one ASCII character", source, line)
    if quote == '"' and any(ord(character) > 127 for character in decoded):
        raise AssemblerError("strings must contain ASCII characters", source, line)
    return decoded


def split_arguments(text: str, source: str, line: int) -> list[str]:
    if not text.strip():
        return []
    result: list[str] = []
    start = 0
    quote: str | None = None
    escaped = False
    depth = 0
    for index, character in enumerate(text):
        if escaped:
            escaped = False
        elif character == "\\" and quote:
            escaped = True
        elif quote:
            if character == quote:
                quote = None
        elif character in "\"'":
            quote = character
        elif character in "([":
            depth += 1
        elif character in ")]":
            depth -= 1
            if depth < 0:
                raise AssemblerError("unbalanced delimiters", source, line)
        elif character == "," and depth == 0:
            value = text[start:index].strip()
            if not value:
                raise AssemblerError("empty operand", source, line)
            result.append(value)
            start = index + 1
    if quote or escaped or depth:
        raise AssemblerError("unterminated quote or unbalanced delimiters", source, line)
    value = text[start:].strip()
    if not value:
        raise AssemblerError("empty operand", source, line)
    result.append(value)
    return result
