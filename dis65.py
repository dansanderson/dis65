#!/usr/bin/env python3

'''A simple disassembler for the 6502, 65C02, 65CE02, and 45GS02 CPUs.

Usage: python3 dis65.py [options] <filename>

Options:
    --address <addr>  Starting address of the file, in decimal (no prefix) or
                      hexadecimal (with "$" or "0x" prefix). Default is to
                      derive from the file if it is a PRG, or 0 otherwise.
    --prg   File is a PRG file with a two byte starting address header. If
            --address is specified, the two byte header is consumed, but
            ignored. Default is yes if filename ends in ".prg", no otherwise.
    --no-prg   File is a binary file (without a two-byte address header).
    --offset <offset>   Offset from start of file from which to start
                        disassembly. Default is 0.
    --cpu <cpu> The CPU to assume. Either 6502, 65C02, 65CE02, or 45GS02.
                Default is 45GS02.
    --basic <version>   Assume the PRG starts with BASIC code. Supported
                        versions are 2 and 65. Default is derived from the
                        starting address: $0800 is BASIC 2, $2001 is BASIC 65.
    --assembler <name>  The output assembler syntax: acme, kickass, or none.
                        Default is none.
    --annotated Output source with addresses and data on the same line, in
                hexadecimal.
'''

import argparse
import re
import sys

