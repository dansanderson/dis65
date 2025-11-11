#!/usr/bin/env python3

import unittest
from unittest.mock import patch, mock_open

from dis65 import (Disassembly, ByteBlock, Instruction, find_end_of_basic,
                   get_instructions, make_instruction_from_text, parse_addr,
                   disassemble, make_assembler_source, disassemble_file,
                   redisassemble_45gs02)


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
        instr_65c02 = get_instructions('65c02')
        self.assertEqual(instr_65c02[0x1A], ('INC', 'A', 1))

        # Test case 5: 65CE02 - check a 65CE02-specific instruction
        instr_65ce02 = get_instructions('65ce02')
        self.assertEqual(instr_65ce02[0x02], ('CLE', '', 1))

        # Test case 6: 45GS02 - should be same as 65CE02 for this function
        instr_45gs02 = get_instructions('45gs02')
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
        self.assertEqual(str(inst_no_addr), 'Instruction(ea: NOP)')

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

    def test_find_end_of_basic(self):
        # Address for BASIC 65
        address = 0x2001

        # Test case 1: One line of BASIC
        # 0x2001: 0B 20 -> next line is at $200B
        # 0x2003: 0A 00 -> line number 10
        # 0x2005: 99 22 48 49 22 00 -> SYS "HI"
        # 0x200B: 00 00 -> end of basic
        # Machine code starts at $200B (index 12)
        one_line_data = bytes([
            0x0B, 0x20, 0x0A, 0x00, 0x99, 0x22, 0x48, 0x49, 0x22, 0x00,
            0x00, 0x00, 0xA9, 0xFF, 0x8D, 0x00, 0xD0
        ])
        self.assertEqual(find_end_of_basic(one_line_data, address), 12)

        # Test case 2: Multi-line BASIC program
        # 0x2001: 0B 20 -> next line is at $200B
        # ... (line 1)
        # 0x200B: 16 20 -> next line is at $2016
        # ... (line 2)
        # 0x2016: 00 00 -> end of basic
        multi_line_data = bytes([
            # Line 1
            0x0B, 0x20, 0x0A, 0x00, 0x99, 0x22, 0x48, 0x49, 0x22, 0x00,
            # Line 2
            0x16, 0x20, 0x14, 0x00, 0x99, 0x22, 0x42, 0x59, 0x45, 0x22, 0x00,
            # End of BASIC
            0x00, 0x00, 0xA9, 0xFF
        ])
        self.assertEqual(find_end_of_basic(multi_line_data, address), 23)

        # Test case 3: No BASIC, just the end-of-program marker
        no_basic_data = bytes([0x00, 0x00, 0xA9, 0x01])
        self.assertEqual(find_end_of_basic(no_basic_data, address), 2)


