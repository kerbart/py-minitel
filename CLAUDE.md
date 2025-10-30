# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

PyMinitel v2.0 - A Python 3 library for controlling vintage French Minitel terminals via serial connection. Fully translated from French to English with modern Python 3 practices.

## Development Commands

### Running Minitia (Main Entry Point)

**IMPORTANT:** Always activate the virtual environment first!

```bash
# Method 1: Use the convenience script (recommended)
./run_minitia.sh /dev/ttyUSB0 --speed 4800

# Method 2: Manual activation
source venv/bin/activate
python minitia.py /dev/ttyUSB0 --speed 4800

# Options:
./run_minitia.sh /dev/serial0              # Auto-detect speed
./run_minitia.sh /dev/serial0 --speed 4800 # Manual speed
./run_minitia.sh --splash-screen           # Show splash screen
```

**Note:** Files prefixed with `__` are archived/deprecated (old examples, documentation, etc.)

### Testing with Emulator
```bash
# Terminal 1: Launch emulator with socat virtual serial ports
./run_emulator.sh 4800

# Terminal 2: Run Minitia with the virtual serial port
./run_minitia.sh /tmp/vminitel_pair2 --speed 4800
```

### Dependencies
```bash
# Core requirements (serial communication)
pip install pyserial>=3.5

# Optional: Image conversion
pip install Pillow>=8.0.0

# Optional: API integration examples
pip install requests>=2.28.0
```

## Critical Architecture Concepts

### 1. Initialization Sequence (MANDATORY)

Every Minitel program MUST follow this initialization sequence or the screen will show garbled text:

```python
from minitel import Minitel  # Import from minitel module

minitel = Minitel('/dev/serial0')
minitel.detect_speed()           # Auto-detect baud rate
minitel.identify()                # Query device capabilities
minitel.set_mode('VIDEOTEX')     # Set standard mode
minitel.configure_keyboard(extended=True, cursor=False, lowercase=True)
minitel.set_echo(False)          # CRITICAL: Disable keyboard echo
minitel.clear()
minitel.set_cursor_visible(False)

# NOW you can use minitel.send() and other methods
```

**Why this matters**: Skipping `set_echo(False)` is the #1 cause of screen corruption. The Minitel echoes keystrokes by default, creating duplicate characters and losing display control.

See INITIALIZATION_GUIDE.md for detailed explanation.

### 2. Module Architecture

The codebase is organized into a clean module structure:

**Root Level** - Entry points only:
- `minitia.py` - Main AI-powered Minitel application (production entry point)
- `minitel_emulator.py` - Terminal-based Minitel emulator (testing entry point)
- `run_emulator.sh` - Emulator launcher script

**`minitel/` Module** - All library code organized in a Python package:

**Core Layer** (character-level communication):
- `minitel/constants.py` - 100+ protocol constants, baud rates, color codes
- `minitel/sequence.py` - Unicode ↔ Minitel character encoding, accent support
- `minitel/minitel.py` - Serial I/O, threading, device control

**Image Layer**:
- `minitel/image_minitel.py` - PIL/Pillow → Minitel semi-graphics conversion

**UI Framework** (`minitel/ui/` directory):
- `minitel/ui/base.py` - UIElement abstract base class
- `minitel/ui/text_field.py` - Text input with cursor and editing
- `minitel/ui/menu.py` - Keyboard-navigable selection lists
- `minitel/ui/label.py` - Static text display
- `minitel/ui/container.py` - Multi-element focus management

**Integration Layer**:
- `minitel/minitel_formatter.py` - Parse color tags `{fg:red bg:blue|text}` → Minitel sequences
- `minitel/api_response_handler.py` - Process API responses with color formatting
- `minitel/smart_wrapper.py` - Text wrapping for 40-column display

**Usage in your code:**
```python
from minitel import Minitel, ImageMinitel, MinitelFormatter
from minitel.ui import TextField, Menu, Container, Label
```

### 3. Serial Communication Pattern

The Minitel class uses **threaded I/O** for asynchronous communication:

```python
# Two background threads handle serial I/O
input_thread → reads serial port → input_queue
output_thread ← writes serial port ← output_queue

# Main thread uses queue.Queue for thread-safe communication
minitel.send(data)      # → output_queue → serial port
data = minitel.receive() # ← input_queue ← serial port
```

Key methods in minitel/minitel.py:
- `_write_data(data)` - Thread-safe write to serial
- `_read_data()` - Thread-safe read from serial
- `_input_loop()` - Background thread reading serial → input_queue
- `_output_loop()` - Background thread writing output_queue → serial

### 4. Character Encoding Flow

```
Unicode text → Sequence.encode() → Minitel bytes
             ↓
    Accent handling (é→E accent escape)
    Character canonicalization
    Mode-specific encoding (VIDEOTEX/MIXED/TELEINFO)
             ↓
    Minitel terminal displays text
```

The `Sequence` class (minitel/sequence.py) handles:
- Unicode normalization
- Accent conversion using escape sequences
- Special character mapping (€, £, §, etc.)
- Mode-aware byte generation

### 5. Color/Formatting System

Two approaches for colors:

**Direct API** (low-level):
```python
minitel.color(character='white', background='blue')
minitel.send('Colored text')
```