INSTRUCTIONS_TXT = {
    '6502': '''
00   BRK
01   ORA ($nn,X)
02   KIL
03   SLO ($nn,X)
04   NOP $nn
05   ORA $nn
06   ASL $nn
07   SLO $nn
08   PHP
09   ORA #$nn
0A   ASL A
0B   ANC #$nn
0C   NOP $nnnn
0D   ORA $nnnn
0E   ASL $nnnn
0F   SLO $nnnn
10   BPL $rr
11   ORA ($nn),Y
12   KIL
13   SLO ($nn),Y
14   NOP $nn,X
15   ORA $nn,X
16   ASL $nn,X
17   SLO $nn,X
18   CLC
19   ORA $nnnn,Y
1A   NOP
1B   SLO $nnnn,Y
1C   NOP $nnnn,X
1D   ORA $nnnn,X
1E   ASL $nnnn,X
1F   SLO $nnnn,X
20   JSR $nnnn
21   AND ($nn,X)
22   KIL
23   RLA ($nn,X)
24   BIT $nn
25   AND $nn
26   ROL $nn
27   RLA $nn
28   PLP
29   AND #$nn
2A   ROL A
2B   ANC #$nn
2C   BIT $nnnn
2D   AND $nnnn
2E   ROL $nnnn
2F   RLA $nnnn
30   BMI $rr
31   AND ($nn),Y
32   KIL
33   RLA ($nn),Y
34   NOP $nn,X
35   AND $nn,X
36   ROL $nn,X
37   RLA $nn,X
38   SEC
39   AND $nnnn,Y
3A   NOP
3B   RLA $nnnn,Y
3C   NOP $nnnn,X
3D   AND $nnnn,X
3E   ROL $nnnn,X
3F   RLA $nnnn,X
40   RTI
41   EOR ($nn,X)
42   KIL
43   SRE ($nn,X)
44   NOP $nn
45   EOR $nn
46   LSR $nn
47   SRE $nn
48   PHA
49   EOR #$nn
4A   LSR A
4B   ALR #$nn
4C   JMP $nnnn
4D   EOR $nnnn
4E   LSR $nnnn
4F   SRE $nnnn
50   BVC $rr
51   EOR ($nn),Y
52   KIL
53   SRE ($nn),Y
54   NOP $nn,X
55   EOR $nn,X
56   LSR $nn,X
57   SRE $nn,X
58   CLI
59   EOR $nnnn,Y
5A   NOP
5B   SRE $nnnn,Y
5C   NOP $nnnn,X
5D   EOR $nnnn,X
5E   LSR $nnnn,X
5F   SRE $nnnn,X
60   RTS
61   ADC ($nn,X)
62   KIL
63   RRA ($nn,X)
64   NOP $nn
65   ADC $nn
66   ROR $nn
67   RRA $nn
68   PLA
69   ADC #$nn
6A   ROR A
6B   ARR #$nn
6C   JMP ($nnnn)
6D   ADC $nnnn
6E   ROR $nnnn
6F   RRA $nnnn
70   BVS $rr
71   ADC ($nn),Y
72   KIL
73   RRA ($nn),Y
74   NOP $nn,X
75   ADC $nn,X
76   ROR $nn,X
77   RRA $nn,X
78   SEI
79   ADC $nnnn,Y
7A   NOP
7B   RRA $nnnn,Y
7C   NOP $nnnn,X
7D   ADC $nnnn,X
7E   ROR $nnnn,X
7F   RRA $nnnn,X
80   NOP #$nn
81   STA ($nn,X)
82   NOP #$nn
83   SAX ($nn,X)
84   STY $nn
85   STA $nn
86   STX $nn
87   SAX $nn
88   DEY
89   NOP #$nn
8A   TXA
8B   XAA #$nn
8C   STY $nnnn
8D   STA $nnnn
8E   STX $nnnn
8F   SAX $nnnn
90   BCC $rr
91   STA ($nn),Y
92   KIL
93   SHA ($nn),Y
94   STY $nn,X
95   STA $nn,X
96   STX $nn,Y
97   SAX $nn,Y
98   TYA
99   STA $nnnn,Y
9A   TXS
9B   TAS $nnnn,Y
9C   SHY $nnnn,X
9D   STA $nnnn,X
9E   SHX $nnnn,Y
9F   SHA $nnnn,Y
A0   LDY #$nn
A1   LDA ($nn,X)
A2   LDX #$nn
A3   LAX ($nn,X)
A4   LDY $nn
A5   LDA $nn
A6   LDX $nn
A7   LAX $nn
A8   TAY
A9   LDA #$nn
AA   TAX
AB   LAX #$nn
AC   LDY $nnnn
AD   LDA $nnnn
AE   LDX $nnnn
AF   LAX $nnnn
B0   BCS $rr
B1   LDA ($nn),Y
B2   KIL
B3   LAX ($nn),Y
B4   LDY $nn,X
B5   LDA $nn,X
B6   LDX $nn,Y
B7   LAX $nn,Y
B8   CLV
B9   LDA $nnnn,Y
BA   TSX
BB   LAS $nnnn,Y
BC   LDY $nnnn,X
BD   LDA $nnnn,X
BE   LDX $nnnn,Y
BF   LAX $nnnn,Y
C0   CPY #$nn
C1   CMP ($nn,X)
C2   NOP #$nn
C3   DCP ($nn,X)
C4   CPY $nn
C5   CMP $nn
C6   DEC $nn
C7   DCP $nn
C8   INY
C9   CMP #$nn
CA   DEX
CB   SBX #$nn
CC   CPY $nnnn
CD   CMP $nnnn
CE   DEC $nnnn
CF   DCP $nnnn
D0   BNE $rr
D1   CMP ($nn),Y
D2   KIL
D3   DCP ($nn),Y
D4   NOP $nn,X
D5   CMP $nn,X
D6   DEC $nn,X
D7   DCP $nn,X
D8   CLD
D9   CMP $nnnn,Y
DA   NOP
DB   DCP $nnnn,Y
DC   NOP $nnnn,X
DD   CMP $nnnn,X
DE   DEC $nnnn,X
DF   DCP $nnnn,X
E0   CPX #$nn
E1   SBC ($nn,X)
E2   NOP #$nn
E3   ISC ($nn,X)
E4   CPX $nn
E5   SBC $nn
E6   INC $nn
E7   ISC $nn
E8   INX
E9   SBC #$nn
EA   NOP
EB   SBC #$nn
EC   CPX $nnnn
ED   SBC $nnnn
EE   INC $nnnn
EF   ISC $nnnn
F0   BEQ $rr
F1   SBC ($nn),Y
F2   KIL
F3   ISC ($nn),Y
F4   NOP $nn,X
F5   SBC $nn,X
F6   INC $nn,X
F7   ISC $nn,X
F8   SED
F9   SBC $nnnn,Y
FA   NOP
FB   ISC $nnnn,Y
FC   NOP $nnnn,X
FD   SBC $nnnn,X
FE   INC $nnnn,X
FF   ISC $nnnn,X
''',
    '65c02': '''
00   BRK
01   ORA ($nn,X)
02   ILL
03   ILL
04   TSB $nn
05   ORA $nn
06   ASL $nn
07   RMB0 $nn
08   PHP
09   ORA #$nn
0A   ASL A
0B   ILL
0C   TSB $nnnn
0D   ORA $nnnn
0E   ASL $nnnn
0F   BBR0 $nn,$rr
10   BPL $rr
11   ORA ($nn),Y
12   ORA ($nn),Z
13   ILL
14   TRB $nn
15   ORA $nn,X
16   ASL $nn,X
17   RMB1 $nn
18   CLC
19   ORA $nnnn,Y
1A   INC A
1B   ILL
1C   TRB $nnnn
1D   ORA $nnnn,X
1E   ASL $nnnn,X
1F   BBR1 $nn,$rr
20   JSR $nnnn
21   AND ($nn,X)
22   ILL
23   ILL
24   BIT $nn
25   AND $nn
26   ROL $nn
27   RMB2 $nn
28   PLP
29   AND #$nn
2A   ROL A
2B   ILL
2C   BIT $nnnn
2D   AND $nnnn
2E   ROL $nnnn
2F   BBR2 $nn,$rr
30   BMI $rr
31   AND ($nn),Y
32   AND ($nn),Z
33   ILL
34   BIT $nn,X
35   AND $nn,X
36   ROL $nn,X
37   RMB3 $nn
38   SEC
39   AND $nnnn,Y
3A   DEC A
3b   ILL
3C   BIT $nnnn,X
3D   AND $nnnn,X
3E   ROL $nnnn,X
3F   BBR3 $nn,$rr
40   RTI
41   EOR ($nn,X)
42   ILL
43   ILL
44   ILL
45   EOR $nn
46   LSR $nn
47   RMB4 $nn
48   PHA
49   EOR #$nn
4A   LSR A
4B   ILL
4C   JMP $nnnn
4D   EOR $nnnn
4E   LSR $nnnn
4F   BBR4 $nn,$rr
50   BVC $rr
51   EOR ($nn),Y
52   EOR ($nn),Z
53   ILL
54   ILL
55   EOR $nn,X
56   LSR $nn,X
57   RMB5 $nn
58   CLI
59   EOR $nnnn,Y
5A   PHY
5B   ILL
5C   ILL
5D   EOR $nnnn,X
5E   LSR $nnnn,X
5F   BBR5 $nn,$rr
60   RTS
61   ADC ($nn,X)
62   ILL
63   ILL
64   STZ $nn
65   ADC $nn
66   ROR $nn
67   RMB6 $nn
68   PLA
69   ADC #$nn
6A   ROR A
6B   ILL
6C   JMP ($nnnn)
6D   ADC $nnnn
6E   ROR $nnnn
6F   BBR6 $nn,$rr
70   BVS $rr
71   ADC ($nn),Y
72   ADC ($nn),Z
73   ILL
74   STZ $nn,X
75   ADC $nn,X
76   ROR $nn,X
77   RMB7 $nn
78   SEI
79   ADC $nnnn,Y
7A   PLY
7B   ILL
7C   JMP ($nnnn,X)
7D   ADC $nnnn,X
7E   ROR $nnnn,X
7F   BBR7 $nn,$rr
80   BRA $rr
81   STA ($nn,X)
82   ILL
83   ILL
84   STY $nn
85   STA $nn
86   STX $nn
87   SMB0 $nn
88   DEY
89   BIT #$nn
8A   TXA
8B   ILL
8C   STY $nnnn
8D   STA $nnnn
8E   STX $nnnn
8F   BBS0 $nn,$rr
90   BCC $rr
91   STA ($nn),Y
92   STA ($nn),Z
93   ILL
94   STY $nn,X
95   STA $nn,X
96   STX $nn,Y
97   SMB1 $nn
98   TYA
99   STA $nnnn,Y
9A   TXS
9B   ILL
9C   STZ $nnnn
9D   STA $nnnn,X
9E   STZ $nnnn,X
9F   BBS1 $nn,$rr
A0   LDY #$nn
A1   LDA ($nn,X)
A2   LDX #$nn
A3   ILL
A4   LDY $nn
A5   LDA $nn
A6   LDX $nn
A7   SMB2 $nn
A8   TAY
A9   LDA #$nn
AA   TAX
AB   ILL
AC   LDY $nnnn
AD   LDA $nnnn
AE   LDX $nnnn
AF   BBS2 $nn,$rr
B0   BCS $rr
B1   LDA ($nn),Y
B2   LDA ($nn),Z
B3   ILL
B4   LDY $nn,X
B5   LDA $nn,X
B6   LDX $nn,Y
B7   SMB3 $nn
B8   CLV
B9   LDA $nnnn,Y
BA   TSX
BB   ILL
BC   LDY $nnnn,X
BD   LDA $nnnn,X
BE   LDX $nnnn,Y
BF   BBS3 $nn,$rr
C0   CPY #$nn
C1   CMP ($nn,X)
C2   ILL
C3   ILL
C4   CPY $nn
C5   CMP $nn
C6   DEC $nn
C7   SMB4 $nn
C8   INY
C9   CMP #$nn
CA   DEX
CB   WAI
CC   CPY $nnnn
CD   CMP $nnnn
CE   DEC $nnnn
CF   BBS4 $nn,$rr
D0   BNE $rr
D1   CMP ($nn),Y
D2   CMP ($nn),Z
D3   ILL
D4   ILL
D5   CMP $nn,X
D6   DEC $nn,X
D7   SMB5 $nn
D8   CLD
D9   CMP $nnnn,Y
DA   PHX
DB   STP
DC   ILL
DD   CMP $nnnn,X
DE   DEC $nnnn,X
DF   BBS5 $nn,$rr
E0   CPX #$nn
E1   SBC ($nn,X)
E2   ILL
E3   ILL
E4   CPX $nn
E5   SBC $nn
E6   INC $nn
E7   SMB6 $nn
E8   INX
E9   SBC #$nn
EA   NOP
EB   ILL
EC   CPX $nnnn
ED   SBC $nnnn
EE   INC $nnnn
EF   BBS6 $nn,$rr
F0   BEQ $rr
F1   SBC ($nn),Y
F2   SBC ($nn),Z
F3   ILL
F4   ILL
F5   SBC $nn,X
F6   INC $nn,X
F7   SMB7 $nn
F8   SED
F9   SBC $nnnn,Y
FA   PLX
FB   ILL
FC   ILL
FD   SBC $nnnn,X
FE   INC $nnnn,X
FF   BBS7 $nn,$rr
''',
    '65ce02': '''
00   BRK
01   ORA ($nn,X)
02   CLE
03   SEE
04   TSB $nn
05   ORA $nn
06   ASL $nn
07   RMB0 $nn
08   PHP
09   ORA #$nn
0A   ASL A
0B   TSY
0C   TSB $nnnn
0D   ORA $nnnn
0E   ASL $nnnn
0F   BBR0 $nn,$rr
10   BPL $rr
11   ORA ($nn),Y
12   ORA ($nn),Z
13   BPL $rrrr
14   TRB $nn
15   ORA $nn,X
16   ASL $nn,X
17   RMB1 $nn
18   CLC
19   ORA $nnnn,Y
1A   INC A
1B   INZ
1C   TRB $nnnn
1D   ORA $nnnn,X
1E   ASL $nnnn,X
1F   BBR1 $nn,$rr
20   JSR $nnnn
21   AND ($nn,X)
22   JSR ($nnnn)
23   JSR ($nnnn,X)
24   BIT $nn
25   AND $nn
26   ROL $nn
27   RMB2 $nn
28   PLP
29   AND #$nn
2A   ROL A
2B   TYS
2C   BIT $nnnn
2D   AND $nnnn
2E   ROL $nnnn
2F   BBR2 $nn,$rr
30   BMI $rr
31   AND ($nn),Y
32   AND ($nn),Z
33   BMI $rrrr
34   BIT $nn,X
35   AND $nn,X
36   ROL $nn,X
37   RMB3 $nn
38   SEC
39   AND $nnnn,Y
3A   DEC A
3b   DEZ
3C   BIT $nnnn,X
3D   AND $nnnn,X
3E   ROL $nnnn,X
3F   BBR3 $nn,$rr
40   RTI
41   EOR ($nn,X)
42   NEG A
43   ASR A
44   ASR $nn
45   EOR $nn
46   LSR $nn
47   RMB4 $nn
48   PHA
49   EOR #$nn
4A   LSR A
4B   TAZ
4C   JMP $nnnn
4D   EOR $nnnn
4E   LSR $nnnn
4F   BBR4 $nn,$rr
50   BVC $rr
51   EOR ($nn),Y
52   EOR ($nn),Z
53   BVC $rrrr
54   ASR $nn,X
55   EOR $nn,X
56   LSR $nn,X
57   RMB5 $nn
58   CLI
59   EOR $nnnn,Y
5A   PHY
5B   TAB
5C   MAP
5D   EOR $nnnn,X
5E   LSR $nnnn,X
5F   BBR5 $nn,$rr
60   RTS
61   ADC ($nn,X)
62   RTS #$nn
63   BSR $rrrr
64   STZ $nn
65   ADC $nn
66   ROR $nn
67   RMB6 $nn
68   PLA
69   ADC #$nn
6A   ROR A
6B   TZA
6C   JMP ($nnnn)
6D   ADC $nnnn
6E   ROR $nnnn
6F   BBR6 $nn,$rr
70   BVS $rr
71   ADC ($nn),Y
72   ADC ($nn),Z
73   BVS $rrrr
74   STZ $nn,X
75   ADC $nn,X
76   ROR $nn,X
77   RMB7 $nn
78   SEI
79   ADC $nnnn,Y
7A   PLY
7B   TBA
7C   JMP ($nnnn,X)
7D   ADC $nnnn,X
7E   ROR $nnnn,X
7F   BBR7 $nn,$rr
80   BRA $rr
81   STA ($nn,X)
82   STA ($nn,SP),Y
83   BRA $rrrr
84   STY $nn
85   STA $nn
86   STX $nn
87   SMB0 $nn
88   DEY
89   BIT #$nn
8A   TXA
8B   STY $nnnn,X
8C   STY $nnnn
8D   STA $nnnn
8E   STX $nnnn
8F   BBS0 $nn,$rr
90   BCC $rr
91   STA ($nn),Y
92   STA ($nn),Z
93   BCC $rrrr
94   STY $nn,X
95   STA $nn,X
96   STX $nn,Y
97   SMB1 $nn
98   TYA
99   STA $nnnn,Y
9A   TXS
9B   STX $nnnn,Y
9C   STZ $nnnn
9D   STA $nnnn,X
9E   STZ $nnnn,X
9F   BBS1 $nn,$rr
A0   LDY #$nn
A1   LDA ($nn,X)
A2   LDX #$nn
A3   LDZ #$nn
A4   LDY $nn
A5   LDA $nn
A6   LDX $nn
A7   SMB2 $nn
A8   TAY
A9   LDA #$nn
AA   TAX
AB   LDZ $nnnn
AC   LDY $nnnn
AD   LDA $nnnn
AE   LDX $nnnn
AF   BBS2 $nn,$rr
B0   BCS $rr
B1   LDA ($nn),Y
B2   LDA ($nn),Z
B3   BCS $rrrr
B4   LDY $nn,X
B5   LDA $nn,X
B6   LDX $nn,Y
B7   SMB3 $nn
B8   CLV
B9   LDA $nnnn,Y
BA   TSX
BB   LDZ $nnnn,X
BC   LDY $nnnn,X
BD   LDA $nnnn,X
BE   LDX $nnnn,Y
BF   BBS3 $nn,$rr
C0   CPY #$nn
C1   CMP ($nn,X)
C2   CPZ #$nn
C3   DEW $nn
C4   CPY $nn
C5   CMP $nn
C6   DEC $nn
C7   SMB4 $nn
C8   INY
C9   CMP #$nn
CA   DEX
CB   ASW $nnnn
CC   CPY $nnnn
CD   CMP $nnnn
CE   DEC $nnnn
CF   BBS4 $nn,$rr
D0   BNE $rr
D1   CMP ($nn),Y
D2   CMP ($nn),Z
D3   BNE $rrrr
D4   CPZ $nn
D5   CMP $nn,X
D6   DEC $nn,X
D7   SMB5 $nn
D8   CLD
D9   CMP $nnnn,Y
DA   PHX
DB   PHZ
DC   CPZ $nnnn
DD   CMP $nnnn,X
DE   DEC $nnnn,X
DF   BBS5 $nn,$rr
E0   CPX #$nn
E1   SBC ($nn,X)
E2   LDA ($nn,SP),Y
E3   INW $nn
E4   CPX $nn
E5   SBC $nn
E6   INC $nn
E7   SMB6 $nn
E8   INX
E9   SBC #$nn
EA   EOM
EB   ROW $nnnn
EC   CPX $nnnn
ED   SBC $nnnn
EE   INC $nnnn
EF   BBS6 $nn,$rr
F0   BEQ $rr
F1   SBC ($nn),Y
F2   SBC ($nn),Z
F3   BEQ $rrrr
F4   PHW #$nnnn
F5   SBC $nn,X
F6   INC $nn,X
F7   SMB7 $nn
F8   SED
F9   SBC $nnnn,Y
FA   PLX
FB   PLZ
FC   PHW $nnnn
FD   SBC $nnnn,X
FE   INC $nnnn,X
FF   BBS7 $nn,$rr
'''
}

