#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Container UI component for managing multiple elements."""

from queue import Empty

from .base import UIElement


class Container(UIElement):
    """Container for managing multiple UI elements with focus management.

    Coordinates display and keyboard input for a group of elements.
    """

    def __init__(self, minitel, x=1, y=1, width=80, height=24):
        """Initialize container.

        :param minitel:
            Minitel instance.
        :type minitel:
            Minitel

        :param x:
            Starting column. Default: 1
        :type x:
            int

        :param y:
            Starting line. Default: 1
        :type y:
            int

        :param width:
            Width in characters. Default: 80
        :type width:
            int

        :param height:
            Height in characters. Default: 24
        :type height:
            int
        """
        UIElement.__init__(self, minitel, x, y, width, height)

        self.elements = []
        self.active_element_index = None

    def add_element(self, element):
        """Add an element to the container.

        :param element:
            UI element to add.
        :type element:
            UIElement
        """
        assert isinstance(element, UIElement), "element must be UIElement"
        self.elements.append(element)

        # Make first activable element active
        if self.active_element_index is None and element.activable:
            self.active_element_index = len(self.elements) - 1

    def remove_element(self, element):
        """Remove an element from the container.

        :param element:
            UI element to remove.
        :type element:
            UIElement
        """
        if element in self.elements:
            idx = self.elements.index(element)
            self.elements.remove(element)

            # Update active index if needed
            if self.active_element_index is not None:
                if idx < self.active_element_index:
                    self.active_element_index -= 1
                elif idx == self.active_element_index:
                    self.active_element_index = None

    def display(self):
        """Display all elements."""
        self.minitel.clear()
        for element in self.elements:
            element.display()

    def run(self):
        """Main event loop for container.

        Displays all elements and handles keyboard input with focus management.
        """
        self.display()

        if self.active_element_index is not None:
            self._activate_element(self.active_element_index)

        while True:
            try:
                sequence = self.minitel.receive_sequence(timeout=30)

                if self.active_element_index is not None:
                    element = self.elements[self.active_element_index]
                    if not element.handle_key(sequence):
                        # Key not handled - try to move focus
                        self._move_focus()
                        if self.active_element_index is not None:
                            element = self.elements[self.active_element_index]
                            element.handle_key(sequence)

            except Empty:
                pass
            except (KeyboardInterrupt, SystemExit):
                break

    def _move_focus(self):
        """Move focus to next activable element."""
        if not any(e.activable for e in self.elements):
            return

        if self.active_element_index is None:
            # Find first activable element
            for idx, element in enumerate(self.elements):
                if element.activable:
                    self._activate_element(idx)
                    return
        else:
            # Find next activable element
            for i in range(1, len(self.elements)):
                idx = (self.active_element_index + i) % len(self.elements)
                if self.elements[idx].activable:
                    self._deactivate_element(self.active_element_index)
                    self._activate_element(idx)
                    return

    def _activate_element(self, index):
        """Activate an element (give it focus).

        :param index:
            Element index.
        :type index:
            int
        """
        if 0 <= index < len(self.elements):
            self.active_element_index = index
            self.elements[index].handle_activation()

    def _deactivate_element(self, index):
        """Deactivate an element (remove focus).

        :param index:
            Element index.
        :type index:
            int
        """
        if 0 <= index < len(self.elements):
            self.elements[index].handle_deactivation()
