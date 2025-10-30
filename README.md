# PyMinitel v2.0 - AI-Powered Minitel Terminal

A modern Python 3 library for controlling vintage French Minitel terminals via serial connection, featuring AI-powered interactive interface and clean modular architecture.

> **Largely inspired by** [Zigazou/PyMinitel](https://github.com/Zigazou/PyMinitel) - A huge thanks to the original project that made this possible!

## ✨ Features

- 🤖 **AI-Powered Interface** - Minitia: Interactive AI assistant for your Minitel
- 🎨 **Rich UI Framework** - TextField, Menu, Label, Container widgets
- 🖼️  **Image Support** - Convert PIL/Pillow images to Minitel semi-graphics
- 📡 **Serial Communication** - Threaded I/O for asynchronous operations
- 🎭 **Terminal Emulator** - Test without hardware using built-in emulator
- ⚡ **Multi-Speed** - Auto-detection and support for 300-9600 bps
- 🎯 **Color Formatting** - Tag-based color system `{fg:red bg:blue|text}`
- 🐍 **Modern Python 3** - Clean, documented, with type hints

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd py-minitel

# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Running Minitia (AI-Powered Interface)

```bash
# With convenience script (auto-activates venv)
./run_minitia.sh /dev/ttyUSB0 --speed 4800

# Or manually
source venv/bin/activate
python minitia.py /dev/ttyUSB0 --speed 4800

# With splash screen
./run_minitia.sh /dev/serial0 --splash-screen
```

### Testing Without Hardware

Use the built-in terminal emulator:

```bash
# Terminal 1: Start the emulator
./run_emulator.sh 4800

# Terminal 2: Run Minitia
./run_minitia.sh /tmp/vminitel_pair2 --speed 4800
```

## 📦 Project Structure

```
py-minitel/
├── minitia.py              # AI-powered Minitel interface (main entry point)
├── run_minitia.sh          # Convenience launcher (auto-activates venv)
├── run_emulator.sh         # Terminal emulator launcher
├── minitel_emulator.py     # Software Minitel emulator
│
├── minitel/                # Core library package
│   ├── minitel.py          # Serial controller (threaded I/O)
│   ├── sequence.py         # Character encoding (Unicode ↔ Minitel)
│   ├── constants.py        # Protocol constants (100+ entries)
│   ├── image_minitel.py    # PIL image → Minitel conversion
│   ├── minitel_formatter.py # Color tag parser
│   ├── api_response_handler.py # API integration
│   ├── smart_wrapper.py    # Text wrapping
│   └── ui/                 # UI widget framework
│       ├── base.py         # UIElement base class
│       ├── text_field.py   # Text input with editing
│       ├── menu.py         # Keyboard-navigable menu
│       ├── label.py        # Static text display
│       └── container.py    # Multi-element container
│
├── assets/                 # Images and resources
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## 💻 Usage Examples

### Basic Communication

```python
from minitel import Minitel

# Create connection
minitel = Minitel('/dev/serial0')

# REQUIRED: Initialization sequence
minitel.detect_speed()           # Auto-detect baud rate
minitel.identify()                # Query device capabilities
minitel.set_mode('VIDEOTEX')     # Set standard mode
minitel.configure_keyboard(extended=True, cursor=False, lowercase=True)
minitel.set_echo(False)          # CRITICAL: Disable keyboard echo
minitel.clear()
minitel.set_cursor_visible(False)

# Now you can use the Minitel
minitel.send('Hello Minitel!')
minitel.color(character='white', background='blue')
minitel.set_position(10, 5)
minitel.send('Colored text!')

# Cleanup
minitel.close()
```

### Interactive UI

```python
from minitel import Minitel
from minitel.ui import Container, TextField, Label

minitel = Minitel('/dev/serial0')
# ... initialization sequence ...

# Create UI
container = Container(minitel)
container.add_element(Label(minitel, 1, 1, 30, "Enter your name:"))
container.add_element(TextField(minitel, 1, 3, 20, color='cyan'))

# Run (handles keyboard input and display)
container.run()
```

### Image Display

```python
from minitel import Minitel, ImageMinitel
from PIL import Image

minitel = Minitel('/dev/serial0')
# ... initialization sequence ...

# Load and convert image
img = Image.open('photo.jpg')
img.thumbnail((80, 72))  # Max Minitel resolution

converter = ImageMinitel(minitel)
converter.import_image(img)
converter.send(1, 1)  # Display at position (1,1)
```

### Color Formatting with Tags

```python
from minitel import Minitel, MinitelFormatter

minitel = Minitel('/dev/serial0')
# ... initialization sequence ...

formatter = MinitelFormatter()
formatted = formatter.format_text(
    "Welcome to {fg:red bg:white|Minitel}! "
    "This is {fg:green|colored} text."
)
minitel.send(formatted)
```

## ⚠️ CRITICAL: Initialization Sequence

**If your Minitel screen shows garbled/corrupted text**, you skipped the initialization!

**Every Minitel program MUST follow this sequence:**

1. `detect_speed()` - Auto-detect baud rate (9600, 4800, 1200, or 300 bps)
2. `identify()` - Query device capabilities
3. `set_mode('VIDEOTEX')` - Set standard operating mode
4. `configure_keyboard()` - Configure keyboard behavior
5. **`set_echo(False)`** - **CRITICAL!** Disable keyboard echo
6. `clear()` - Clear screen
7. `set_cursor_visible(False)` - Hide cursor

**Why `set_echo(False)` is critical**: By default, the Minitel echoes keystrokes to the screen. Without disabling this, you lose control of the display and get duplicate characters.

See `CLAUDE.md` for detailed explanation.

## 🎯 Hardware Setup

### Requirements

1. **Minitel Terminal** - Any French Minitel (1, 1B, 2, etc.)
2. **Serial Connection**:
   - USB-to-Serial adapter (FTDI, PL2303, CH340, etc.)
   - Or DIN to DB9 adapter + USB-Serial converter
3. **Serial Port**:
   - Linux: `/dev/ttyUSB0`, `/dev/serial0`
   - macOS: `/dev/tty.usbserial-*`
   - Windows: `COM3`, `COM4`, etc.

### Serial Configuration

- **Baud Rate**: 300, 1200, 4800, or 9600 bps (auto-detected)
- **Data Bits**: 7
- **Parity**: Even
- **Stop Bits**: 1

### Permissions (Linux)

```bash
# Add user to dialout group
sudo usermod -a -G dialout $USER

# Or set permissions on device
sudo chmod 666 /dev/ttyUSB0
```

## 🎭 Minitel Emulator

Test your applications without physical hardware using the built-in emulator:

```bash
# Terminal 1: Start emulator (creates virtual serial ports with socat)
./run_emulator.sh 4800

# Terminal 2: Run your application
./run_minitia.sh /tmp/vminitel_pair2 --speed 4800
```

The emulator displays a 40×24 character Minitel screen in your terminal with color support.

**Requirements**: `socat` for virtual serial ports
- macOS: `brew install socat`
- Linux: `apt-get install socat` or `yum install socat`

## 📋 Minitia - AI-Powered Interface

Minitia is the main application that provides an AI-powered interactive interface for Minitel terminals:

**Features**:
- 🤖 Natural language queries sent to AI backend
- 🎨 Color-formatted responses with tag support
- 🖼️  Splash screen with logo
- 📅 French date display
- ⌨️  Interactive text input
- 🔄 Automatic failover to backup API

**Usage**:
```bash
./run_minitia.sh /dev/ttyUSB0 --speed 4800 --splash-screen
```

**How it works**:
1. Displays welcome banner with current date
2. Prompts user for question via TextField widget
3. Shows animated "searching" indicator
4. Sends query to AI API
5. Displays formatted response with colors
6. Allows multiple queries in one session

## 🔧 Development

### Module Structure

The project uses a clean modular architecture:

```python
# Import from minitel package
from minitel import Minitel, ImageMinitel, MinitelFormatter
from minitel.ui import TextField, Menu, Container, Label
```

**Core modules**:
- `minitel/minitel.py` - Serial communication, threading, device control
- `minitel/sequence.py` - Unicode ↔ Minitel character encoding
- `minitel/constants.py` - 100+ protocol constants and color codes

**UI Framework**:
- `minitel/ui/base.py` - UIElement abstract base class
- `minitel/ui/text_field.py` - Text input with cursor and editing
- `minitel/ui/menu.py` - Keyboard-navigable selection menu
- `minitel/ui/label.py` - Static text label
- `minitel/ui/container.py` - Multi-element focus manager

**Integration**:
- `minitel/minitel_formatter.py` - Parse `{fg:color bg:color|text}` tags
- `minitel/api_response_handler.py` - Process API responses
- `minitel/smart_wrapper.py` - Smart text wrapping (doesn't break tags)

### Running Tests

```bash
# Activate virtual environment
source venv/bin/activate

# Test imports
python -c "from minitel import Minitel; print('✓ Imports OK')"

# Test with emulator
./run_emulator.sh 4800          # Terminal 1
./run_minitia.sh /tmp/vminitel_pair2 --speed 4800  # Terminal 2
```

## 🐍 Python 3 Features

- Native f-string formatting
- Modern `queue.Queue` for threading
- `daemon=True` threading parameter
- Proper bytes/str separation
- Type hints in docstrings
- Comprehensive assertions

## 📚 Documentation

- **README.md** (this file) - Quick start and usage guide
- **CLAUDE.md** - Detailed architecture and development guide
- **Docstrings** - Every class and method fully documented
- **Example code** - `minitia.py` as complete working example

## 🤝 Credits & Inspiration

This project is **largely inspired by** [Zigazou/PyMinitel](https://github.com/Zigazou/PyMinitel), which provided the foundation and inspiration for this modernized version. Many thanks to the original author!

**What's different in v2.0:**
- Complete rewrite for Python 3 with modern practices
- AI-powered interactive interface (Minitia)
- Modular package architecture (`minitel/` package)
- Terminal emulator for hardware-free testing
- Tag-based color formatting system
- Enhanced UI framework with focus management
- Comprehensive documentation

## 📝 License

See COPYING file in repository

## 📖 Additional Resources

- **Original PyMinitel** - https://github.com/Zigazou/PyMinitel
- **Minitel History** - https://fr.wikipedia.org/wiki/Minitel
- **Videotex Standard** - https://en.wikipedia.org/wiki/Videotex
- **Minitel Hacking** - https://www.minitel.org/

---

**Status**: ✅ Production Ready
**Python**: 3.6+
**Encoding**: UTF-8
**Last Updated**: October 2025