ILLEGAL_6502 = set([
    0x02, 0x03, 0x04, 0x07, 0x0b, 0x0c, 0x0f,
    0x12, 0x13, 0x14, 0x17, 0x1a, 0x1b, 0x1c, 0x1f,
    0x22, 0x23, 0x27, 0x2b, 0x2f,
    0x32, 0x33, 0x34, 0x37, 0x3a, 0x3b, 0x3c, 0x3f,
    0x42, 0x43, 0x44, 0x47, 0x4b, 0x4f,
    0x52, 0x53, 0x54, 0x57, 0x5a, 0x5b, 0x5c, 0x5f,
    0x62, 0x63, 0x64, 0x67, 0x6b, 0x6f,
    0x72, 0x73, 0x74, 0x77, 0x7a, 0x7b, 0x7c, 0x7f,
    0x80, 0x82, 0x83, 0x87, 0x89, 0x8b, 0x8f,
    0x92, 0x93, 0x97, 0x9b, 0x9c, 0x9e, 0x9f,
    0xa3, 0xa7, 0xab, 0xaf,
    0xb2, 0xb3, 0xb7, 0xbb, 0xbf,
    0xc2, 0xc3, 0xc7, 0xcb, 0xcf,
    0xd2, 0xd3, 0xd4, 0xd7, 0xda, 0xdb, 0xdc, 0xdf,
    0xe2, 0xe3, 0xe7, 0xef,
    0xf2, 0xf3, 0xf4, 0xf7, 0xfa, 0xfb, 0xfc, 0xff
])


