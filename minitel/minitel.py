#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Core Minitel controller module for serial communication with Minitel terminals."""

from serial import Serial
from threading import Thread
from queue import Queue, Empty

from .sequence import Sequence
from .constants import (
    SINGLE_SHIFT_2, SEPARATOR, ESCAPE, CSI, PROTOCOL_1, PROTOCOL_2, PROTOCOL_3,
    MIXED_1, MIXED_2, TELEINFO, ENQUIRY_ROM, START_OF_HEADING, END_OF_TRANSMISSION,
    PROTOCOL_1_LENGTH, PROTOCOL_2_LENGTH, STATUS_OPERATION, STATUS_TERMINAL,
    PROGRAM, START, STOP, PROTOCOL_3_LENGTH, RECV_KEYBOARD, CONTROL_0, LOWERCASE,
    ROUTING_ON, ROUTING_OFF, RECV_SCREEN, EMIT_MODEM, FORM_FEED, CANCEL, BELL,
    CARRIAGE_RETURN, SHIFT_OUT, SHIFT_IN, BAUD_300, BAUD_1200, BAUD_4800, BAUD_9600,
    REPEAT, MINITEL_COLORS, BASIC_CAPABILITIES, MINITEL_TYPES, MANUFACTURERS,
    RECORD_SEPARATOR, UNIT_SEPARATOR, VERTICAL_TAB, LINE_FEED, BACKSPACE, TAB,
    CURSOR_ON, CURSOR_OFF, DEVICE_CONTROL_3, EXTENDED
)


def normalize_color(color):
    """Convert a color name or number to Minitel color code.

    :param color:
        Color as string (French name) or integer (0-7 for grayscale).
    :type color:
        str or int

    :returns:
        Minitel color code (0-7) or None if invalid.
    """
    assert isinstance(color, (str, int)), "Color must be str or int"

    # Convert to string for consistent handling
    color = str(color)

    if color in MINITEL_COLORS:
        return MINITEL_COLORS[color]

    return None


