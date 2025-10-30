#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Label UI component for static text display."""

from .base import UIElement


class Label(UIElement):
    """Static text label for Minitel display."""

    def __init__(self, minitel, x, y, width, text='', color=None):
        """Initialize label.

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

        :param text:
            Label text.
        :type text:
            str

        :param color:
            Foreground color.
        :type color:
            str, int, or None
        """
        UIElement.__init__(self, minitel, x, y, width, 1, color)
        self.text = text

    def set_text(self, text):
        """Update label text.

        :param text:
            New text.
        :type text:
            str
        """
        assert isinstance(text, str), "text must be str"
        self.text = text
        self.display()

    def display(self):
        """Display the label."""
        self.minitel.set_position(self.x, self.y)

        if self.color is not None:
            self.minitel.color(character=self.color)

        # Pad or truncate to width
        display_text = self.text[:self.width].ljust(self.width)
        self.minitel.send(display_text)