def make_instruction_from_text(txt):
    '''Parses a line of an instruction set specification (INSTRUCTIONS_TXT).

    Returns:
        (code, (instr, addrmode, instrlen))
    '''
    m = re.match(r'(..)   (\w+)\s?(.*)', txt)
    if m is None:
        raise ValueError('Not an instruction line')
    code_txt, instr, addrmode = m.groups()
    code = int(code_txt, 16)
    instrlen = 1
    if addrmode and ('$nnnn' in addrmode or '$rrrr' in addrmode):
        instrlen = 3
    else:
        if '$nn' in addrmode:
            instrlen += 1
        if '$rr' in addrmode:
            instrlen += 1
    return (code, (instr, addrmode, instrlen))


def get_instructions(cpu):
    '''Gets a map of code to instructions for a CPU.

    An instruction name of 'ILL' represents an illegal opcode. A CPU of
    '6502ill' has canonical names and lengths for the illegal opcodes instead
    of 'ILL'. The 65CE02 and 45GS02 have no illegal opcodes.

    45GS02 exclusive instructions are not represented in this data structure.
    The disassembler handles 45GS02 prefix codes separately.

    Args:
        cpu: '6502', '6502ill', '65c02', '65ce02', or '45gs02'.

    Returns:
        Map of opcode byte to (instruction name, address mode, instruction
        length).
    '''
    if cpu == '6502' or cpu == '6502ill':
        txt = INSTRUCTIONS_TXT['6502']
    elif cpu == '65c02':
        txt = INSTRUCTIONS_TXT['65c02']
    elif cpu == '65ce02' or cpu == '45gs02':
        txt = INSTRUCTIONS_TXT['65ce02']
    else:
        raise ValueError('Unknown CPU')

    lines = [line for line in txt.split('\n') if line.strip() != '']
    instructions = dict([make_instruction_from_text(line) for line in lines])

    if cpu == '6502':
        for illcode in ILLEGAL_6502:
            instructions[illcode] = ('ILL', '', 1)

    return instructions


