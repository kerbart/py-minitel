#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Menu UI component for Minitel."""

from .base import UIElement

try:
    from ..constants import ARROW_UP, ARROW_DOWN, ENTER
except ImportError:
    from constants import ARROW_UP, ARROW_DOWN, ENTER


class Menu(UIElement):
    """Menu selection widget with keyboard navigation.

    Displays a list of options that user can navigate with arrow keys.
    """

    def __init__(self, minitel, x, y, width, options, color=None):
        """Initialize menu.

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

        :param width:
            Width in characters.
        :type width:
            int

        :param options:
            List of menu options (strings, '-' for separator).
        :type options:
            list

        :param color:
            Foreground color.
        :type color:
            str, int, or None
        """
        assert isinstance(options, list), "options must be list"
        assert len(options) > 0, "must have at least one option"

        UIElement.__init__(self, minitel, x, y, width, len(options), color)

        self.options = options
        self.selected_index = 0
        self.activable = True

    def handle_key(self, sequence):
        """Process keyboard navigation.

        :param sequence:
            Key sequence from Minitel.
        :type sequence:
            Sequence

        :returns:
            True if handled, False otherwise.
        """
        if sequence.equals(ARROW_UP):
            self._move_up()
            return True
        elif sequence.equals(ARROW_DOWN):
            self._move_down()
            return True
        elif sequence.equals(ENTER):
            self._on_select()
            return True

        return False

    def _move_up(self):
        """Move selection up."""
        if self.selected_index > 0:
            self.selected_index -= 1
            # Skip separators
            while (self.selected_index > 0 and
                   self.options[self.selected_index] == '-'):
                self.selected_index -= 1
            self.display()
        else:
            self.minitel.beep()

    def _move_down(self):
        """Move selection down."""
        if self.selected_index < len(self.options) - 1:
            self.selected_index += 1
            # Skip separators
            while (self.selected_index < len(self.options) - 1 and
                   self.options[self.selected_index] == '-'):
                self.selected_index += 1
            self.display()
        else:
            self.minitel.beep()

    def _on_select(self):
        """Handle selection (override to implement action)."""
        pass

    def display(self):
        """Display the menu."""
        self.minitel.set_cursor_visible(False)

        for idx, option in enumerate(self.options):
            line = self.y + idx
            self.minitel.set_position(self.x, line)

            if self.color is not None:
                self.minitel.color(character=self.color)

            if idx == self.selected_index:
                # Highlight selected option
                self.minitel.set_effect(reverse=True)
                self.minitel.send(option.ljust(self.width))
                self.minitel.set_effect(reverse=False)
            else:
                self.minitel.send(option.ljust(self.width))
