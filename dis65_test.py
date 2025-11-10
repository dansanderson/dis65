#!/usr/bin/env python3

import unittest

from dis65 import (Disassembly, ByteBlock, Instruction, get_instructions,
                   make_instruction_from_text, parse_addr)


class TestDis65(unittest.TestCase):

    def test_make_instruction_from_text(self):
        # Test case 1: Implied addressing mode (1 byte)
        self.assertEqual(
            make_instruction_from_text('00   BRK'),
            (0x00, ('BRK', '', 1))
        )

        # Test case 2: Accumulator addressing mode (1 byte)
        self.assertEqual(
            make_instruction_from_text('0A   ASL A'),
            (0x0A, ('ASL', 'A', 1))
        )

        # Test case 3: Immediate addressing mode (2 bytes)
        self.assertEqual(
            make_instruction_from_text('A9   LDA #$nn'),
            (0xA9, ('LDA', '#$nn', 2))
        )

        # Test case 4: Absolute addressing mode (3 bytes)
        self.assertEqual(
            make_instruction_from_text('4C   JMP $nnnn'),
            (0x4C, ('JMP', '$nnnn', 3))
        )

        # Test case 5: Relative addressing mode (2 bytes)
        self.assertEqual(
            make_instruction_from_text('10   BPL $rr'),
            (0x10, ('BPL', '$rr', 2))
        )

        # Test case 6: Zero Page,X addressing mode (2 bytes)
        self.assertEqual(
            make_instruction_from_text('15   ORA $nn,X'),
            (0x15, ('ORA', '$nn,X', 2))
        )

        # Test case 7: 16-bit relative addressing (3 bytes)
        self.assertEqual(
            make_instruction_from_text('13   BPL $rrrr'),
            (0x13, ('BPL', '$rrrr', 3))
        )

        # Test case 8: Invalid format
        with self.assertRaises(ValueError):
            make_instruction_from_text('invalid instruction')

    def test_parse_addr(self):
        # Test case 1: Decimal
        self.assertEqual(parse_addr('12345'), 12345)

        # Test case 2: Hex with '0x' prefix
        self.assertEqual(parse_addr('0xc000'), 0xc000)

        # Test case 3: Hex with '$' prefix
        self.assertEqual(parse_addr('$c000'), 0xc000)

        # Test case 4: Hex with uppercase letters
        self.assertEqual(parse_addr('0xFF'), 255)

        # Test case 5: Zero
        self.assertEqual(parse_addr('0'), 0)

        # Test case 6: Invalid format
        with self.assertRaises(ValueError):
            parse_addr('xyz')

    def test_get_instructions(self):
        # Test case 1: 6502 - legal opcode
        instr_6502 = get_instructions('6502')
        self.assertEqual(instr_6502[0xA9], ('LDA', '#$nn', 2))

        # Test case 2: 6502 - illegal opcode should be 'ILL'
        self.assertEqual(instr_6502[0x02], ('ILL', '', 1))

        # Test case 3: 6502ill - illegal opcode should have its name
        instr_6502ill = get_instructions('6502ill')
        self.assertEqual(instr_6502ill[0x02], ('KIL', '', 1))

        # Test case 4: 65C02 - check a 65C02-specific instruction
        instr_65c02 = get_instructions('65C02')
        self.assertEqual(instr_65c02[0x1A], ('INC', 'A', 1))

        # Test case 5: 65CE02 - check a 65CE02-specific instruction
        instr_65ce02 = get_instructions('65CE02')
        self.assertEqual(instr_65ce02[0x02], ('CLE', '', 1))

        # Test case 6: 45GS02 - should be same as 65CE02 for this function
        instr_45gs02 = get_instructions('45GS02')
        self.assertEqual(instr_45gs02[0x02], ('CLE', '', 1))
        self.assertEqual(instr_65ce02, instr_45gs02)

        # Test case 7: Invalid CPU
        with self.assertRaises(ValueError):
            get_instructions('z80')

        # Test case 8: Check total number of opcodes
        self.assertEqual(len(instr_6502), 256)

    def test_disassembly_classes(self):
        # Test ByteBlock
        bb = ByteBlock([0xDE, 0xAD, 0xBE, 0xEF])
        self.assertEqual(len(bb), 4)
        self.assertEqual(str(bb), 'ByteBlock(de ad be ef)')

        # Test Instruction
        inst = Instruction([0xA9, 0x42], 'LDA', '#$nn')
        self.assertEqual(len(inst), 2)
        self.assertEqual(str(inst), 'Instruction(a9 42: LDA #$nn)')

        # Test Instruction with no addressing mode
        inst_no_addr = Instruction([0xEA], 'NOP', '')
        self.assertEqual(len(inst_no_addr), 1)
        self.assertEqual(str(inst_no_addr), 'Instruction(ea: NOP )')

        # Test Disassembly class
        dis = Disassembly(cpu='6502', address=0xC000)
        self.assertEqual(dis.cpu, '6502')
        self.assertEqual(dis.address, 0xC000)
        self.assertEqual(dis.contents, [])

        dis.add_bytes([0x01, 0x02])
        self.assertIsInstance(dis.contents[0], ByteBlock)
        self.assertEqual(dis.contents[0].data, [0x01, 0x02])

        dis.add_instruction([0xA9, 0xFF], 'LDA', '#$nn')
        self.assertIsInstance(dis.contents[1], Instruction)
        self.assertEqual(dis.contents[1].data, [0xA9, 0xFF])


if __name__ == '__main__':
    unittest.main()
