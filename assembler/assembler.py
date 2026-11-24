from __future__ import annotations

import re
from dataclasses import dataclass, field

from .errors import AssemblerError
from .expressions import ExpressionEvaluator
from .instructions import JUMP_INSTRUCTIONS, MEMORY_INSTRUCTIONS, SHORT_INSTRUCTIONS
from .preprocessor import MacroPreprocessor, SourceLine
from .syntax import decode_quoted, split_arguments, strip_comment

ROM_START = 0x800
ROM_END = 0xFFF
ROM_SIZE = 0x800


@dataclass
class Statement:
    source_line: SourceLine
    raw: str
    label: str | None
    operation: str | None
    operand_text: str
    address: int = ROM_START
    size: int = 0
    arguments: list[str] = field(default_factory=list)


@dataclass
class Symbol:
    value: int
    kind: str
    source: str
    line: int


@dataclass
class AssemblyResult:
    binary: bytes
    listing: str
    symbol_table: str


class SymbolResolver:
    def __init__(
        self,
        labels: dict[str, Symbol],
        constants: dict[str, tuple[str, SourceLine]],
        *,
        allow_unresolved: bool = False,
    ):
        self.labels = labels
        self.constants = constants
        self.allow_unresolved = allow_unresolved
        self.resolving: list[str] = []
        self.constant_values: dict[str, int] = {}

    def resolve(self, name: str) -> int:
        key = name.upper()
        if key in self.labels:
            return self.labels[key].value
        if key in self.constant_values:
            return self.constant_values[key]
        if key not in self.constants:
            if self.allow_unresolved:
                return 0
            raise KeyError(key)
        if key in self.resolving:
            chain = " -> ".join(self.resolving + [key])
            definition = self.constants[key][1]
            raise AssemblerError(f"circular constant definition: {chain}", definition.source, definition.line)
        expression, source_line = self.constants[key]
        self.resolving.append(key)
        try:
            value = evaluate_expression(expression, self, source_line)
            self.constant_values[key] = value
            return value
        finally:
            self.resolving.pop()

    def symbols(self) -> dict[str, Symbol]:
        result = dict(self.labels)
        for name, (_, source_line) in self.constants.items():
            result[name] = Symbol(self.resolve(name), "constant", source_line.source, source_line.line)
        return result


def evaluate_expression(expression: str, resolver: SymbolResolver, source_line: SourceLine) -> int:
    return ExpressionEvaluator(resolver.resolve, source_line.source, source_line.line).evaluate(expression)


def assemble_text(text: str, source_name: str = "<input>") -> AssemblyResult:
    expanded = MacroPreprocessor().process(text, source_name)
    statements, constants = _parse(expanded)
    previous: dict[str, Symbol] = {}
    previous_layout: tuple[object, ...] | None = None
    labels: dict[str, Symbol] = {}
    for _ in range(16):
        labels = _layout(statements, constants, strict=False, previous=previous)
        layout = (
            tuple(sorted((name, symbol.value) for name, symbol in labels.items())),
            tuple((statement.address, statement.size) for statement in statements),
        )
        if layout == previous_layout:
            break
        previous_layout = layout
        previous = labels
    else:
        raise AssemblerError("layout expressions do not resolve consistently", source_name)
    labels = _layout(statements, constants, strict=True, previous=labels)
    resolver = SymbolResolver(labels, constants)
    symbols = resolver.symbols()
    binary, listing = _emit(statements, resolver)
    symbol_table = _format_symbols(symbols)
    return AssemblyResult(binary, listing, symbol_table)


