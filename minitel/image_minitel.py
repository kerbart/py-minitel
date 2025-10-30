#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Image to Minitel conversion with semi-graphic mode support."""

from operator import itemgetter
from math import sqrt

from .constants import ESCAPE, SHIFT_OUT, DEVICE_CONTROL_2, MINITEL_COLORS
from .sequence import Sequence
from .minitel import Minitel


def _eight_levels(level):
    """Convert 8-bit level (0-255) to 3-bit level (0-7).

    Uses percieved brightness (luminosity) formula for RGB tuples.

    :param level:
        Level value (int 0-255) or RGB tuple.
    :type level:
        int or tuple

    :returns:
        Level 0-7.
    """
    try:
        return int(level * 8 / 256)
    except TypeError:
        # RGB tuple - calculate perceived brightness
        return int(
            round(
                sqrt(
                    0.299 * level[0] ** 2 +
                    0.587 * level[1] ** 2 +
                    0.114 * level[2] ** 2
                )
            ) * 8 / 256
        )


def _two_colors(colors):
    """Find the two most common colors in a list.

    :param colors:
        List of color levels (0-7).
    :type colors:
        list

    :returns:
        Tuple of (background_color, foreground_color).
    """
    assert isinstance(colors, list), "Colors must be a list"

    # Count occurrences of each level
    levels = [0] * 8
    for color in colors:
        levels[color] += 1

    # Create (level, count) pairs and sort by count
    level_counts = [(idx, count) for idx, count in enumerate(levels)]
    level_counts = sorted(level_counts, key=itemgetter(1), reverse=True)

    # Return top 2 colors
    return (level_counts[0][0], level_counts[1][0])


def _pixel_to_color(pixel, background, foreground):
    """Map a pixel to background (0) or foreground (1).

    :param pixel:
        Pixel brightness level (0-7).
    :type pixel:
        int

    :param background:
        Background color level (0-7).
    :type background:
        int

    :param foreground:
        Foreground color level (0-7).
    :type foreground:
        int

    :returns:
        0 if closer to background, 1 if closer to foreground.
    """
    assert isinstance(pixel, int), "Pixel must be int"
    assert isinstance(background, int), "Background must be int"
    assert isinstance(foreground, int), "Foreground must be int"

    if abs(background - pixel) < abs(foreground - pixel):
        return 0
    return 1


def _minitel_background(level):
    """Convert level to Minitel background color sequence.

    :param level:
        Color level (0-7).
    :type level:
        int

    :returns:
        Sequence with background color code.
    """
    assert isinstance(level, int), "Level must be int"

    try:
        return Sequence([ESCAPE, 0x50 + MINITEL_COLORS[level]])
    except (IndexError, KeyError):
        return Sequence([ESCAPE, 0x50])


def _minitel_foreground(level):
    """Convert level to Minitel foreground color sequence.

    :param level:
        Color level (0-7).
    :type level:
        int

    :returns:
        Sequence with foreground color code.
    """
    assert isinstance(level, int), "Level must be int"

    try:
        return Sequence([ESCAPE, 0x40 + MINITEL_COLORS[level]])
    except (IndexError, KeyError):
        return Sequence([ESCAPE, 0x47])


