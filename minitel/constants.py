#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minitel protocol constants and definitions"""

# ASCII control codes
NULL = 0x00
START_OF_HEADING = 0x01
START_OF_TEXT = 0x02
END_OF_TEXT = 0x03
END_OF_TRANSMISSION = 0x04
ENQUIRY = 0x05
ACKNOWLEDGE = 0x06
BELL = 0x07
BACKSPACE = 0x08
TAB = 0x09
LINE_FEED = 0x0A
VERTICAL_TAB = 0x0B
FORM_FEED = 0x0C
CARRIAGE_RETURN = 0x0D
SHIFT_OUT = 0x0E
SHIFT_IN = 0x0F
DATA_LINK_ESCAPE = 0x10
DEVICE_CONTROL_1 = 0x11
CURSOR_ON = 0x11
DEVICE_CONTROL_2 = 0x12
REPEAT = 0x12
DEVICE_CONTROL_3 = 0x13
SEPARATOR = 0x13
DEVICE_CONTROL_4 = 0x14
CURSOR_OFF = 0x14
NEGATIVE_ACKNOWLEDGE = 0x15
SYNCHRONOUS_IDLE = 0x16
END_OF_TRANSMISSION_BLOCK = 0x17
CANCEL = 0x18
END_OF_MEDIUM = 0x19
SINGLE_SHIFT_2 = 0x19
SUBSTITUTE = 0x1A
ESCAPE = 0x1B
FILE_SEPARATOR = 0x1C
GROUP_SEPARATOR = 0x1D
SINGLE_SHIFT_3 = 0x1D
RECORD_SEPARATOR = 0x1E
UNIT_SEPARATOR = 0x1F

# Minitel protocol commands
PROTOCOL_1 = [ESCAPE, 0x39]
PROTOCOL_2 = [ESCAPE, 0x3A]
PROTOCOL_3 = [ESCAPE, 0x3B]
CSI = [ESCAPE, 0x5B]

# PROTOCOL_1 commands
DISCONNECT = 0x67
CONNECT = 0x68
RETURN_1 = 0x6C
RETURN_2 = 0x6D
OPPOSITE = 0x6F
STATUS_TERMINAL = 0x70
STATUS_KEYBOARD = 0x72
STATUS_OPERATION = 0x72
STATUS_SPEED = 0x74
STATUS_PROTOCOL = 0x76
ENQUIRY_ROM = 0x7B
RESET = 0x7F

# PROTOCOL_2 commands
COPY = 0x7C
ROUTING_TO = 0x62
NO_BROADCAST = 0x64
NO_RETURN_ACK = 0x64
BROADCAST = 0x65
RETURN_ACK = 0x65
TRANSPARENCY = 0x66
START = 0x69
STOP = 0x6A
PROGRAM = 0x6B
REPLY_STATUS_KEYBOARD = 0x73
REPLY_STATUS_OPERATION = 0x73
REPLY_STATUS_PROTOCOL = 0x77
TELEINFO = [0x31, 0x7D]
MIXED_1 = [0x32, 0x7D]
MIXED_2 = [0x32, 0x7E]

# PROTOCOL_3 commands
ROUTING_OFF = 0x60
ROUTING_ON = 0x61
ROUTING_FROM = 0x63

# Protocol command lengths
PROTOCOL_1_LENGTH = 3
PROTOCOL_2_LENGTH = 4
PROTOCOL_3_LENGTH = 5

# Other codes
COPY_FRENCH = 0x6A
COPY_AMERICAN = 0x6B
EXTENDED = 0x41
CONTROL_0 = 0x43

# PROTOCOL_2 + START/STOP codes
SCROLL = 0x43
PROCEDURE = 0x44
LOWERCASE = 0x45

# PROTOCOL_2 + PROGRAM codes
BAUD_9600 = 0x7F
BAUD_4800 = 0x76
BAUD_1200 = 0x64
BAUD_300 = 0x52

# PROTOCOL_3 + START/STOP codes
EXTENDED = 0x41
CONTROL_0 = 0x43

# Reception codes
RECV_SCREEN = 0x58
RECV_KEYBOARD = 0x59
RECV_MODEM = 0x5A
RECV_PORT = 0x5B

# Emission codes
EMIT_SCREEN = 0x50
EMIT_KEYBOARD = 0x51
EMIT_MODEM = 0x52
EMIT_PORT = 0x53

# Accents
ACCENT_CEDILLA = [SINGLE_SHIFT_2, 0x4B]
ACCENT_GRAVE = [SINGLE_SHIFT_2, 0x41]
ACCENT_ACUTE = [SINGLE_SHIFT_2, 0x42]
ACCENT_CIRCUMFLEX = [SINGLE_SHIFT_2, 0x43]
ACCENT_DIAERESIS = [SINGLE_SHIFT_2, 0x48]

# Arrow keys
ARROW_UP = [CSI, 0x41]
ARROW_DOWN = [CSI, 0x42]
ARROW_LEFT = [CSI, 0x44]
ARROW_RIGHT = [CSI, 0x43]

SHIFT_UP = [CSI, 0x4D]
SHIFT_DOWN = [CSI, 0x4C]
SHIFT_LEFT = [CSI, 0x50]
SHIFT_RIGHT = [CSI, 0x34, 0x68]