def _parse(lines: list[SourceLine]) -> tuple[list[Statement], dict[str, tuple[str, SourceLine]]]:
    statements: list[Statement] = []
    constants: dict[str, tuple[str, SourceLine]] = {}
    declared_labels: dict[str, SourceLine] = {}
    for source_line in lines:
        raw = source_line.text.rstrip()
        code = strip_comment(raw).strip()
        if not code:
            continue
        label = None
        match = re.match(r"^([A-Za-z_]\w*):\s*(.*)$", code)
        if match:
            label = match.group(1).upper()
            code = match.group(2).strip()
            if label in declared_labels or label in constants:
                raise AssemblerError(f"duplicate symbol '{label}'", source_line.source, source_line.line)
            declared_labels[label] = source_line
        if not code:
            statements.append(Statement(source_line, raw, label, None, ""))
            continue
        parts = code.split(None, 1)
        operation = parts[0].upper()
        operand_text = parts[1].strip() if len(parts) > 1 else ""
        if operation == ".EQU":
            if label:
                raise AssemblerError("a label cannot precede .equ", source_line.source, source_line.line)
            name, expression = _parse_equ(operand_text, source_line)
            key = name.upper()
            if key in constants or key in declared_labels:
                raise AssemblerError(f"duplicate symbol '{key}'", source_line.source, source_line.line)
            constants[key] = (expression, source_line)
            statements.append(Statement(source_line, raw, None, operation, operand_text, arguments=[name, expression]))
            continue
        if operation.startswith(".") and operation not in (".ORG", ".BYTE", ".FILL"):
            raise AssemblerError(f"unknown directive '{operation}'", source_line.source, source_line.line)
        if operation in (".ORG", ".BYTE", ".FILL"):
            arguments = split_arguments(operand_text, source_line.source, source_line.line)
            if operation == ".ORG" and len(arguments) != 1:
                raise AssemblerError(".org expects one operand", source_line.source, source_line.line)
            if operation == ".FILL" and len(arguments) != 2:
                raise AssemblerError(".fill expects a count and a byte value", source_line.source, source_line.line)
            if operation == ".BYTE" and not arguments:
                raise AssemblerError(".byte expects at least one operand", source_line.source, source_line.line)
        else:
            known_instruction = (
                operation in SHORT_INSTRUCTIONS
                or operation in JUMP_INSTRUCTIONS
                or operation in MEMORY_INSTRUCTIONS
                or operation in ("INP", "DEP")
            )
            arguments = (
                split_arguments(operand_text, source_line.source, source_line.line)
                if known_instruction and operand_text
                else []
            )
            if known_instruction and operation not in SHORT_INSTRUCTIONS and len(arguments) > 1:
                raise AssemblerError(f"{operation} expects one operand", source_line.source, source_line.line)
        statements.append(Statement(source_line, raw, label, operation, operand_text, arguments=arguments))
    return statements, constants


def _parse_equ(text: str, source_line: SourceLine) -> tuple[str, str]:
    if "," in text:
        arguments = split_arguments(text, source_line.source, source_line.line)
        if len(arguments) != 2:
            raise AssemblerError(".equ expects a name and an expression", source_line.source, source_line.line)
        name, expression = arguments
    else:
        parts = text.split(None, 1)
        if len(parts) != 2:
            raise AssemblerError(".equ expects a name and an expression", source_line.source, source_line.line)
        name, expression = parts
    if not re.fullmatch(r"[A-Za-z_]\w*", name):
        raise AssemblerError("invalid .equ symbol name", source_line.source, source_line.line)
    if not expression.strip():
        raise AssemblerError(".equ expression cannot be empty", source_line.source, source_line.line)
    return name, expression.strip()


def _layout(
    statements: list[Statement],
    constants: dict[str, tuple[str, SourceLine]],
    strict: bool,
    previous: dict[str, Symbol] | None = None,
) -> dict[str, Symbol]:
    labels: dict[str, Symbol] = {}
    cursor = ROM_START
    resolver = SymbolResolver(previous or {}, constants, allow_unresolved=not strict)
    for statement in statements:
        statement.address = cursor
        if statement.label:
            if cursor > ROM_END:
                raise AssemblerError("label is outside ROM", statement.source_line.source, statement.source_line.line)
            labels[statement.label] = Symbol(cursor, "label", statement.source_line.source, statement.source_line.line)
        operation = statement.operation
        if operation is None or operation == ".EQU":
            statement.size = 0
        elif operation == ".ORG":
            address = evaluate_expression(statement.arguments[0], resolver, statement.source_line)
            if not ROM_START <= address <= ROM_END:
                if strict:
                    raise AssemblerError(".org address must be in 0x800..0xFFF", statement.source_line.source, statement.source_line.line)
                address = ROM_START
            cursor = address
            statement.address = cursor
            statement.size = 0
        elif operation == ".BYTE":
            statement.size = sum(_byte_item_size(value, statement.source_line) for value in statement.arguments)
        elif operation == ".FILL":
            count = evaluate_expression(statement.arguments[0], resolver, statement.source_line)
            if count < 0:
                raise AssemblerError(".fill count cannot be negative", statement.source_line.source, statement.source_line.line)
            statement.size = count
        else:
            statement.size = _instruction_size(statement)
        if operation != ".ORG":
            cursor += statement.size
        if cursor > ROM_END + 1:
            raise AssemblerError("program exceeds 2 KiB ROM capacity", statement.source_line.source, statement.source_line.line)
    if strict:
        final_resolver = SymbolResolver(labels, constants)
        for statement in statements:
            if statement.operation == ".ORG":
                address = evaluate_expression(statement.arguments[0], final_resolver, statement.source_line)
                if address != statement.address:
                    raise AssemblerError(
                        ".org address depends on a label and does not resolve consistently",
                        statement.source_line.source,
                        statement.source_line.line,
                    )
            elif statement.operation == ".FILL":
                count = evaluate_expression(statement.arguments[0], final_resolver, statement.source_line)
                if count != statement.size:
                    raise AssemblerError(
                        ".fill count depends on a label and does not resolve consistently",
                        statement.source_line.source,
                        statement.source_line.line,
                    )
        return labels
    return labels