**Tag-based formatting** (high-level):
```python
from minitel import MinitelFormatter

formatter = MinitelFormatter(minitel)
formatted = formatter.format_text("Normal {fg:red bg:blue|Colored} Normal")
minitel.send(formatted)
```

Color codes are in minitel/constants.py:MINITEL_COLORS (0-7: black, red, green, yellow, blue, magenta, cyan, white)

### 6. Emulator Architecture

`minitel_emulator.py` provides hardware-free testing:
- Uses `curses` for terminal rendering
- Creates 40×24 character grid
- Parses Minitel escape sequences
- Responds to protocol queries (speed detection, device ID)
- Works with `socat` virtual serial ports

Workflow:
```
Terminal 1: ./run_emulator.sh 4800
Terminal 2: python3 minitia.py /tmp/vminitel_pair2 --speed 4800
```

See __EMULATOR_GUIDE.md (archived) for setup details.

## Common Patterns

### Creating Interactive UI
```python
from minitel import Minitel
from minitel.ui import Container, TextField, Label, Menu

container = Container(minitel)
container.add_element(Label(minitel, x=1, y=1, width=30, text="Prompt:"))
container.add_element(TextField(minitel, x=1, y=3, width=20, color='cyan'))
container.run()  # Handles focus, keyboard input, display
```

### Image Display
```python
from minitel import ImageMinitel
from PIL import Image

img = Image.open('photo.jpg')
img.thumbnail((80, 72))  # Minitel max resolution
converter = ImageMinitel(minitel)
converter.import_image(img)
converter.send(x=1, y=1)
```

### Speed Detection and Upgrade
```python
# Auto-detect current speed
speed = minitel.detect_speed()  # Tests 9600, 4800, 1200, 300 bps

# Upgrade if supported
if minitel.capabilities.get('max_speed', 1200) >= 9600:
    minitel.set_speed(9600)
```

## Translation Context

This codebase was fully translated from French to English:
- Method names: `affiche()` → `display()`, `efface()` → `clear()`, etc.
- Variable names: `largeur` → `width`, `hauteur` → `height`, etc.
- File names: snake_case convention throughout

See __MIGRATION_SUMMARY.md (archived) for complete translation mappings.

## File Structure

```
# Root level - Entry points and config
minitia.py                  - Main AI-powered Minitel app (entry point)
minitel_emulator.py         - Terminal emulator (entry point)
run_emulator.sh             - Emulator launcher script
requirements*.txt           - Dependencies
README.md, CLAUDE.md        - Documentation
assets/                     - Images and resources

# minitel/ - Core library module
minitel/
  __init__.py              - Package exports
  minitel.py               - Core serial controller
  sequence.py              - Character encoding/decoding
  constants.py             - Protocol constants (100+ entries)
  image_minitel.py         - Image → semi-graphics conversion
  minitel_formatter.py     - Color tag parser
  api_response_handler.py  - API integration helper
  smart_wrapper.py         - Text wrapping utility

  ui/
    __init__.py            - UI package exports
    base.py                - UIElement base class
    text_field.py          - Text input widget
    menu.py                - Selection menu widget
    label.py               - Static text widget
    container.py           - Focus/layout manager

# Archived files (prefixed with __)
__main.py                  - Old example launcher
__demo.py                  - Old validation script
__test_accents.py          - Accent tests
__*_GUIDE.md               - Old documentation
__*.txt                    - Old summaries
```

## Baud Rates and Hardware

Supported speeds: 300, 1200, 4800, 9600 bps
Default: 1200 bps (standard Minitel)

Serial configuration:
- 7 data bits
- Even parity
- 1 stop bit

Common serial devices:
- `/dev/serial0` (Raspberry Pi)
- `/dev/ttyUSB0` (USB adapter)
- `/dev/pts/N` (virtual ports with socat)

## Important Constants

From minitel/constants.py:
- `ESCAPE = 0x1B` - Escape character for control sequences
- `CSI = bytes([0x1B, 0x5B])` - Control Sequence Introducer
- `FORM_FEED = 0x0C` - Clear screen
- `CURSOR_ON/OFF = 0x11/0x14` - Cursor visibility
- `REPEAT = 0x12` - Character repeat prefix
- `MINITEL_COLORS` - Color name → code mapping
- `BAUD_* constants` - Speed negotiation codes

## Python 3 Modernizations

- Native f-strings for formatting
- `queue.Queue` (not Queue.Queue)
- Threading with `daemon=True`
- Proper bytes/str separation
- Type hints in docstrings
- Assertion-based validation

## Testing Without Hardware

Use the emulator:
```bash
# Terminal 1: Start emulator
./run_emulator.sh 4800

# Terminal 2: Run Minitia
./run_minitia.sh /tmp/vminitel_pair2 --speed 4800
```

## Known Limitations

- Emulator doesn't render semi-graphics visually (text only)
- No bidirectional keyboard input in emulator
- Image conversion limited to 80×72 pixels
- UI framework is single-threaded (no async UI)

## Entry Points

**Primary:**
- `minitia.py` - AI-powered Minitel application (production)
- `minitel_emulator.py` - Minitel terminal emulator (testing)

**Archived (prefixed with `__`):**
- `__main.py` - Old interactive example menu
- `__demo.py` - Old module validation
- `__test_accents.py` - Accent encoding tests
- `__api_integration_example.py` - API usage example