class TestDis65HighLevel(unittest.TestCase):

    def test_disassemble_simple(self):
        data = bytes([0xA9, 0x42, 0x8D, 0x00, 0x02, 0xEA])
        dis = disassemble(data, '6502', 0xC000)
        self.assertEqual(len(dis.contents), 3)
        self.assertIsInstance(dis.contents[0], Instruction)
        self.assertEqual(dis.contents[0].instr, 'LDA')
        self.assertEqual(dis.contents[0].data, bytes([0xA9, 0x42]))
        self.assertIsInstance(dis.contents[1], Instruction)
        self.assertEqual(dis.contents[1].instr, 'STA')
        self.assertEqual(dis.contents[1].data, bytes([0x8D, 0x00, 0x02]))
        self.assertIsInstance(dis.contents[2], Instruction)
        self.assertEqual(dis.contents[2].instr, 'NOP')
        self.assertEqual(dis.contents[2].data, bytes([0xEA]))

    def test_disassemble_with_offset(self):
        data = bytes([0xDE, 0xAD, 0xA9, 0x42])
        dis = disassemble(data, '6502', 0xC000, offset=2)
        self.assertEqual(len(dis.contents), 2)
        self.assertIsInstance(dis.contents[0], ByteBlock)
        self.assertEqual(dis.contents[0].data, bytes([0xDE, 0xAD]))
        self.assertIsInstance(dis.contents[1], Instruction)
        self.assertEqual(dis.contents[1].instr, 'LDA')
        self.assertEqual(dis.contents[1].data, bytes([0xA9, 0x42]))

    def test_disassemble_with_basic(self):
        data = bytes([
            0x0C, 0x08, 0x0A, 0x00, 0x9E, 0x20, 0x32, 0x30, 0x36, 0x31, 0x00,
            0x00, 0x00,
            0xA9, 0xFF
        ])
        dis = disassemble(data, '6502', 0x0801, basic='2')
        self.assertEqual(len(dis.contents), 3)
        self.assertIsInstance(dis.contents[0], ByteBlock)
        self.assertIsInstance(dis.contents[1], ByteBlock)
        self.assertEqual(
            len(dis.contents[0].data) + len(dis.contents[1].data), 13)
        self.assertIsInstance(dis.contents[2], Instruction)
        self.assertEqual(dis.contents[2].instr, 'LDA')

    def test_disassemble_illegal_opcode(self):
        data = bytes([0x02])
        dis = disassemble(data, '6502', 0xC000)
        self.assertEqual(len(dis.contents), 1)
        self.assertIsInstance(dis.contents[0], Instruction)
        self.assertEqual(dis.contents[0].instr, 'ILL')

    def test_make_assembler_source_acme(self):
        dis = Disassembly('6502', 0xC000)
        dis.add_instruction(bytes([0xA9, 0x42]), 'LDA', '#$nn')
        dis.add_bytes(bytes([0xFF]))
        source = make_assembler_source(dis, 'acme', False)
        self.assertIn('!cpu 6502', source)
        self.assertIn('*=$c000', source)
        self.assertIn('lda #$42', source)
        self.assertIn('!byte $ff', source)

    def test_make_assembler_source_kickass(self):
        dis = Disassembly('65c02', 0x8000)
        dis.add_instruction(bytes([0x7C, 0x34, 0x12]), 'JMP', '($nnnn,X)')
        source = make_assembler_source(dis, 'kickass', False)
        self.assertIn('.cpu _65c02', source)
        self.assertIn('*=$8000', source)
        self.assertIn('jmp ($1234,X)', source)

    def test_make_assembler_source_none_annotated(self):
        dis = Disassembly('6502', 0xC000)
        dis.add_instruction(bytes([0xA9, 0x42]), 'LDA', '#$nn')
        dis.add_bytes(bytes([0xDE, 0xAD]))
        source = make_assembler_source(dis, 'none', True)
        self.assertIn('c000 a9 42    lda #$42', source)
        self.assertIn('c002          .byte $de, $ad', source)

    def test_instruction_to_assembler(self):
        inst = Instruction(bytes([0xAD, 0x34, 0x12]), 'LDA', '$nnnn')
        self.assertEqual(inst.to_assembler('none'), 'lda $1234')

        inst = Instruction(bytes([0xA1, 0x10]), 'LDA', '($nn,X)')
        self.assertEqual(inst.to_assembler('none'), 'lda ($10,X)')

        inst = Instruction(bytes([0xB1, 0x20]), 'LDA', '($nn),Y')
        self.assertEqual(inst.to_assembler('none'), 'lda ($20),Y')

        inst = Instruction(bytes([0x90, 0xF0]), 'BCC', '$rr')
        self.assertEqual(inst.to_assembler('none'), 'bcc $f0')

        inst = Instruction(bytes([0x0F, 0x30, 0x80]), 'BBR0', '$nn,$rr')
        self.assertEqual(inst.to_assembler('none'), 'bbr0 $30,$80')

    def test_byteblock_to_assembler(self):
        bb = ByteBlock(list(range(10)))
        self.assertEqual(
            bb.to_assembler('acme'),
            '!byte $00, $01, $02, $03, $04, $05, $06, $07\n!byte $08, $09')
        self.assertEqual(
            bb.to_assembler('kickass'),
            '.byte $00, $01, $02, $03, $04, $05, $06, $07\n.byte $08, $09')

    @patch(
        "builtins.open",
        new_callable=mock_open,
        read_data=b'\x01\x08\xa9\x42')
    def test_disassemble_file_prg(self, mock_file):
        dis = disassemble_file('test.prg', '6502', is_prg=True)
        mock_file.assert_called_with('test.prg', 'rb')
        self.assertEqual(dis.address, 0x0801)
        self.assertEqual(len(dis.contents), 1)
        self.assertEqual(dis.contents[0].instr, 'LDA')

    @patch("builtins.open", new_callable=mock_open, read_data=b'\xa9\x42')
    def test_disassemble_file_no_prg(self, mock_file):
        dis = disassemble_file(
            'test.bin', '6502', address=0xE000, is_prg=False)
        mock_file.assert_called_with('test.bin', 'rb')
        self.assertEqual(dis.address, 0xE000)
        self.assertEqual(len(dis.contents), 1)
        self.assertEqual(dis.contents[0].instr, 'LDA')

    @patch("dis65.disassemble")
    @patch(
        "builtins.open",
        new_callable=mock_open,
        read_data=b'\x00\x00\xa9\x42')
    def test_disassemble_file_basic_autodetect(
            self, mock_file, mock_disassemble):
        disassemble_file('test.bin', address=0x0800, is_prg=False)
        call_args = mock_disassemble.call_args[0]
        self.assertEqual(call_args[4], '2')

        disassemble_file('test.bin', address=0x2001, is_prg=False)
        call_args = mock_disassemble.call_args[0]
        self.assertEqual(call_args[4], '65')