class Minitel:
    """Controller for Minitel terminal via serial communication.

    This class enables sending and receiving character sequences to/from
    a Minitel terminal over a serial connection.

    Uses two background threads for asynchronous I/O:
    - Input thread: reads from serial port
    - Output thread: writes to serial port

    Example usage:
        minitel = Minitel()
        minitel.detect_speed()
        minitel.identify()
        minitel.send('Hello World')
        minitel.close()
    """

    def __init__(self, device='/dev/serial0'):
        """Initialize Minitel controller.

        The serial connection is configured with Minitel defaults:
        1200 bps, 7 bits, even parity, 1 stop bit.

        :param device:
            Serial device path. Default: /dev/serial0
        :type device:
            str
        """
        assert isinstance(device, str), "Device must be a string"

        # Minitel state
        self.mode = 'VIDEOTEX'
        self.speed = 1200

        # Minitel capabilities
        self.capabilities = BASIC_CAPABILITIES.copy()

        # Input/output queues for thread-safe communication
        self.input_queue = Queue()
        self.output_queue = Queue()

        # Serial port connection
        self._serial = Serial(
            device,
            baudrate=1200,
            bytesize=7,
            parity='E',
            stopbits=1,
            timeout=1,
            xonxoff=0,
            rtscts=0
        )

        # Thread control flag
        self._continue = True

        # Create and start background threads
        self._threads = []
        self._threads.append(Thread(target=self._input_thread, daemon=True))
        self._threads.append(Thread(target=self._output_thread, daemon=True))

        for thread in self._threads:
            try:
                thread.start()
            except (KeyboardInterrupt, SystemExit):
                self.close()

    def close(self):
        """Close the connection with the Minitel.

        Stops all background threads and closes the serial port.
        """
        self._continue = False

        # Wait for all threads to finish
        for thread in self._threads:
            thread.join()

        self._serial.close()

    def _input_thread(self):
        """Background thread for receiving data from Minitel.

        Reads from serial port and puts data in input queue.
        """
        while self._continue:
            byte_data = self._serial.read()
            if len(byte_data) == 1:
                self.input_queue.put(byte_data)

    def _output_thread(self):
        """Background thread for sending data to Minitel.

        Reads from output queue and writes to serial port.
        """
        while self._continue or not self.output_queue.empty():
            try:
                data = self.output_queue.get(block=True, timeout=1)
                self._serial.write(data.encode('iso-8859-1') if isinstance(data, str) else data)
                self._serial.flush()
                self.output_queue.task_done()
            except Empty:
                continue

    def send(self, content):
        """Send a sequence of characters to Minitel.

        :param content:
            Data to send (Sequence, string, list, or int).
        :type content:
            Sequence, str, list, or int
        """
        # Convert to Sequence if needed
        if not isinstance(content, Sequence):
            content = Sequence(content)

        # Add each byte to output queue
        for value in content.values:
            self.output_queue.put(chr(value))

    def receive(self, block=False, timeout=None):
        """Receive a single character from Minitel.

        :param block:
            Block if no character available. Default: False
        :type block:
            bool

        :param timeout:
            Timeout in seconds (valid only if block=True).
        :type timeout:
            float or None

        :returns:
            Character received from Minitel.

        :raises Empty:
            If timeout exceeded and block=True.
        """
        assert block in [True, False], "Block must be boolean"
        assert timeout is None or isinstance(timeout, (int, float)), \
            "Timeout must be None or numeric"

        return self.input_queue.get(block, timeout).decode()

    def receive_sequence(self, block=True, timeout=None):
        """Receive a complete sequence from Minitel.

        Analyzes incoming data to construct a complete Minitel sequence.
        Handles special codes like SS2, SEP, and ESC that may be followed
        by additional bytes.

        :param block:
            Block if no sequence available. Default: True
        :type block:
            bool

        :param timeout:
            Timeout in seconds (valid only if block=True).
        :type timeout:
            float or None

        :returns:
            Received sequence as Sequence object.
        """
        # Create a new sequence
        sequence = Sequence()

        # Read first character
        sequence.add(self.receive(block=block, timeout=timeout))
        assert sequence.length != 0, "Empty sequence"

        # Check first character and read additional bytes as needed
        if sequence.values[-1] in [SINGLE_SHIFT_2, SEPARATOR]:
            # SS2 or SEP sequences are exactly 2 bytes
            sequence.add(self.receive(block=True))
        elif sequence.values[-1] == ESCAPE:
            # ESC sequences vary from 1-4 bytes
            try:
                # Try reading next byte with 0.1s timeout
                sequence.add(self.receive(block=True, timeout=0.1))

                # Check for CSI sequence
                if sequence.values == CSI:
                    # CSI needs at least 1 more character
                    sequence.add(self.receive(block=True))

                    if sequence.values[-1] in [0x32, 0x34]:
                        # Some CSI sequences need another byte
                        sequence.add(self.receive(block=True))
            except Empty:
                # No additional bytes after ESC - that's OK (Escape key)
                pass

        return sequence

    def call(self, content, expected_length):
        """Send a command and wait for response.

        :param content:
            Command to send.
        :type content:
            Sequence, str, list, or int

        :param expected_length:
            Expected response length in bytes.
        :type expected_length:
            int

        :returns:
            Response from Minitel as Sequence.
        """
        assert isinstance(expected_length, int), "Expected length must be int"

        # Clear input queue
        self.input_queue = Queue()

        # Send command
        self.send(content)

        # Wait for complete transmission
        self.output_queue.join()

        # Read expected response
        response = Sequence()
        for _ in range(expected_length):
            try:
                byte_data = self.input_queue.get(block=True, timeout=1)
                response.add(byte_data.decode('latin-1'))
            except Empty:
                break

        return response

    def set_mode(self, mode='VIDEOTEX'):
        """Set Minitel operating mode.

        :param mode:
            Operating mode: VIDEOTEX, MIXED, or TELEINFORMATIQUE
        :type mode:
            str

        :returns:
            True if successful, False otherwise.
        """
        assert isinstance(mode, str), "Mode must be string"

        if mode not in ['VIDEOTEX', 'MIXED', 'TELEINFORMATIQUE']:
            return False

        if self.mode == mode:
            return True

        result = False

        if self.mode == 'TELEINFORMATIQUE' and mode == 'VIDEOTEX':
            response = self.call([CSI, 0x3F, 0x7B], 2)
            result = response.equals([SEPARATOR, 0x5E])
        elif self.mode == 'TELEINFORMATIQUE' and mode == 'MIXED':
            response = self.call([CSI, 0x3F, 0x7B], 2)
            result = response.equals([SEPARATOR, 0x5E])
            if not result:
                return False
            response = self.call([PROTOCOL_2, MIXED_1], 2)
            result = response.equals([SEPARATOR, 0x70])
        elif self.mode == 'VIDEOTEX' and mode == 'MIXED':
            response = self.call([PROTOCOL_2, MIXED_1], 2)
            result = response.equals([SEPARATOR, 0x70])
        elif self.mode == 'VIDEOTEX' and mode == 'TELEINFORMATIQUE':
            response = self.call([PROTOCOL_2, TELEINFO], 4)
            result = response.equals([CSI, 0x3F, 0x7A])
        elif self.mode == 'MIXED' and mode == 'VIDEOTEX':
            response = self.call([PROTOCOL_2, MIXED_2], 2)
            result = response.equals([SEPARATOR, 0x71])
        elif self.mode == 'MIXED' and mode == 'TELEINFORMATIQUE':
            response = self.call([PROTOCOL_2, TELEINFO], 4)
            result = response.equals([CSI, 0x3F, 0x7A])

        if result:
            self.mode = mode

        return result

    def identify(self):
        """Identify the connected Minitel and query its capabilities.

        Populates the capabilities attribute with device information.
        """
        self.capabilities = BASIC_CAPABILITIES.copy()

        # Request identification
        response = self.call([PROTOCOL_1, ENQUIRY_ROM], 5)

        # Validate response
        if (response.length != 5 or
            response.values[0] != START_OF_HEADING or
            response.values[4] != END_OF_TRANSMISSION):
            return

        # Extract identification bytes
        manufacturer = chr(response.values[1])
        device_type = chr(response.values[2])
        software_version = chr(response.values[3])

        # Look up device type
        if device_type in MINITEL_TYPES:
            self.capabilities = MINITEL_TYPES[device_type].copy()

        if manufacturer in MANUFACTURERS:
            self.capabilities['constructor'] = MANUFACTURERS[manufacturer]

        self.capabilities['version'] = software_version

        # Special cases
        if manufacturer == 'B' and device_type == 'v':
            self.capabilities['constructor'] = 'Philips'
        elif manufacturer == 'C':
            if software_version in ['4', '5', ';', '<']:
                self.capabilities['constructor'] = 'Telic or Matra'

        # Determine current mode
        response = self.call([PROTOCOL_1, STATUS_OPERATION], PROTOCOL_2_LENGTH)

        if response.length != PROTOCOL_2_LENGTH:
            self.mode = 'TELEINFORMATIQUE'
        elif response.values[3] & 1 == 1:
            self.mode = 'MIXED'
        else:
            self.mode = 'VIDEOTEX'

    def detect_speed(self):
        """Auto-detect Minitel speed.

        Tests speeds in order: 9600, 4800, 1200, 300 bps.

        :returns:
            Detected speed in bps, or -1 if not detected.
        """
        speeds = [9600, 4800, 1200, 300]

        for speed in speeds:
            self._serial.baudrate = speed
            response = self.call([PROTOCOL_1, STATUS_TERMINAL], PROTOCOL_2_LENGTH)

            if response.length == PROTOCOL_2_LENGTH:
                self.speed = speed
                return speed

        return -1

    def set_speed(self, speed):
        """Set Minitel and serial port speed.

        :param speed:
            Baud rate: 300, 1200, 4800, or 9600 bps
        :type speed:
            int

        :returns:
            True if successful, False otherwise.
        """
        assert isinstance(speed, int), "Speed must be int"

        speeds = {300: BAUD_300, 1200: BAUD_1200, 4800: BAUD_4800, 9600: BAUD_9600}

        if speed not in speeds or speed > self.capabilities.get('max_speed', 1200):
            return False

        response = self.call([PROTOCOL_2, PROGRAM, speeds[speed]], PROTOCOL_2_LENGTH)

        if response.length == PROTOCOL_2_LENGTH:
            return False

        self._serial.baudrate = speed
        self.speed = speed

        return True

    def configure_keyboard(self, extended=False, cursor=False, lowercase=False):
        """Configure Minitel keyboard operation.

        :param extended:
            Enable extended keyboard mode. Default: False
        :type extended:
            bool

        :param cursor:
            Enable cursor keys. Default: False
        :type cursor:
            bool

        :param lowercase:
            Enable lowercase letters. Default: False
        :type lowercase:
            bool

        :returns:
            True if all commands succeeded, False otherwise.
        """
        assert extended in [True, False], "Extended must be boolean"
        assert cursor in [True, False], "Cursor must be boolean"
        assert lowercase in [True, False], "Lowercase must be boolean"

        toggles = {True: START, False: STOP}

        commands = [
            ([PROTOCOL_3, toggles[extended], RECV_KEYBOARD, EXTENDED], PROTOCOL_3_LENGTH),
            ([PROTOCOL_3, toggles[cursor], RECV_KEYBOARD, CONTROL_0], PROTOCOL_3_LENGTH),
            ([PROTOCOL_2, toggles[lowercase], LOWERCASE], PROTOCOL_2_LENGTH)
        ]

        for command, expected_length in commands:
            response = self.call(command, expected_length)
            if response.length != expected_length:
                return False

        return True

    def color(self, character=None, background=None):
        """Set foreground and background colors for subsequent characters.

        :param character:
            Foreground color name or 0-7.
        :type character:
            str, int, or None

        :param background:
            Background color name or 0-7.
        :type background:
            str, int, or None
        """
        assert character is None or isinstance(character, (str, int)), \
            "Character color must be str, int, or None"
        assert background is None or isinstance(background, (str, int)), \
            "Background color must be str, int, or None"

        if character is not None:
            color_code = normalize_color(character)
            if color_code is not None:
                self.send([ESCAPE, 0x40 + color_code])

        if background is not None:
            color_code = normalize_color(background)
            if color_code is not None:
                self.send([ESCAPE, 0x50 + color_code])

    def set_position(self, column, line, relative=False):
        """Set cursor position.

        :param column:
            Column (1-80 for absolute, positive/negative for relative)
        :type column:
            int

        :param line:
            Line (1-24 for absolute, positive/negative for relative)
        :type line:
            int

        :param relative:
            If True, coordinates are relative. Default: False
        :type relative:
            bool
        """
        assert isinstance(column, int), "Column must be int"
        assert isinstance(line, int), "Line must be int"
        assert relative in [True, False], "Relative must be boolean"

        if not relative:
            if column == 1 and line == 1:
                self.send([RECORD_SEPARATOR])
            else:
                self.send([UNIT_SEPARATOR, 0x40 + line, 0x40 + column])
        else:
            if line != 0:
                if -4 <= line <= -1:
                    self.send([VERTICAL_TAB] * (-line))
                elif 1 <= line <= 4:
                    self.send([LINE_FEED] * line)
                else:
                    direction = 'B' if line < 0 else 'A'
                    self.send([CSI, str(abs(line)), direction])

            if column != 0:
                if -4 <= column <= -1:
                    self.send([BACKSPACE] * (-column))
                elif 1 <= column <= 4:
                    self.send([TAB] * column)
                else:
                    direction = 'D' if column < 0 else 'C'
                    self.send([CSI, str(abs(column)), direction])

    def set_size(self, width=1, height=1):
        """Set character size (magnification).

        :param width:
            Width multiplier: 1 or 2. Default: 1
        :type width:
            int

        :param height:
            Height multiplier: 1 or 2. Default: 1
        :type height:
            int
        """
        assert width in [1, 2], "Width must be 1 or 2"
        assert height in [1, 2], "Height must be 1 or 2"

        self.send([ESCAPE, 0x4C + (height - 1) + (width - 1) * 2])

    def set_effect(self, underline=None, blink=None, reverse=None):
        """Set text effects.

        :param underline:
            Enable underline. Default: None (no change)
        :type underline:
            bool or None

        :param blink:
            Enable blink. Default: None (no change)
        :type blink:
            bool or None

        :param reverse:
            Enable reverse video. Default: None (no change)
        :type reverse:
            bool or None
        """
        assert underline in [True, False, None], "Underline must be bool or None"
        assert blink in [True, False, None], "Blink must be bool or None"
        assert reverse in [True, False, None], "Reverse must be bool or None"

        underlines = {True: [ESCAPE, 0x5A], False: [ESCAPE, 0x59], None: None}
        self.send(underlines[underline])

        blinks = {True: [ESCAPE, 0x48], False: [ESCAPE, 0x49], None: None}
        self.send(blinks[blink])

        reverses = {True: [ESCAPE, 0x5D], False: [ESCAPE, 0x5C], None: None}
        self.send(reverses[reverse])

    def set_cursor_visible(self, visible):
        """Show or hide the cursor.

        :param visible:
            True to show, False to hide.
        :type visible:
            bool
        """
        assert visible in [True, False], "Visible must be boolean"

        states = {True: CURSOR_ON, False: CURSOR_OFF}
        self.send([states[visible]])

    def set_echo(self, active):
        """Enable or disable keyboard echo.

        :param active:
            True to enable echo, False to disable.
        :type active:
            bool

        :returns:
            True if successful, False otherwise.
        """
        assert active in [True, False], "Active must be boolean"

        commands = {
            True: [PROTOCOL_3, ROUTING_ON, RECV_SCREEN, EMIT_MODEM],
            False: [PROTOCOL_3, ROUTING_OFF, RECV_SCREEN, EMIT_MODEM]
        }
        response = self.call(commands[active], PROTOCOL_3_LENGTH)

        return response.length == PROTOCOL_3_LENGTH

    def clear(self, scope='all'):
        """Clear screen or part of it.

        :param scope:
            What to clear: 'all', 'line_end', 'screen_end', 'screen_start',
            'line_start', 'line', 'status', 'all_with_status'
        :type scope:
            str
        """
        scopes = {
            'all': [FORM_FEED],
            'line_end': [CANCEL],
            'screen_end': [CSI, 0x4A],
            'screen_start': [CSI, 0x31, 0x4A],
            'line_start': [CSI, 0x31, 0x4B],
            'line': [CSI, 0x32, 0x4B],
            'status': [UNIT_SEPARATOR, 0x40, 0x41, CANCEL, LINE_FEED],
            'all_with_status': [FORM_FEED, UNIT_SEPARATOR, 0x40, 0x41, CANCEL, LINE_FEED]
        }

        assert scope in scopes, f"Invalid scope: {scope}"
        self.send(scopes[scope])

    def repeat(self, character, count):
        """Repeat a character.

        :param character:
            Character to repeat.
        :type character:
            str, int, or list

        :param count:
            Number of repetitions (1-40).
        :type count:
            int
        """
        assert isinstance(count, int), "Count must be int"
        assert 0 < count <= 40, "Count must be 1-40"
        assert isinstance(character, (str, int, list)), "Character must be str, int, or list"

        if isinstance(character, (str, list)):
            assert len(character) == 1, "Character must be single"

        self.send([character, REPEAT, 0x40 + count - 1])

    def beep(self):
        """Emit a beep sound from Minitel."""
        self.send([BELL])

    def return_to_start_of_line(self):
        """Move cursor to start of current line."""
        self.send([CARRIAGE_RETURN])

    def delete(self, columns=None, lines=None):
        """Delete characters or lines.

        :param columns:
            Number of columns to delete after cursor.
        :type columns:
            int or None

        :param lines:
            Number of lines to delete below cursor.
        :type lines:
            int or None
        """
        assert (isinstance(columns, int) and columns >= 0) or columns is None, \
            "Columns must be non-negative int or None"
        assert (isinstance(lines, int) and lines >= 0) or lines is None, \
            "Lines must be non-negative int or None"

        if columns is not None:
            self.send([CSI, str(columns), 'P'])

        if lines is not None:
            self.send([CSI, str(lines), 'M'])

    def insert(self, columns=None, lines=None):
        """Insert blank characters or lines.

        :param columns:
            Number of columns to insert after cursor.
        :type columns:
            int or None

        :param lines:
            Number of lines to insert below cursor.
        :type lines:
            int or None
        """
        assert (isinstance(columns, int) and columns >= 0) or columns is None, \
            "Columns must be non-negative int or None"
        assert (isinstance(lines, int) and lines >= 0) or lines is None, \
            "Lines must be non-negative int or None"

        if columns is not None:
            self.send([CSI, '4h', ' ' * columns, CSI, '4l'])

        if lines is not None:
            self.send([CSI, str(lines), 'L'])

    def set_semigraphic_mode(self, active=True):
        """Enable or disable semi-graphic mode.

        :param active:
            True for semi-graphic, False for normal text.
        :type active:
            bool
        """
        assert active in [True, False], "Active must be boolean"

        states = {True: SHIFT_OUT, False: SHIFT_IN}
        self.send(states[active])

    def redefine_character(self, from_char, drawings, charset='G0'):
        """Redefine custom characters (Minitel 2+ only).

        Characters are defined as 8×10 pixel matrices.

        :param from_char:
            Starting character to redefine.
        :type from_char:
            str

        :param drawings:
            Pixel definitions (0s and 1s, other chars ignored).
        :type drawings:
            str

        :param charset:
            Character set to modify: 'G0' or 'G1'.
        :type charset:
            str
        """
        assert charset in ['G0', 'G1'], "Charset must be 'G0' or 'G1'"
        assert isinstance(from_char, str) and len(from_char) == 1, \
            "From_char must be single character"
        assert isinstance(drawings, str), "Drawings must be string"

        # Select character set
        if charset == 'G0':
            self.send([UNIT_SEPARATOR, 0x23, 0x20, 0x20, 0x20, 0x42, 0x49])
        else:
            self.send([UNIT_SEPARATOR, 0x23, 0x20, 0x20, 0x20, 0x43, 0x49])

        # Set starting character
        self.send([UNIT_SEPARATOR, 0x23, from_char, 0x30])

        # Process pixel data
        byte_data = ''
        pixel_count = 0
        for pixel in drawings:
            if pixel not in '01':
                continue

            byte_data += pixel
            pixel_count += 1

            if len(byte_data) == 6:
                self.send(0x40 + int(byte_data, 2))
                byte_data = ''

            if pixel_count == 80:
                self.send(0x40 + int(byte_data + '0000', 2))
                self.send(0x30)
                byte_data = ''
                pixel_count = 0

        # Exit definition mode
        self.send([UNIT_SEPARATOR, 0x41, 0x41])

        # Select modified character set
        if charset == 'G0':
            self.send([ESCAPE, 0x28, 0x20, 0x42])
        else:
            self.send([ESCAPE, 0x29, 0x20, 0x43])

