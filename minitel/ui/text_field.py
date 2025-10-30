#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Text field UI component for Minitel input."""

from .base import UIElement

try:
    from ..constants import (
        ARROW_LEFT, ARROW_RIGHT, CORRECTION, ACCENT_ACUTE, ACCENT_GRAVE,
        ACCENT_CIRCUMFLEX, ACCENT_DIAERESIS, ACCENT_CEDILLA
    )
except ImportError:
    from constants import (
        ARROW_LEFT, ARROW_RIGHT, CORRECTION, ACCENT_ACUTE, ACCENT_GRAVE,
        ACCENT_CIRCUMFLEX, ACCENT_DIAERESIS, ACCENT_CEDILLA
    )


# Valid Minitel keyboard characters
VALID_CHARACTERS = (
    'abcdefghijklmnopqrstuvwxyz' +
    'ABCDEFGHIJKLMNOPQRSTUVWXYZ' +
    ' *$!:;,?./&(-_)=+\'@#' +
    '0123456789'
)


class TextField(UIElement):
    """Text input field for Minitel.

    Features:
    - Visible and total length support (like HTML input)
    - Password mode (characters displayed as *)
    - Cursor movement and editing
    - Accent support (accented characters)
    """

    def __init__(self, minitel, x, y, visible_length, max_length=None,
                 value='', color=None, password=False):
        """Initialize text field.

        :param minitel:
            Minitel instance.
        :type minitel:
            Minitel

        :param x:
            Column position.
        :type x:
            int

        :param y:
            Line position.
        :type y:
            int

        :param visible_length:
            Visible width in characters.
        :type visible_length:
            int

        :param max_length:
            Maximum total length. Defaults to visible_length.
        :type max_length:
            int or None

        :param value:
            Initial value.
        :type value:
            str

        :param color:
            Foreground color.
        :type color:
            str, int, or None

        :param password:
            If True, display characters as asterisks.
        :type password:
            bool
        """
        assert isinstance(x, int), "x must be int"
        assert isinstance(y, int), "y must be int"
        assert isinstance(visible_length, int), "visible_length must be int"
        assert max_length is None or isinstance(max_length, int), \
            "max_length must be int or None"
        assert isinstance(value, str), "value must be str"
        assert x + visible_length < 80, "field extends past column 80"
        assert visible_length >= 1, "visible_length must be ≥1"

        if max_length is None:
            max_length = visible_length
        assert visible_length <= max_length, "visible_length > max_length"

        UIElement.__init__(self, minitel, x, y, visible_length, 1, color)

        self.visible_length = visible_length
        self.max_length = max_length
        self.value = value
        self.cursor_x = 0
        self.offset = 0
        self.activable = True
        self.pending_accent = None
        self.password = password

    def handle_key(self, sequence):
        """Process keyboard input for text field.

        Handles:
        - Arrow keys for cursor movement
        - Correction key for backspace
        - Accent keys
        - Character input

        :param sequence:
            Key sequence from Minitel.
        :type sequence:
            Sequence

        :returns:
            True if handled, False otherwise.
        """
        if sequence.equals(ARROW_LEFT):
            self.pending_accent = None
            self._move_cursor_left()
            return True
        elif sequence.equals(ARROW_RIGHT):
            self.pending_accent = None
            self._move_cursor_right()
            return True
        elif sequence.equals(CORRECTION):
            self.pending_accent = None
            if self._move_cursor_left():
                self.value = (self.value[:self.cursor_x] +
                             self.value[self.cursor_x + 1:])
                # Use fast display for character deletion
                self.display_fast()
            return True
        elif (sequence.equals(ACCENT_ACUTE) or
              sequence.equals(ACCENT_GRAVE) or
              sequence.equals(ACCENT_CIRCUMFLEX) or
              sequence.equals(ACCENT_DIAERESIS)):
            self.pending_accent = sequence
            return True
        elif sequence.equals([ACCENT_CEDILLA, 'c']):
            self.pending_accent = None
            self.value = (self.value[:self.cursor_x] + 'ç' +
                         self.value[self.cursor_x:])
            # Display the cedilla character
            self.display_fast()
            # Move cursor right
            self._move_cursor_right()
            return True
        elif chr(sequence.values[0]) in VALID_CHARACTERS:
            character = chr(sequence.values[0])

            # Apply accent if pending
            if self.pending_accent is not None:
                if character in 'aeiou':
                    if self.pending_accent.equals(ACCENT_ACUTE):
                        character = 'áéíóú'['aeiou'.index(character)]
                    elif self.pending_accent.equals(ACCENT_GRAVE):
                        character = 'àèìòù'['aeiou'.index(character)]
                    elif self.pending_accent.equals(ACCENT_CIRCUMFLEX):
                        character = 'âêîôû'['aeiou'.index(character)]
                    elif self.pending_accent.equals(ACCENT_DIAERESIS):
                        character = 'äëïöü'['aeiou'.index(character)]

            self.pending_accent = None
            self.value = (self.value[:self.cursor_x] + character +
                         self.value[self.cursor_x:])

            # Display the new character at current position
            self.display_fast()

            # Move cursor right (this handles scrolling if needed)
            self._move_cursor_right()
            return True

        return False

    def _move_cursor_left(self):
        """Move cursor left one position.

        :returns:
            True if moved, False if already at start.
        """
        if self.cursor_x == 0:
            self.minitel.beep()
            return False

        self.cursor_x -= 1

        # Scroll if needed
        if self.cursor_x < self.offset:
            self.offset = max(0, int(self.offset - self.visible_length / 2))
            self.display()
        else:
            self.minitel.set_position(
                self.x + self.cursor_x - self.offset,
                self.y
            )

        return True

    def _move_cursor_right(self):
        """Move cursor right one position.

        :returns:
            True if moved, False if at end.
        """
        if self.cursor_x == min(len(self.value), self.max_length):
            self.minitel.beep()
            return False

        self.cursor_x += 1

        # Scroll if needed
        if self.cursor_x > self.offset + self.visible_length:
            self.offset = max(0, int(self.offset + self.visible_length / 2))
            self.display()
        else:
            self.minitel.set_position(
                self.x + self.cursor_x - self.offset,
                self.y
            )

        return True

    def handle_activation(self):
        """Activate text field (show cursor)."""
        self.minitel.set_position(
            self.x + self.cursor_x - self.offset,
            self.y
        )
        self.minitel.set_cursor_visible(True)

    def handle_deactivation(self):
        """Deactivate text field (hide cursor, clear accent)."""
        self.pending_accent = None
        self.minitel.set_cursor_visible(False)

    def display(self, optimize=True):
        """Display the text field.

        :param optimize:
            If True, only redraw changed portions for faster display.
            If False, redraw entire field.
        :type optimize:
            bool
        """
        self.minitel.set_cursor_visible(False)
        self.minitel.set_position(self.x, self.y)

        if self.color is not None:
            self.minitel.color(character=self.color)

        # Display value or mask with asterisks
        if not self.password:
            display_value = self.value
        else:
            display_value = '*' * len(self.value)

        # Pad to visible length
        if len(display_value) - self.offset <= self.visible_length:
            display_text = display_value[self.offset:]
            display_text = display_text.ljust(self.visible_length, '.')
        else:
            display_text = display_value[self.offset:self.offset + self.visible_length]

        self.minitel.send(display_text)

        # Reposition cursor
        self.minitel.set_position(
            self.x + self.cursor_x - self.offset,
            self.y
        )
        self.minitel.set_cursor_visible(True)

    def display_fast(self):
        """Fast display - only update character at cursor position.

        This is much faster than full redraw, avoiding multiple serial
        commands. Use this for each keystroke.
        """
        # Get the character to display at cursor position
        if self.cursor_x < len(self.value):
            if self.password:
                char = '*'
            else:
                char = self.value[self.cursor_x]
        else:
            char = '.'

        # Move to character position on screen
        screen_x = self.x + self.cursor_x - self.offset
        self.minitel.set_position(screen_x, self.y)

        # Send just this character
        self.minitel.send(char)
