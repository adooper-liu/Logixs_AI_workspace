"""Roman numeral conversion utilities.

to_roman(n):  1..3999 -> Roman numeral string (e.g. 1994 -> "MCMXCIV")
from_roman(s): Roman numeral string -> int (case-insensitive, tolerates
              surrounding whitespace)

Out-of-domain or malformed input raises ValueError.
"""

import re

# Greedy subtraction table (descending value).
_TO_ROMAN_TABLE = (
    (1000, "M"),
    (900, "CM"),
    (500, "D"),
    (400, "CD"),
    (100, "C"),
    (90, "XC"),
    (50, "L"),
    (40, "XL"),
    (10, "X"),
    (9, "IX"),
    (5, "V"),
    (4, "IV"),
    (1, "I"),
)

# Strict canonical Roman numeral form (rejects "IIII", "VV", "IL", "MCMCM",
# internal whitespace and any non-Roman character).
_ROMAN_PATTERN = re.compile(
    r"^M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$"
)

# Single-letter values; subtractive pairs handled separately during the scan.
_LETTER_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
_SUBTRACTIVE_PAIRS = {"CM": 900, "CD": 400, "XC": 90, "XL": 40, "IX": 9, "IV": 4}


def to_roman(n):
    """Convert an integer 1..3999 to its canonical Roman numeral string."""
    if not isinstance(n, int) or isinstance(n, bool):
        raise ValueError("to_roman() expects an int, got: {!r}".format(n))
    if not 1 <= n <= 3999:
        raise ValueError("to_roman() expects 1 <= n <= 3999, got: {!r}".format(n))
    parts = []
    remaining = n
    for value, symbol in _TO_ROMAN_TABLE:
        while remaining >= value:
            parts.append(symbol)
            remaining -= value
    return "".join(parts)


def from_roman(s):
    """Convert a Roman numeral string to its integer value.

    Case-insensitive; surrounding whitespace is tolerated. Anything else
    (empty, non-str input, invalid characters or invalid combinations)
    raises ValueError.
    """
    if not isinstance(s, str):
        raise ValueError("from_roman() expects a str, got: {!r}".format(s))
    cleaned = s.strip().upper()
    if not cleaned:
        raise ValueError("from_roman() got an empty string")
    if _ROMAN_PATTERN.fullmatch(cleaned) is None:
        raise ValueError("from_roman() got an invalid Roman numeral: {!r}".format(s))
    total = 0
    i = 0
    while i < len(cleaned):
        pair = cleaned[i : i + 2]
        if pair in _SUBTRACTIVE_PAIRS:
            total += _SUBTRACTIVE_PAIRS[pair]
            i += 2
        else:
            total += _LETTER_VALUES[cleaned[i]]
            i += 1
    return total