class ByteBlock:
    '''A section of non-instruction bytes in disassembly.

    data: The raw bytes of the instruction.

    Supports len() and str().
    '''
    def __init__(self, data):
        self.data = data

    def __len__(self):
        return len(self.data)

    def __str__(self):
        return ('ByteBlock(' + ' '.join(f'{b:02x}' for b in self.data) + ')')

    def to_assembler(self, assembler):
        parts = []
        if assembler == 'acme':
            for i in range(0, len(self.data), 8):
                parts.append(
                    '!byte $' +
                    ', $'.join(f'{b:02x}' for b in self.data[i:i+8]))
        elif assembler == 'kickass' or assembler == 'none':
            for i in range(0, len(self.data), 8):
                parts.append(
                    '.byte $' +
                    ', $'.join(f'{b:02x}' for b in self.data[i:i+8]))
        else:
            raise ValueError('Unknown assembler')
        return '\n'.join(parts)


class Instruction:
    '''An instruction in disassembly.

    data: The raw bytes of the instruction.
    instr: The name of the instruction.
    addrmode: A string representation of the addressing mode of the
        instruction.

    Supports len() and str().
    '''
    def __init__(self, data, instr, addrmode):
        self.data = data
        self.instr = instr
        self.addrmode = addrmode

    def __len__(self):
        return len(self.data)

    def __str__(self):
        return (
            'Instruction(' + ' '.join(f'{b:02x}' for b in self.data) + ': ' +
            self.instr + (' ' if self.addrmode else '') + self.addrmode + ')')

    def to_assembler(self, assembler_unused):
        addr_str = self.addrmode
        # Note: order of checks matters here
        if '$nnnn' in addr_str:
            addr16 = self.data[2] << 8 | self.data[1]
            addr_str = addr_str.replace('$nnnn', f'${addr16:04x}')
        elif '$rrrr' in addr_str:
            addr16 = self.data[2] << 8 | self.data[1]
            addr_str = addr_str.replace('$rrrr', f'${addr16:04x}')
        elif '$nn,$rr' in addr_str:
            addr_str = addr_str.replace(
                '$nn', f'${self.data[1]:02x}').replace(
                    '$rr', f'${self.data[2]:02x}')
        elif '$nn' in addr_str:
            addr8 = self.data[1]
            addr_str = addr_str.replace('$nn', f'${addr8:02x}')
        elif '$rr' in addr_str:
            addr8 = self.data[1]
            addr_str = addr_str.replace('$rr', f'${addr8:02x}')

        instr_str = self.instr.lower()
        # TODO: assembler-specific spellings

        if addr_str:
            return f'{instr_str} {addr_str}'
        return instr_str