def _instruction_size(statement: Statement) -> int:
    operation = statement.operation or ""
    if operation in SHORT_INSTRUCTIONS:
        if statement.operand_text:
            raise AssemblerError(f"{operation} does not take an operand", statement.source_line.source, statement.source_line.line)
        return 1
    if operation in JUMP_INSTRUCTIONS or operation in ("INP", "DEP") or operation in MEMORY_INSTRUCTIONS:
        if not statement.operand_text:
            raise AssemblerError(f"{operation} expects one operand", statement.source_line.source, statement.source_line.line)
        return 2
    raise AssemblerError(f"unknown mnemonic or macro '{operation}'", statement.source_line.source, statement.source_line.line)


def _byte_item_size(item: str, source_line: SourceLine) -> int:
    if item.startswith('"'):
        return len(decode_quoted(item, source_line.source, source_line.line))
    if item.startswith("'"):
        decode_quoted(item, source_line.source, source_line.line)
    return 1


def _emit(
    statements: list[Statement],
    resolver: SymbolResolver,
) -> tuple[bytes, str]:
    rom = bytearray(ROM_SIZE)
    occupied: set[int] = set()
    listing: list[str] = []
    for statement in statements:
        operation = statement.operation
        emitted: list[int] = []
        if operation == ".BYTE":
            for item in statement.arguments:
                if item.startswith('"'):
                    emitted.extend(ord(character) for character in decode_quoted(item, statement.source_line.source, statement.source_line.line))
                elif item.startswith("'"):
                    emitted.append(ord(decode_quoted(item, statement.source_line.source, statement.source_line.line)))
                else:
                    value = _eval(item, resolver, statement)
                    if not -128 <= value <= 255:
                        raise AssemblerError(".byte value must be in -128..255", statement.source_line.source, statement.source_line.line)
                    emitted.append(value & 0xFF)
        elif operation == ".FILL":
            count = _eval(statement.arguments[0], resolver, statement)
            value = _eval(statement.arguments[1], resolver, statement)
            if count < 0:
                raise AssemblerError(".fill count cannot be negative", statement.source_line.source, statement.source_line.line)
            if not 0 <= value <= 255:
                raise AssemblerError(".fill value must be in 0..255", statement.source_line.source, statement.source_line.line)
            emitted = [value] * count
        elif operation and not operation.startswith("."):
            emitted = _encode_instruction(statement, resolver)

        if len(emitted) != statement.size:
            raise AssemblerError("internal assembly size mismatch", statement.source_line.source, statement.source_line.line)
        for offset, value in enumerate(emitted):
            address = statement.address + offset
            if not ROM_START <= address <= ROM_END:
                raise AssemblerError("emitted byte is outside ROM", statement.source_line.source, statement.source_line.line)
            if address in occupied:
                raise AssemblerError(f"emitted bytes overlap at 0x{address:03X}", statement.source_line.source, statement.source_line.line)
            occupied.add(address)
            rom[address - ROM_START] = value
        listing_source = statement.raw.strip()
        label_text = ""
        if statement.label:
            listing_source = re.sub(
                rf"^{re.escape(statement.label)}:\s*",
                "",
                listing_source,
                count=1,
                flags=re.IGNORECASE,
            )
            label_text = f"{statement.label}: "
        byte_text = " ".join(f"{value:02X}" for value in emitted)
        if emitted or statement.label or operation in (".ORG", ".EQU"):
            listing.append(f"{statement.address:04X}  {byte_text:<17} {label_text}{listing_source}")
    return bytes(rom), "\n".join(listing) + ("\n" if listing else "")


