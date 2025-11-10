#!/usr/bin/env python3

import unittest

from dis65 import make_instruction_from_text, parse_addr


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


if __name__ == '__main__':
    unittest.main()