class Disassembly:
    '''The results of disassembly.

    cpu: The CPU, as a string.
    address: The starting address of the disassembly.
    contents: A list of ByteBlock or Instruction objects, in order of
        appearance.
    '''
    def __init__(self, cpu, address):
        self.cpu = cpu
        self.address = address
        self.contents = []

    def add_bytes(self, data):
        for i in range(0, len(data), 8):
            self.contents.append(ByteBlock(data[i:i+8]))

    def add_instruction(self, data, instr, addrmode):
        self.contents.append(Instruction(data, instr, addrmode))


def find_end_of_basic(data, address):
    '''Finds the index of the next byte after the end of the BASIC part of a
    Commodore PRG.

    Args:
        data: The data, not including the PRG starting address.
        address: The starting address, typically $0800 (C64) or $2001
            (C65/MEGA65).

    Returns:
        The index of the next byte after the end of the BASIC part.
    '''
    cur_idx = 0
    while cur_idx < len(data):
        next_addr = data[cur_idx + 1] << 8 | data[cur_idx]
        if next_addr == 0:
            break
        cur_idx = next_addr - address
    return cur_idx + 2


Q_INSTRS = {
    'LDA': 'LDQ',
    'STA': 'STQ',
    'ADC': 'ADCQ',
    'SBC': 'SBCQ',
    'CMP': 'CPQ',
    'EOR': 'EORQ',
    'AND': 'ANDQ',
    'BIT': 'BITQ',
    'ORA': 'ORQ',
    'ASL': 'ASLQ',
    'LSR': 'LSRQ',
    'ROL': 'ROLQ',
    'ROR': 'RORQ',
    'INC': 'INQ',
    'DEC': 'DEQ',
    'NEG': 'NEGQ'
}


