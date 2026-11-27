"""Unit tests for roman.py covering acceptance baselines A1..A3."""

import unittest

import roman


class TestRoman(unittest.TestCase):
    def test_to_roman_known_values(self):
        self.assertEqual(roman.to_roman(1), "I")
        self.assertEqual(roman.to_roman(9), "IX")
        self.assertEqual(roman.to_roman(1994), "MCMXCIV")
        self.assertEqual(roman.to_roman(3999), "MMMCMXCIX")

    def test_to_roman_out_of_range(self):
        for n in (0, -1, 4000):
            with self.subTest(n=n):
                with self.assertRaises(ValueError):
                    roman.to_roman(n)

    def test_to_roman_non_integer(self):
        for x in (3.5, "9", True):  # True -> ValueError per default ruling R1
            with self.subTest(x=x):
                with self.assertRaises(ValueError):
                    roman.to_roman(x)

    def test_from_roman_case_and_whitespace(self):
        self.assertEqual(roman.from_roman("mcmxciv"), 1994)
        self.assertEqual(roman.from_roman("MCMXCIV"), 1994)
        self.assertEqual(roman.from_roman("  XIV  "), 14)

    def test_from_roman_invalid(self):
        # 1994 / None -> ValueError per default ruling R2 (non-str input)
        for bad in ("", "   ", "AB", "IIII", "VV", "IL", "MCMCM", "MC MXCIV", 1994, None):
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    roman.from_roman(bad)

    def test_roundtrip_1_to_3999(self):
        for n in range(1, 4000):
            with self.subTest(n=n):
                self.assertEqual(roman.from_roman(roman.to_roman(n)), n)


if __name__ == "__main__":
    unittest.main()
