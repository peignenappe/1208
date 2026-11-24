class AssemblerError(Exception):
    def __init__(self, message: str, source: str = "<input>", line: int | None = None):
        self.message = message
        self.source = source
        self.line = line
        location = f"{source}:{line}" if line is not None else source
        super().__init__(f"{location}: {message}")
