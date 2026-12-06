# 1208 Assembler

Run from the repository root with:

```text
python -m assembler.main ./programs/demo/demo.asm
```

The assembler writes `program.bin` (exactly 2048 bytes), `program.lst`, and
`program.sym` next to the source file. Use `-o DIR` to select another output
directory.

Expressions use this precedence, from highest to lowest: unary `+ - ~ < >`,
`* / %`, `+ -`, `<< >>`, `&`, `^`, `|`. Division rounds down to an integer.
`<expr` and `>expr` select the low and high byte respectively.

Macro-local labels use `%%name:` and references such as `JMP %%name`. Each
macro expansion gives such labels a unique internal name.
