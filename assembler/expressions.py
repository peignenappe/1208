from __future__ import annotations

from collections.abc import Callable

from .errors import AssemblerError
from .syntax import decode_quoted


class ExpressionEvaluator:
    """Evaluate integer expressions with conventional arithmetic/bitwise precedence."""

    _precedence = {
        "|": 10,
        "^": 20,
        "&": 30,
        "<<": 40,
        ">>": 40,
        "+": 50,
        "-": 50,
        "*": 60,
        "/": 60,
        "%": 60,
    }

    def __init__(
        self,
        resolver: Callable[[str], int],
        source: str = "<input>",
        line: int | None = None,
    ):
        self.resolver = resolver
        self.source = source
        self.line = line
        self.tokens: list[tuple[str, int | str]] = []
        self.position = 0

    def evaluate(self, expression: str) -> int:
        self.tokens = self._tokenize(expression)
        self.position = 0
        if not self.tokens:
            self._error("empty expression")
        value = self._parse_expression(0)
        if self.position != len(self.tokens):
            self._error(f"unexpected token {self.tokens[self.position][1]!r}")
        return value

    def _error(self, message: str) -> None:
        raise AssemblerError(message, self.source, self.line)

    def _tokenize(self, expression: str) -> list[tuple[str, int | str]]:
        tokens: list[tuple[str, int | str]] = []
        index = 0
        expects_value = True
        while index < len(expression):
            character = expression[index]
            if character.isspace():
                index += 1
                continue
            if character == "'":
                end = self._quoted_end(expression, index)
                decoded = decode_quoted(expression[index:end], self.source, self.line or 0)
                tokens.append(("value", ord(decoded)))
                index = end
                expects_value = False
                continue
            if character == "$":
                end = index + 1
                while end < len(expression) and expression[end] in "0123456789abcdefABCDEF":
                    end += 1
                if end == index + 1:
                    self._error("hexadecimal literal requires at least one digit")
                tokens.append(("value", int(expression[index + 1:end], 16)))
                index = end
                expects_value = False
                continue
            if character == "%" and expects_value:
                end = index + 1
                while end < len(expression) and expression[end] in "01":
                    end += 1
                if end > index + 1 and (end == len(expression) or not expression[end].isalnum() and expression[end] != "_"):
                    tokens.append(("value", int(expression[index + 1:end], 2)))
                    index = end
                    expects_value = False
                    continue
            if character.isdigit():
                end = index + 1
                while end < len(expression) and expression[end].isdigit():
                    end += 1
                tokens.append(("value", int(expression[index:end], 10)))
                index = end
                expects_value = False
                continue
            if character.isalpha() or character == "_":
                end = index + 1
                while end < len(expression) and (expression[end].isalnum() or expression[end] == "_"):
                    end += 1
                tokens.append(("name", expression[index:end]))
                index = end
                expects_value = False
                continue
            if expression.startswith(("<<", ">>"), index):
                operator = expression[index:index + 2]
                tokens.append(("operator", operator))
                index += 2
                expects_value = True
                continue
            if character in "+-*/%&|^~()<>":
                tokens.append(("operator", character))
                index += 1
                expects_value = character not in ")]"
                continue
            self._error(f"invalid character {character!r} in expression")
        return tokens

    @staticmethod
    def _quoted_end(text: str, start: int) -> int:
        escaped = False
        for index in range(start + 1, len(text)):
            if escaped:
                escaped = False
            elif text[index] == "\\":
                escaped = True
            elif text[index] == "'":
                return index + 1
        return len(text)

    def _parse_expression(self, minimum_precedence: int) -> int:
        left = self._parse_prefix()
        while self.position < len(self.tokens):
            kind, token = self.tokens[self.position]
            if kind != "operator" or token not in self._precedence:
                break
            precedence = self._precedence[str(token)]
            if precedence < minimum_precedence:
                break
            self.position += 1
            right = self._parse_expression(precedence + 1)
            left = self._apply_binary(str(token), left, right)
        return left

    def _parse_prefix(self) -> int:
        if self.position >= len(self.tokens):
            self._error("expected an expression value")
        kind, token = self.tokens[self.position]
        self.position += 1
        if kind == "value":
            return int(token)
        if kind == "name":
            try:
                return self.resolver(str(token))
            except AssemblerError:
                raise
            except KeyError:
                self._error(f"undefined symbol '{token}'")
        if token == "(":
            value = self._parse_expression(0)
            if self.position >= len(self.tokens) or self.tokens[self.position] != ("operator", ")"):
                self._error("missing closing parenthesis")
            self.position += 1
            return value
        if token in ("+", "-", "~", "<", ">"):
            value = self._parse_expression(70)
            if token == "+":
                return value
            if token == "-":
                return -value
            if token == "~":
                return ~value
            return value & 0xFF if token == "<" else (value >> 8) & 0xFF
        self._error(f"expected a value, got {token!r}")

    def _apply_binary(self, operator: str, left: int, right: int) -> int:
        if operator in ("/", "%") and right == 0:
            self._error("division by zero")
        if operator in ("<<", ">>") and right < 0:
            self._error("shift count must be non-negative")
        operations = {
            "+": lambda: left + right,
            "-": lambda: left - right,
            "*": lambda: left * right,
            "/": lambda: left // right,
            "%": lambda: left % right,
            "&": lambda: left & right,
            "|": lambda: left | right,
            "^": lambda: left ^ right,
            "<<": lambda: left << right,
            ">>": lambda: left >> right,
        }
        try:
            return operations[operator]()
        except OverflowError:
            self._error("expression result is too large")
