# dis65

A simple disassembler for 6502, 65C02, 65CE02, and 45GS02 CPUs, and Commodore PRGs.

Usage: `python3 dis65.py [options] <filename>`

Options:

| Option | Description |
|-|-|
| `--address <addr>` | Starting address of the file, in decimal (no prefix) or hexadecimal (with `$` or `0x` prefix). Default is to derive from the file if it is a PRG, or 0 otherwise. |
| `--prg` | File is a PRG file with a two byte starting address header. If `--address` is specified, the two byte header is consumed, but ignored. Default is yes if filename ends in ".prg", no otherwise. |
| `--no-prg` | File is a binary file (without a two-byte address header). |
| `--offset <offset>` | Offset from start of file from which to start disassembly. Default is 0. |
| `--cpu <cpu>` | The CPU to assume. Either `6502`, `65C02`, `65CE02`, or `45GS02`. Default is `45GS02`. |
| `--basic <version>` | Assume the PRG starts with BASIC code. Supported versions are `2` and `65`. Default is derived from the starting address: $0800 is BASIC 2, $2001 is BASIC 65. |
| `--assembler <name>` | The output assembler syntax: `acme`, `kickass`, or `none`. Default is `none`. |
| `--annotated` | Output source with addresses and data on the same line, in hexadecimal. |

Examples:

```
python3 dis65.py file.prg

python3 dis65.py --prg file.dat

python3 dis65.py --address $1600 file.dat

python3 dis65.py --assembler acme file.prg

python3 dis65.py --annotated --offset 60 file.dat
```

Still to do:

* In 45gs02 mode, disassemble `EOM` then `... ($nn),Z` as `... [$nn],Z` for Acme (or "none") or `... (($nn)),Z` for Kickass. (The ambiguous case of a genuine End-of-Map instruction followed by a `... ($nn),Z` cannot be disambiguated. The only cost is hiding the `EOM` instruction from the output.)
* In 45gs02 mode, disassemble `NEG NEG` then certain instructions and addressing modes as "Q" register variants, being mindful of assembler-specific spellings.

This is a quickie v0.1 for now, barely tested. If you find this useful, please help [report bugs and feature requests](https://github.com/dansanderson/dis65/issues)!
