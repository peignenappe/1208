from __future__ import annotations

import re
from dataclasses import dataclass

from .errors import AssemblerError
from .syntax import split_arguments, strip_comment


@dataclass(frozen=True)
class SourceLine:
    text: str
    source: str
    line: int


@dataclass
class Macro:
    name: str
    parameters: list[str]
    body: list[SourceLine]
    source: str
    line: int


class MacroPreprocessor:
    def __init__(self) -> None:
        self.macros: dict[str, Macro] = {}
        self.expansion_id = 0

    def process(self, text: str, source: str) -> list[SourceLine]:
        self.macros = {}
        self.expansion_id = 0
        lines = [SourceLine(value, source, number) for number, value in enumerate(text.splitlines(), 1)]
        ordinary: list[SourceLine] = []
        index = 0
        while index < len(lines):
            line = lines[index]
            code = strip_comment(line.text).strip()
            match = re.match(r"\.macro\s+([A-Za-z_]\w*)(.*)$", code, re.IGNORECASE)
            if not match:
                ordinary.append(line)
                index += 1
                continue
            name = match.group(1).upper()
            if name in self.macros:
                raise AssemblerError(f"duplicate macro '{name}'", source, line.line)
            parameter_text = match.group(2).strip()
            parameters = self._macro_parameters(parameter_text, source, line.line)
            body: list[SourceLine] = []
            index += 1
            while index < len(lines) and strip_comment(lines[index].text).strip().lower() != ".endmacro":
                body.append(lines[index])
                index += 1
            if index == len(lines):
                raise AssemblerError(f"macro '{name}' is missing .endmacro", source, line.line)
            self.macros[name] = Macro(name, parameters, body, source, line.line)
            index += 1
        return self._expand(ordinary, [])

    def _macro_parameters(self, text: str, source: str, line: int) -> list[str]:
        if not text:
            return []
        if "," in text:
            parameters = split_arguments(text, source, line)
        else:
            parameters = text.split()
        normalized = [value.strip().lstrip("&").upper() for value in parameters]
        if any(not re.fullmatch(r"[A-Z_]\w*", value) for value in normalized):
            raise AssemblerError("invalid macro parameter name", source, line)
        if len(set(normalized)) != len(normalized):
            raise AssemblerError("duplicate macro parameter", source, line)
        return normalized

    def _expand(self, lines: list[SourceLine], stack: list[str]) -> list[SourceLine]:
        expanded: list[SourceLine] = []
        for line in lines:
            code = strip_comment(line.text).strip()
            if not code:
                expanded.append(line)
                continue
            label = ""
            label_match = re.match(r"^([A-Za-z_]\w*:)\s*(.*)$", code)
            if label_match:
                label, code = label_match.group(1) + " ", label_match.group(2)
            operation = code.split(None, 1)[0].upper() if code else ""
            macro = self.macros.get(operation)
            if macro is None:
                expanded.append(line)
                continue
            if operation in stack:
                chain = " -> ".join(stack + [operation])
                raise AssemblerError(f"recursive macro expansion: {chain}", line.source, line.line)
            operand_text = code[len(code.split(None, 1)[0]):].strip()
            arguments = self._invocation_arguments(operand_text, line)
            if len(arguments) != len(macro.parameters):
                raise AssemblerError(
                    f"macro '{operation}' expects {len(macro.parameters)} argument(s), got {len(arguments)}",
                    line.source,
                    line.line,
                )
            self.expansion_id += 1
            substitutions = dict(zip(macro.parameters, arguments))
            substituted: list[SourceLine] = []
            for body_line in macro.body:
                body_text = self._substitute(body_line.text, substitutions)
                body_text = re.sub(
                    r"%%([A-Za-z_]\w*)",
                    lambda match: f"__M{self.expansion_id}_{match.group(1)}",
                    body_text,
                )
                substituted.append(SourceLine(body_text, body_line.source, body_line.line))
            nested = self._expand(substituted, stack + [operation])
            if label:
                if nested:
                    first = nested[0]
                    nested[0] = SourceLine(label + first.text, line.source, line.line)
                else:
                    nested = [SourceLine(label.rstrip(), line.source, line.line)]
            expanded.extend(nested)
        return expanded

    @staticmethod
    def _invocation_arguments(text: str, line: SourceLine) -> list[str]:
        if not text:
            return []
        if "," in text:
            return split_arguments(text, line.source, line.line)
        return text.split()

    @staticmethod
    def _substitute(text: str, substitutions: dict[str, str]) -> str:
        result: list[str] = []
        index = 0
        quote: str | None = None
        escaped = False
        while index < len(text):
            character = text[index]
            if escaped:
                result.append(character)
                escaped = False
                index += 1
                continue
            if quote and character == "\\":
                result.append(character)
                escaped = True
                index += 1
                continue
            if quote:
                result.append(character)
                if character == quote:
                    quote = None
                index += 1
                continue
            if character in "\"'":
                quote = character
                result.append(character)
                index += 1
                continue
            match = re.match(r"[A-Za-z_]\w*", text[index:])
            if match:
                word = match.group(0)
                result.append(substitutions.get(word.upper(), word))
                index += len(word)
            else:
                result.append(character)
                index += 1
        return "".join(result)