CTRL_LEFT = 0x7F

# Enter/Return key
ENTER = 0x0D
SHIFT_ENTER = [CSI, 0x48]
CTRL_ENTER = [CSI, 0x32, 0x4A]

# Function keys
SEND = [DEVICE_CONTROL_3, 0x41]
RETURN = [DEVICE_CONTROL_3, 0x42]
REPEAT_KEY = [DEVICE_CONTROL_3, 0x43]
GUIDE = [DEVICE_CONTROL_3, 0x44]
CANCEL = [DEVICE_CONTROL_3, 0x45]
SUMMARY = [DEVICE_CONTROL_3, 0x46]
CORRECTION = [DEVICE_CONTROL_3, 0x47]
NEXT = [DEVICE_CONTROL_3, 0x48]
CONNECT_KEY = [DEVICE_CONTROL_3, 0x49]

# Minitel types
MINITEL_TYPES = {
    'b': {
        'name': 'Minitel 1',
        'returnable': False,
        'keyboard': 'ABCD',
        'max_speed': 1200,
        'columns_80': False,
        'custom_chars': False
    },
    'c': {
        'name': 'Minitel 1',
        'returnable': False,
        'keyboard': 'AZERTY',
        'max_speed': 1200,
        'columns_80': False,
        'custom_chars': False
    },
    'd': {
        'name': 'Minitel 10',
        'returnable': False,
        'keyboard': 'AZERTY',
        'max_speed': 1200,
        'columns_80': False,
        'custom_chars': False
    },
    'e': {
        'name': 'Minitel 1 Color',
        'returnable': False,
        'keyboard': 'AZERTY',
        'max_speed': 1200,
        'columns_80': False,
        'custom_chars': False
    },
    'f': {
        'name': 'Minitel 10',
        'returnable': True,
        'keyboard': 'AZERTY',
        'max_speed': 1200,
        'columns_80': False,
        'custom_chars': False
    },
    'g': {
        'name': 'Emulator',
        'returnable': True,
        'keyboard': 'AZERTY',
        'max_speed': 9600,
        'columns_80': True,
        'custom_chars': True
    },
    'j': {
        'name': 'Printer',
        'returnable': False,
        'keyboard': None,
        'max_speed': 1200,
        'columns_80': False,
        'custom_chars': False
    },
    'r': {
        'name': 'Minitel 1',
        'returnable': True,
        'keyboard': 'AZERTY',
        'max_speed': 1200,
        'columns_80': False,
        'custom_chars': False
    },
    's': {
        'name': 'Minitel 1 Color',
        'returnable': True,
        'keyboard': 'AZERTY',
        'max_speed': 1200,
        'columns_80': False,
        'custom_chars': False
    },
    't': {
        'name': 'Terminatel 252',
        'returnable': False,
        'keyboard': None,
        'max_speed': 1200,
        'columns_80': False,
        'custom_chars': False
    },
    'u': {
        'name': 'Minitel 1B',
        'returnable': True,
        'keyboard': 'AZERTY',
        'max_speed': 4800,
        'columns_80': True,
        'custom_chars': False
    },
    'v': {
        'name': 'Minitel 2',
        'returnable': True,
        'keyboard': 'AZERTY',
        'max_speed': 9600,
        'columns_80': True,
        'custom_chars': True
    },
    'w': {
        'name': 'Minitel 10B',
        'returnable': True,
        'keyboard': 'AZERTY',
        'max_speed': 4800,
        'columns_80': True,
        'custom_chars': False
    },
    'y': {
        'name': 'Minitel 5',
        'returnable': True,
        'keyboard': 'AZERTY',
        'max_speed': 9600,
        'columns_80': True,
        'custom_chars': True
    },
    'z': {
        'name': 'Minitel 12',
        'returnable': True,
        'keyboard': 'AZERTY',
        'max_speed': 9600,
        'columns_80': True,
        'custom_chars': True
    },
}

# Color palette: black, blue, red, magenta, green, cyan, yellow, white
MINITEL_COLORS = {
    'black': 0, 'red': 1, 'green': 2, 'yellow': 3,
    'blue': 4, 'magenta': 5, 'cyan': 6, 'white': 7,
    '0': 0, '1': 4, '2': 1, '3': 5,
    '4': 2, '5': 6, '6': 3, '7': 7,
    0: 0, 1: 4, 2: 1, 3: 5,
    4: 2, 5: 6, 6: 3, 7: 7
}

# Basic capabilities for unknown Minitel
BASIC_CAPABILITIES = {
    'name': 'Unknown Minitel',
    'returnable': False,
    'keyboard': 'ABCD',
    'max_speed': 1200,
    'constructor': 'Unknown',
    'columns_80': False,
    'custom_chars': False,
    'version': None
}

# Manufacturer identification codes
MANUFACTURERS = {
    'A': 'Matra',
    'B': 'RTIC',
    'C': 'Telic-Alcatel',
    'D': 'Thomson',
    'E': 'CCS',
    'F': 'Fiet',
    'G': 'Fime',
    'H': 'Unitel',
    'I': 'Option',
    'J': 'Bull',
    'K': 'Telematic',
    'L': 'Desmet'
}