def _eval(expression: str, resolver: SymbolResolver, statement: Statement) -> int:
    return evaluate_expression(expression, resolver, statement.source_line)


def _encode_instruction(statement: Statement, resolver: SymbolResolver) -> list[int]:
    operation = statement.operation or ""
    source_line = statement.source_line
    operand = statement.operand_text.strip()
    if operation in SHORT_INSTRUCTIONS:
        return [SHORT_INSTRUCTIONS[operation]]
    if operation in JUMP_INSTRUCTIONS:
        target = _eval(operand, resolver, statement)
        if not ROM_START <= target <= ROM_END:
            raise AssemblerError("jump target must be in 0x800..0xFFF", source_line.source, source_line.line)
        opcode = JUMP_INSTRUCTIONS[operation] | ((target >> 8) & 0x07)
        return [opcode, target & 0xFF]
    if operation in ("INP", "DEP"):
        address = _eval(operand, resolver, statement)
        if not 0 <= address <= 0x3FF:
            raise AssemblerError(f"{operation} pointer location must be in 0x000..0x3FF", source_line.source, source_line.line)
        encoded = address + (0x400 if operation == "DEP" else 0)
        opcode = (0x50 if operation == "INP" else 0x50) + ((encoded >> 8) & 0x0F)
        return [opcode, encoded & 0xFF]
    base = MEMORY_INSTRUCTIONS[operation]
    mode, value = _memory_operand(operand, source_line)
    if mode == "immediate":
        if operation == "STA":
            raise AssemblerError("STA does not support immediate addressing", source_line.source, source_line.line)
        immediate = _eval(value, resolver, statement)
        if not 0 <= immediate <= 255:
            raise AssemblerError("immediate value must be in 0..255", source_line.source, source_line.line)
        return [base | 0x0C, immediate]
    address = _eval(value, resolver, statement)
    if mode == "indirect":
        if not 0 <= address <= 0x3FF:
            raise AssemblerError("indirect pointer location must be in 0x000..0x3FF", source_line.source, source_line.line)
        return [base | 0x08 | ((address >> 8) & 0x03), address & 0xFF]
    if 0 <= address <= 0x7FF:
        return [base | ((address >> 8) & 0x07), address & 0xFF]
    if operation == "STA":
        raise AssemblerError("STA absolute address must be in RAM 0x000..0x7FF", source_line.source, source_line.line)
    if 0xD00 <= address <= ROM_END:
        return [base | ((address >> 8) & 0x0F), address & 0xFF]
    if 0x800 <= address <= 0xCFF:
        raise AssemblerError("absolute ROM data access is only available in 0xD00..0xFFF", source_line.source, source_line.line)
    raise AssemblerError("absolute address must be in RAM 0x000..0x7FF or ROM 0xD00..0xFFF", source_line.source, source_line.line)


def _memory_operand(operand: str, source_line: SourceLine) -> tuple[str, str]:
    if operand.startswith("#"):
        expression = operand[1:].strip()
        if not expression:
            raise AssemblerError("immediate operand is empty", source_line.source, source_line.line)
        return "immediate", expression
    if operand.startswith("[") and operand.endswith("]"):
        expression = operand[1:-1].strip()
        if not expression:
            raise AssemblerError("indirect operand is empty", source_line.source, source_line.line)
        return "indirect", expression
    if operand.startswith("[") or operand.endswith("]"):
        raise AssemblerError("malformed indirect operand", source_line.source, source_line.line)
    return "absolute", operand


def _format_symbols(symbols: dict[str, Symbol]) -> str:
    lines = ["NAME       VALUE  TYPE"]
    for name in sorted(symbols):
        symbol = symbols[name]
        value = f"-0x{-symbol.value:03X}" if symbol.value < 0 else f"0x{symbol.value:03X}"
        lines.append(f"{name:<10} {value:<6} {symbol.kind}")
    return "\n".join(lines) + "\n"