class TestRedisassemble45gs02(unittest.TestCase):

    def test_eom_then_indirect_z(self):
        dis = Disassembly('45gs02', 0xC000)
        dis.add_instruction(bytes([0xEA]), 'EOM', '')
        dis.add_instruction(bytes([0x12]), 'ORA', '($nn),Z')
        redisassemble_45gs02(dis)
        self.assertEqual(len(dis.contents), 1)
        self.assertEqual(dis.contents[0].instr, 'ORA')
        self.assertEqual(dis.contents[0].addrmode, '[$nn],Z')

    def test_neg_neg_then_q_instr(self):
        dis = Disassembly('45gs02', 0xC000)
        dis.add_instruction(bytes([0x42]), 'NEG', 'A')
        dis.add_instruction(bytes([0x42]), 'NEG', 'A')
        dis.add_instruction(bytes([0xA9, 0x42]), 'LDA', '#$nn')
        redisassemble_45gs02(dis)
        self.assertEqual(len(dis.contents), 1)
        self.assertEqual(dis.contents[0].instr, 'LDQ')
        self.assertEqual(dis.contents[0].addrmode, '#$nn')

    def test_no_change(self):
        dis = Disassembly('45gs02', 0xC000)
        dis.add_instruction(bytes([0xA9, 0x42]), 'LDA', '#$nn')
        dis.add_instruction(bytes([0xEA]), 'NOP', '')
        original_contents = list(dis.contents)
        redisassemble_45gs02(dis)
        self.assertEqual(dis.contents, original_contents)

    def test_mixed_patterns(self):
        dis = Disassembly('45gs02', 0xC000)
        dis.add_instruction(bytes([0x42]), 'NEG', 'A')
        dis.add_instruction(bytes([0x42]), 'NEG', 'A')
        dis.add_instruction(bytes([0x69, 0x10]), 'ADC', '#$nn')
        dis.add_instruction(bytes([0xEA]), 'EOM', '')
        dis.add_instruction(bytes([0x72]), 'ADC', '($nn),Z')
        redisassemble_45gs02(dis)
        self.assertEqual(len(dis.contents), 2)
        self.assertEqual(dis.contents[0].instr, 'ADCQ')
        self.assertEqual(dis.contents[1].instr, 'ADC')
        self.assertEqual(dis.contents[1].addrmode, '[$nn],Z')

    def test_byteblock_resets_prefix(self):
        dis = Disassembly('45gs02', 0xC000)
        dis.add_instruction(bytes([0x42]), 'NEG', 'A')
        dis.add_bytes(bytes([0x00]))
        dis.add_instruction(bytes([0x42]), 'NEG', 'A')
        dis.add_instruction(bytes([0xA9, 0x42]), 'LDA', '#$nn')
        original_contents = list(dis.contents)
        redisassemble_45gs02(dis)
        self.assertEqual(len(dis.contents), 4)
        self.assertEqual(dis.contents[0].instr, 'NEG')
        self.assertIsInstance(dis.contents[1], ByteBlock)
        self.assertEqual(dis.contents[2].instr, 'NEG')
        self.assertEqual(dis.contents[3].instr, 'LDA')


    def test_neg_neg_eom_q_instr_indirect_z(self):
        dis = Disassembly('45gs02', 0xC000)
        dis.add_instruction(bytes([0x42]), 'NEG', 'A')
        dis.add_instruction(bytes([0x42]), 'NEG', 'A')
        dis.add_instruction(bytes([0xEA]), 'EOM', '')
        dis.add_instruction(bytes([0x12]), 'ORA', '($nn),Z')
        redisassemble_45gs02(dis)
        self.assertEqual(len(dis.contents), 1)
        self.assertEqual(dis.contents[0].instr, 'ORQ')
        self.assertEqual(dis.contents[0].addrmode, '[$nn],Z')


if __name__ == '__main__':
    unittest.main()
