#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Base class for Minitel UI components."""

from queue import Empty

try:
    from ..minitel import Minitel
except ImportError:
    from minitel import Minitel


class UIElement:
    """Base class for all Minitel UI components.

    Defines common interface for interactive UI elements with methods:
    - display(): render the element
    - clear(): erase the element
    - handle_key(): process keyboard input
    - handle_activation(): called when element becomes active
    - handle_deactivation(): called when element becomes inactive
    """

    def __init__(self, minitel, x, y, width, height, color=None):
        """Initialize UI element.

        :param minitel:
            Minitel instance for display/input.
        :type minitel:
            Minitel

        :param x:
            Column position (1-80).
        :type x:
            int

        :param y:
            Line position (1-24).
        :type y:
            int

        :param width:
            Width in characters.
        :type width:
            int

        :param height:
            Height in characters.
        :type height:
            int

        :param color:
            Foreground color (optional).
        :type color:
            str, int, or None
        """
        assert isinstance(minitel, Minitel), "minitel must be Minitel instance"
        assert 1 <= x <= 80, "x must be 1-80"
        assert 1 <= y <= 24, "y must be 1-24"
        assert width > 0 and x + width - 1 <= 80, "width invalid for position"
        assert height > 0 and y + height - 1 <= 24, "height invalid for position"
        assert color is None or isinstance(color, (int, str)), "color must be int, str, or None"

        self.minitel = minitel
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.color = color

        # By default, elements don't receive keyboard input
        self.activable = False

    def run(self):
        """Main event loop for interactive element.

        Continuously receives and processes keyboard input until
        an unhandled key is pressed.
        """
        while True:
            try:
                sequence = self.minitel.receive_sequence(timeout=30)
                self.handle_key(sequence)
            except Empty:
                pass

    def display(self):
        """Display this element on Minitel.

        Must be implemented by subclasses.
        """
        pass

    def clear(self):
        """Clear/erase this element from Minitel.

        Default implementation fills the element area with spaces.
        """
        for line in range(self.y, self.y + self.height):
            self.minitel.set_position(self.x, line)
            self.minitel.repeat(' ', self.width)

    def handle_key(self, sequence):
        """Process keyboard input.

        Default implementation returns False (key not handled).
        Override in subclasses to implement keyboard handling.

        :param sequence:
            Key sequence from Minitel.
        :type sequence:
            Sequence

        :returns:
            True if key was handled, False otherwise.
        """
        return False

    def handle_activation(self):
        """Called when element becomes active (receives keyboard focus).

        Override in subclasses for custom behavior.
        """
        pass

    def handle_deactivation(self):
        """Called when element loses keyboard focus.

        Override in subclasses for custom behavior.
        """
        pass