def redisassemble_45gs02(dis):
    prefix = None
    deletes = []
    for i, item in enumerate(dis.contents):
        if isinstance(item, ByteBlock):
            prefix = None
        elif (item.instr == 'EOM' or item.instr == 'NEG') and prefix is None:
            prefix = item.instr
        elif item.instr == 'NEG' and prefix == 'NEG':
            prefix = 'NEGNEG'
        elif item.instr == 'EOM' and prefix == 'NEGNEG':
            prefix = 'NEGNEGEOM'
        elif prefix == 'EOM' and item.addrmode == '($nn),Z':
            item.addrmode = '[$nn],Z'
            deletes.append(i-1)
            prefix = None
        elif prefix == 'NEGNEG' and item.instr in Q_INSTRS:
            item.instr = Q_INSTRS[item.instr]
            deletes.append(i-2)
            deletes.append(i-1)
            prefix = None
        elif (prefix == 'NEGNEGEOM' and
              item.instr in Q_INSTRS and
              item.addrmode == '($nn),Z'):
            item.instr = Q_INSTRS[item.instr]
            item.addrmode = '[$nn],Z'
            deletes.append(i-3)
            deletes.append(i-2)
            deletes.append(i-1)
            prefix = None
        else:
            prefix = None
    for i in sorted(deletes, reverse=True):
        del dis.contents[i]


def disassemble(data, cpu, address, offset=0, basic=None):
    '''Disassembles binary data into a Disassembly data structure.

    Args:
        data: The binary data to disassemble, not including a PRG header.
        cpu: The string ID of the CPU: 6502, 65C02, 65CE02, 45GS02.
        address: The starting address of the binary data.
        offset: The offset of the first instruction to disassemble.
        basic: If True and offset == 0, calculate the offset by assuming
            the data starts with BASIC code.

    Returns:
        The populated Disassembly data structure.
    '''
    result = Disassembly(cpu, address)

    if offset == 0 and basic is not None:
        offset = find_end_of_basic(data, address)

    if offset > 0:
        result.add_bytes(data[:offset])
        data = data[offset:]

    instructions = get_instructions(cpu)

    cur_idx = 0
    while cur_idx < len(data):
        code = data[cur_idx]
        if code in instructions:
            instr, addrmode, instrlen = instructions[code]
            result.add_instruction(
                data[cur_idx:cur_idx + instrlen], instr, addrmode)
            cur_idx += instrlen
        else:
            result.add_bytes(data[cur_idx:cur_idx + 1])
            cur_idx += 1

    if cpu == '45gs02':
        redisassemble_45gs02(result)

    return result


