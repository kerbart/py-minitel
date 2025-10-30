#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sequence management for character encoding and Minitel protocol sequences."""

from unicodedata import normalize
from binascii import unhexlify


# Character conversion tables for Unicode to Minitel
UNICODE_TO_VIDEOTEX = {
    '£': '1923', '°': '1930', '±': '1931',
    '←': '192C', '↑': '192D', '→': '192E', '↓': '192F',
    '¼': '193C', '½': '193D', '¾': '193E',
    'ç': '194B63', '\u2019': '194B27',
    'à': '194161', 'á': '194261', 'â': '194361', 'ä': '194861',
    'è': '194165', 'é': '194265', 'ê': '194365', 'ë': '194865',
    'ì': '194169', 'í': '194269', 'î': '194369', 'ï': '194869',
    'ò': '19416F', 'ó': '19426F', 'ô': '19436F', 'ö': '19486F',
    'ù': '194175', 'ú': '194275', 'û': '194375', 'ü': '194875',
    'Œ': '196A', 'œ': '197A',
    'ß': '197B', 'β': '197B'
}

UNICODE_TO_OTHER = {
    '£': '0E230F',
    '°': '0E5B0F', 'ç': '0E5C0F', '\u2019': '27', '`': '60', '§': '0E5D0F',
    'à': '0E400F', 'è': '0E7F0F', 'é': '0E7B0F', 'ù': '0E7C0F'
}


class Sequence:
    """A class representing a sequence of values for Minitel communication.

    A Sequence is a series of values ready to be sent to a Minitel.
    These values conform to ASCII standards.
    """

    def __init__(self, value=None, standard='VIDEOTEX'):
        """Initialize a Sequence object.

        :param value:
            Initial value to add to the sequence. If None, no value is added.
        :type value:
            str, int, list, Sequence, or None

        :param standard:
            Character encoding standard: VIDEOTEX, MIXED, or TELEINFORMATIQUE.
        :type standard:
            str
        """
        assert value is None or isinstance(value, (list, int, str, Sequence)), \
            "Value must be None, int, str, list, or Sequence"
        assert standard in ['VIDEOTEX', 'MIXED', 'TELEINFORMATIQUE'], \
            "Standard must be VIDEOTEX, MIXED, or TELEINFORMATIQUE"

        self.values = []
        self.length = 0
        self.standard = standard

        if value is not None:
            self.add(value)

    def add(self, value):
        """Add a value or sequence of values to this sequence.

        The value is canonicalized before being added, ensuring the sequence
        contains only integers representing ASCII characters.

        :param value:
            Value to add.
        :type value:
            str, int, list, or Sequence
        """
        assert isinstance(value, (list, int, str, Sequence)), \
            "Value must be int, str, list, or Sequence"

        self.values += self.canonicalize(value)
        self.length = len(self.values)

    def canonicalize(self, value):
        """Canonicalize a sequence of values into a flat list of integers.

        If a list is provided, it will be flattened regardless of nesting depth.
        This allows flexible construction of character sequences.

        :param value:
            Value to canonicalize.
        :type value:
            str, int, list, or Sequence

        :returns:
            A flat list of integers representing ASCII values.

        Example:
            canonicalize(['dd', 32, ['dd', 32]]) returns [100, 100, 32, 100, 100, 32]
        """
        assert isinstance(value, (list, int, str, Sequence)), \
            "Value must be int, str, list, or Sequence"

        # Single integer - wrap in a list
        if isinstance(value, int):
            return [value]

        # Sequence - its values are already canonicalized
        if isinstance(value, Sequence):
            return value.values

        # String or list - process recursively
        canonicalized = []
        for element in value:
            if isinstance(element, str):
                # Handle strings and individual characters
                for char in element:
                    for ascii_val in self.unicode_to_minitel(char):
                        canonicalized.append(ascii_val)
            elif isinstance(element, int):
                # Add integer directly
                canonicalized.append(element)
            elif isinstance(element, list):
                # Recursively canonicalize nested lists
                canonicalized += self.canonicalize(element)

        return canonicalized

    def unicode_to_minitel(self, character):
        """Convert a Unicode character to its Minitel equivalent.

        :param character:
            Character to convert.
        :type character:
            str (single character)

        :returns:
            Bytes representing the character or sequence in Minitel format.
        """
        assert isinstance(character, str) and len(character) == 1, \
            "Character must be a single character string"

        # Always try VIDEOTEX first (has best French accent support)
        if character in UNICODE_TO_VIDEOTEX:
            return unhexlify(UNICODE_TO_VIDEOTEX[character])

        # Fall back to OTHER if not in VIDEOTEX
        if character in UNICODE_TO_OTHER:
            return unhexlify(UNICODE_TO_OTHER[character])

        # For truly unmapped characters, encode directly as ISO-8859-1
        try:
            return character.encode('iso-8859-1')
        except UnicodeEncodeError:
            return normalize('NFKD', character).encode('ascii', 'ignore')

    def equals(self, sequence):
        """Test equality between two sequences.

        :param sequence:
            Sequence to compare. If not a Sequence object, it will be converted.
        :type sequence:
            Sequence, list, int, or str

        :returns:
            True if sequences are equal, False otherwise.
        """
        assert isinstance(sequence, (Sequence, list, int, str)), \
            "Sequence must be Sequence, list, int, or str"

        # Convert to Sequence if needed
        if not isinstance(sequence, Sequence):
            sequence = Sequence(sequence)

        return self.values == sequence.values

    def __repr__(self):
        return f"Sequence(length={self.length}, values={self.values})"

    def __str__(self):
        return f"Sequence({self.length} bytes)"