class ImageMinitel:
    """Convert PIL images to Minitel semi-graphic display format.

    Images are converted to 40×24 character blocks (80×72 pixels)
    with 2×3 pixel semi-graphic characters.
    """

    def __init__(self, minitel, disjoint=False):
        """Initialize image converter.

        :param minitel:
            Minitel instance for display.
        :type minitel:
            Minitel

        :param disjoint:
            Enable disjoint mode for better color separation.
        :type disjoint:
            bool
        """
        assert isinstance(minitel, Minitel), "minitel must be Minitel instance"
        assert isinstance(disjoint, bool), "disjoint must be boolean"

        self.minitel = minitel

        # Pre-computed sequences for each row
        self.sequences = []

        self.width = 0
        self.height = 0
        self.disjoint = disjoint

    def send(self, column=1, line=1):
        """Display image on Minitel at specified position.

        :param column:
            Starting column (1-80). Default: 1
        :type column:
            int

        :param line:
            Starting line (1-24). Default: 1
        :type line:
            int
        """
        assert isinstance(column, int), "Column must be int"
        assert isinstance(line, int), "Line must be int"

        for sequence in self.sequences:
            self.minitel.set_position(column, line)
            self.minitel.send(sequence)
            line += 1

    def import_image(self, image):
        """Convert PIL image to Minitel semi-graphic sequences.

        Image must be ≤80×72 pixels with width multiple of 2,
        height multiple of 3.

        :param image:
            PIL Image object.
        :type image:
            PIL.Image
        """
        assert image.size[0] <= 80, "Image width must be ≤80 pixels"
        assert image.size[1] <= 72, "Image height must be ≤72 pixels"

        # Semi-graphic chars are 2 pixels wide, 3 pixels tall
        self.width = int(image.size[0] / 2)
        self.height = int(image.size[1] / 3)

        self.sequences = []

        # Process each row
        for row in range(self.height):
            # Optimization variables
            prev_bg = -1
            prev_fg = -1
            prev_char = 0
            repeat_count = 0

            # Create new sequence for this row
            sequence = Sequence()

            # Enter semi-graphic mode
            sequence.add(SHIFT_OUT)

            if self.disjoint:
                sequence.add([ESCAPE, 0x5A])

            # Process each column
            for col in range(self.width):
                # Extract 6 pixels (2×3 block)
                pixels = [
                    image.getpixel((col * 2 + x, row * 3 + y))
                    for x, y in [(0, 0), (1, 0),
                                 (0, 1), (1, 1),
                                 (0, 2), (1, 2)]
                ]

                # Convert pixels to brightness levels
                if self.disjoint:
                    pixels = [_eight_levels(p) for p in pixels]
                    bg, fg = _two_colors(pixels)
                    if bg != 0:
                        bg, fg = 0, bg
                else:
                    pixels = [_eight_levels(p) for p in pixels]
                    bg, fg = _two_colors(pixels)

                # Reduce to binary (closest to bg or fg)
                pixels = [_pixel_to_color(p, bg, fg) for p in pixels]

                # Encode 6 pixels as 7-bit character
                bits = [
                    '0',
                    str(pixels[5]),
                    '1',
                    str(pixels[4]),
                    str(pixels[3]),
                    str(pixels[2]),
                    str(pixels[1]),
                    str(pixels[0])
                ]

                char_code = int(''.join(bits), 2)

                # Optimization: invert if colors swapped from previous
                if not self.disjoint and prev_bg == fg and prev_fg == bg:
                    char_code = char_code ^ 0b01011111
                    fg, bg = bg, fg

                # Check if same as previous
                if prev_bg == bg and prev_fg == fg and char_code == prev_char:
                    repeat_count += 1
                else:
                    # Flush previous character(s)
                    if repeat_count > 0:
                        if repeat_count == 1:
                            sequence.add(prev_char)
                        else:
                            sequence.add([DEVICE_CONTROL_2, 0x40 + repeat_count])
                        repeat_count = 0

                    # Emit color changes if needed
                    if prev_bg != bg:
                        sequence.add(_minitel_background(bg))
                        prev_bg = bg

                    if prev_fg != fg:
                        sequence.add(_minitel_foreground(fg))
                        prev_fg = fg

                    sequence.add(char_code)
                    prev_char = char_code

            # Flush remaining characters
            if repeat_count > 0:
                if repeat_count == 1:
                    sequence.add(prev_char)
                else:
                    sequence.add([DEVICE_CONTROL_2, 0x40 + repeat_count])

            if self.disjoint:
                sequence.add([ESCAPE, 0x59])

            # Store row sequence
            self.sequences.append(sequence)