def disassemble_file(
        filename, cpu='45gs02', address=None,
        is_prg=None, offset=0, basic=None):
    '''Disassembles a file into a Disassembly data structure.

    Args:
        filename: The name of the file to disassemble.
        cpu: The string ID of the CPU: 6502, 65C02, 65CE02, 45GS02.
        address: The starting address of the binary data, or None
            to derive it from a PRG-format file.
        is_prg: Force the assumption that this is/is not a PRG-format file.
            If None, derive it from the filename extension.
        offset: The offset of the first instruction to disassemble.
        basic: If True and offset == 0, calculate the offset by assuming
            the data starts with BASIC code.

    Returns:
        The populated Disassembly data structure.
    '''
    with open(filename, 'rb') as f:
        if is_prg:
            prg_header = f.read(2)
            if address is None:
                address = prg_header[1] << 8 | prg_header[0]
        else:
            if address is None:
                if basic == '2':
                    address = 0x0800
                elif basic == '65':
                    address = 0x2001
                else:
                    address = 0
        data = f.read()

    if basic is None:
        if address == 0x0800:
            basic = '2'
        elif address == 0x2001:
            basic = '65'

    return disassemble(data, cpu, address, offset, basic)


def parse_addr(s):
    '''Helper for argparse to parse a decimal or hex integer.'''
    s = s.lower()
    if s.startswith('0x'):
        return int(s[2:], 16)
    if s.startswith('$'):
        return int(s[1:], 16)
    return int(s, 10)


def make_assembler_source(disassembly_result, assembler, annotated):
    '''Generate source code for an assembler from the disassembly result.

    Args:
        disassembly_result: The populated Disassembly data.
        assembler: 'acme', 'kickass', or 'none'.
        annotated: If true, prefix every line with the address and data.

    Result:
        The assembler source, as a str.
    '''
    parts = []

    if assembler == 'acme':
        acme_cpu = {
            '6502': '6502',
            '6502ill': 'nmos6502',
            '65c02': '65c02',
            '65ce02': '65ce02',
            '45gs02': 'm65'
        }[disassembly_result.cpu]
        parts.append(f'!cpu {acme_cpu}\n')
        # TODO: would be fun to put the input filename here?
        parts.append('!to "program.prg",cbm\n')
        parts.append(f'*=${disassembly_result.address:04x}\n\n')

    elif assembler == 'kickass':
        kickass_cpu = {
            '6502': '_6502NoIllegals',
            '6502ill': '_6502',
            '65c02': '_65c02',
            '65ce02': '_65ce02',  # Just a guess
            '45gs02': '_45gs02'
        }[disassembly_result.cpu]
        parts.append(f'.cpu {kickass_cpu}\n')
        parts.append(f'*=${disassembly_result.address:04x}\n\n')

    # 'none' assembler skips the preamble

    cur_addr = disassembly_result.address
    for elem in disassembly_result.contents:
        if annotated:
            if isinstance(elem, Instruction):
                data_str = ' '.join(f'{b:02x}' for b in elem.data)
            else:
                data_str = ''
            parts.append(f'{cur_addr:04x} {data_str:9s}')
        parts.append(elem.to_assembler(assembler) + '\n')
        cur_addr += len(elem)

    return ''.join(parts)


def main(argv=None):
    '''Main entry point for the disassembler.'''
    if argv is None:
        argv = sys.argv[1:]

    parser = argparse.ArgumentParser(
        description='A simple disassembler for 65xx CPUs.')

    parser.add_argument('filename', help='The file to disassemble.')

    parser.add_argument(
        '--address', type=parse_addr,
        help='Starting address of the file (decimal or hex with $ or 0x).')

    prg_group = parser.add_mutually_exclusive_group()
    prg_group.add_argument(
        '--prg', dest='is_prg', action='store_true', default=None,
        help='File is a PRG file with a two-byte header. Default is to '
             'autodetect from .prg extension.')
    prg_group.add_argument(
        '--no-prg', dest='is_prg', action='store_false',
        help='File is a raw binary file.')

    parser.add_argument(
        '--offset', type=int, default=0,
        help='Offset from start of file to begin disassembly. Default is 0.')

    parser.add_argument(
        '--cpu', choices=['6502', '6502ill', '65c02', '65ce02', '45gs02'],
        default='45gs02', help='The CPU to assume. Default is 45gs02.')

    parser.add_argument(
        '--basic', choices=['2', '65'],
        help='Assume PRG starts with BASIC. Versions: 2, 65. Default is '
             'derived from start address, or none.')

    parser.add_argument(
        '--assembler', choices=['acme', 'kickass', 'none'], default='none',
        help='The output assembler syntax. Default is none.')

    parser.add_argument(
        '--annotated', action='store_true',
        help='Output with addresses and data on the same line.')

    args = parser.parse_args(argv)

    if args.is_prg is None:
        args.is_prg = args.filename.lower().endswith('.prg')

    disassembly_result = disassemble_file(
        args.filename, args.cpu, args.address, args.is_prg, args.offset,
        args.basic)

    assembler_source = make_assembler_source(
        disassembly_result, args.assembler, args.annotated)

    print(assembler_source)

    return 0


if __name__ == '__main__':
    sys.exit(main())
