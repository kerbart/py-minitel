#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minitia: Direct AI-powered Minitel API interface."""

import sys
import time
import argparse
from pathlib import Path
from datetime import datetime
import locale
import threading

# Try to import requests for API integration
try:
    import requests
except ImportError:
    requests = None

# Set locale to French for date formatting
try:
    locale.setlocale(locale.LC_TIME, 'fr_FR.UTF-8')
except:
    try:
        locale.setlocale(locale.LC_TIME, 'fr_FR')
    except:
        pass  # Fallback to default locale

# Import from minitel module
Minitel = None
ImageMinitel = None
TextField = None

try:
    from minitel import Minitel, ImageMinitel
    from minitel.ui import TextField
except Exception as e:
    # If imports fail (e.g., PySerial not installed), we'll handle it gracefully
    print(f"Warning: Could not import all modules: {e}")
    print("Some features may not work without PySerial installed.")


def sanitize_for_minitel(text):
    """
    Nettoie le texte pour qu'il soit compatible avec iso-8859-1 (latin-1).

    Remplace les caractères non-supportés par des équivalents.
    Cela évite les erreurs d'encodage lors de l'envoi au Minitel.
    """
    # Caractères problématiques et leurs remplaçants
    replacements = {
        'œ': 'oe',  # ligature oe minuscule
        'Œ': 'OE',  # ligature OE majuscule
        'æ': 'ae',  # ligature ae minuscule
        'Æ': 'AE',  # ligature AE majuscule
        '"': '"',   # guillemet courbe début
        '"': '"',   # guillemet courbe fin
        ''': "'",   # apostrophe courbe
        ''': "'",   # apostrophe courbe
        '–': '-',   # tiret demi-cadratin
        '—': '-',   # tiret cadratin
        '…': '...',  # points de suspension
        '‟': '"',   # guillemet basculé
        '‛': "'",   # apostrophe basculée
    }

    result = text
    for char, replacement in replacements.items():
        result = result.replace(char, replacement)

    # Essayer d'encoder en latin-1 pour vérifier
    try:
        result.encode('iso-8859-1')
        return result
    except UnicodeEncodeError as e:
        # S'il y a encore des caractères problématiques, les remplacer par "?"
        print(f"⚠️  Caractère problématique trouvé: {e}")
        return result.encode('iso-8859-1', errors='replace').decode('iso-8859-1')


class SearchAnimation:
    """Animated search indicator for Minitel."""

    def __init__(self, minitel):
        self.minitel = minitel
        self.running = False
        self.thread = None

    def _animate(self):
        """Animation loop running in separate thread."""
        base_text = "Je cherche sur internet"
        dots_cycle = ["   ", ".  ", ".. ", "..."]
        cycle_index = 0

        # Display base text once
        self.minitel.clear()
        self.minitel.set_position(1, 1)
        self.minitel.color(character='cyan')
        self.minitel.send(base_text)

        while self.running:
            # Position cursor after base text for dots animation
            # base_text has 23 characters, so position at column 24
            self.minitel.set_position(24, 1)

            # Display only the animated dots
            self.minitel.send(dots_cycle[cycle_index])

            # Cycle through dots
            cycle_index = (cycle_index + 1) % len(dots_cycle)

            # Wait before next animation frame
            time.sleep(0.5)

    def start(self):
        """Start the animation in a background thread."""
        if self.running:
            return

        self.running = True
        self.thread = threading.Thread(target=self._animate, daemon=True)
        self.thread.start()

    def stop(self):
        """Stop the animation."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=1)


def display_welcome_banner(minitel):
    """Display a nice welcome banner with logo, date, and input area."""
    minitel.clear()

    # Try to display the logo
    try:
        from PIL import Image
        script_dir = Path(__file__).parent
        logo_path = script_dir / 'assets' / 'minitia-small.jpg'

        if logo_path.exists():
            print(f"Loading Minitia logo: {logo_path}")
            img = Image.open(logo_path)

            # Resize logo to 40x40 pixels (20x20 characters in semigraphic)
            # This fits nicely above the banner
            img = img.resize((40, 40), Image.Resampling.LANCZOS)

            converter = ImageMinitel(minitel)
            converter.import_image(img)

            # Display logo at position (1, 1)
            converter.send(1, 1)
            print("✓ Logo displayed")
    except Exception as e:
        print(f"Could not display logo: {e}")

    # Mois en français
    months_fr = {
        1: 'janvier', 2: 'février', 3: 'mars', 4: 'avril', 5: 'mai', 6: 'juin',
        7: 'juillet', 8: 'août', 9: 'septembre', 10: 'octobre', 11: 'novembre', 12: 'décembre'
    }

    # Ligne 16: Ligne blanche (fond blanc)
    minitel.set_position(1, 16)
    minitel.color(character='white', background='white')
    minitel.send("                                        ")

    # Ligne 17: Bandeau blanc avec texte noir
    minitel.set_position(1, 17)
    minitel.color(character='black', background='white')
    title = "  MINITIA : le minitel sous IA  "
    # Pad to exactly 40 chars with spaces
    minitel.send(title.ljust(40))

    # Ligne 18: Date en français avec fond blanc
    minitel.set_position(1, 18)
    minitel.color(character='black', background='white')
    # Get today's date in French
    now = datetime.now()
    day = now.day
    month = months_fr[now.month]
    year = now.year
    today = f"{day} {month} {year}"
    # Pad with spaces to fill 40 chars, centered-ish
    date_str = f"  {today}  "
    minitel.send(date_str.ljust(40))

    # Ligne 19: Ligne blanche (fond blanc)
    minitel.set_position(1, 19)
    minitel.color(character='white', background='white')
    minitel.send("                                        ")

    # Reset colors to default
    minitel.color(character='white', background='black')


def ask_ai_question(minitel):
    """Main loop for AI-powered Minitel interaction.

    Continuously prompts for questions, sends them to the API,
    and displays responses. Allows multiple queries in one session.
    """
    print("Starting Minitia AI Query Service...")

    if requests is None:
        minitel.clear()
        minitel.set_position(1, 1)
        minitel.color(character='red')
        minitel.send("Requests module not installed!")
        minitel.set_position(1, 3)
        minitel.send("Run: pip install requests")
        time.sleep(3)
        return

    # API Configuration with failover
    API_BASE_URL = "https://minitel.kerliane.eu"
    API_BACKUP_URL = "https://minitel-backup.kerliane.eu"
    API_KEY = "095F-DS98F-0999D8F-DL4455DJLK"
    CLIENT_UUID = "7de23695-61cb-4f8e-ae9b-b5fc5406c22b"

    # Main loop - allows multiple questions
    while True:
        try:
            # Display welcome banner with logo, date
            display_welcome_banner(minitel)

            # Display question prompt on line 23
            minitel.set_position(1, 23)
            minitel.color(character='cyan')
            minitel.send("Question: ")

            # Create text field for user input (ligne 23, starting at column 11)
            # The TextField will display next to "Question: "
            question_field = TextField(minitel, 11, 23, 29, max_length=80, value='')
            question_field.display()
            question_field.handle_activation()

            print("\nWaiting for user question...")
            print("(User should type on Minitel, press SEND to submit)")

            # Read user input
            while True:
                try:
                    sequence = minitel.receive_sequence(block=True, timeout=60)

                    # Ignore empty sequences
                    if not sequence or not sequence.values:
                        continue

                    # Check if SEND key was pressed (0x0D = carriage return)
                    if sequence.values[0] == 0x0D:
                        break

                    # Pass to text field for processing
                    question_field.handle_key(sequence)

                except Exception as e:
                    # Detailed logging for debugging
                    print(f"\n⚠️  Input error: {e}")
                    print(f"   Error type: {type(e).__name__}")
                    if 'sequence' in locals():
                        if sequence and sequence.values:
                            print(f"   Hex dump: {' '.join(f'{v:02x}' for v in sequence.values[:20])}")
                    continue

            question_field.handle_deactivation()
            user_question = question_field.value

            if not user_question.strip():
                # Empty question, ask again
                print("(Empty question, trying again...)")
                continue

            # Start animated "searching" indicator
            animation = SearchAnimation(minitel)
            animation.start()

            print(f"\nSending question to API: '{user_question}'")

            # Send request to API with failover support
            try:
                api_urls = [API_BASE_URL, API_BACKUP_URL]
                response = None
                last_error = None

                for api_url in api_urls:
                    try:
                        print(f"Trying API: {api_url}")
                        response = requests.post(
                            f"{api_url}/ask",
                            json={
                                "query": user_question,
                                "language": "fr-FR",
                                "responseType": "FULL",
                                "from": CLIENT_UUID
                            },
                            timeout=30
                        )

                        # Check if we got a valid response (200 OK)
                        if response.status_code == 200:
                            print(f"✓ API responded successfully: {api_url}")
                            break
                        else:
                            # Got an HTTP error (like 530), try next API
                            print(f"✗ API returned error {response.status_code}: {api_url}")
                            if api_url == api_urls[-1]:
                                # This was the last URL, keep the response to show error
                                break
                            # Otherwise, continue to next URL
                            continue

                    except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
                        last_error = e
                        print(f"✗ Failed to reach {api_url}: {type(e).__name__}")
                        if api_url == api_urls[-1]:
                            # This was the last URL, propagate the error
                            raise
                        # Otherwise, continue to next URL
                        continue

                if response and response.status_code == 200:
                    # Stop animation before displaying response
                    animation.stop()

                    api_response = response.json()
                    answer_text = api_response.get("content", "No response")

                    print(f"\nAPI Response (before cleanup):\n{answer_text[:200]}...")

                    # Nettoyer le texte pour la compatibilité iso-8859-1
                    answer_text = sanitize_for_minitel(answer_text)

                    print(f"✓ Text sanitized for Minitel")

                    # Parser les tags de couleur
                    from minitel import MinitelFormatter

                    formatter = MinitelFormatter()

                    # Clear screen for response display
                    minitel.clear()
                    minitel.set_position(1, 1)

                    # Display response with smart line wrapping
                    # (wrap_smart() ne casse pas les tags)
                    lines = answer_text.split('\n')
                    line_num = 1

                    for line in lines:
                        if line_num > 23:  # Minitel has 24 lines, reserve 1 for prompt
                            break

                        # Smart wrap to 40 characters without breaking tags
                        wrapped_lines = formatter.wrap_smart(line, width=40)

                        for wrapped_line in wrapped_lines:
                            if line_num > 23:
                                break

                            minitel.set_position(1, line_num)
                            # Parser la ligne pour les couleurs
                            line_seq = formatter.format_text(wrapped_line)
                            minitel.send(line_seq)
                            line_num += 1

                    # Prompt at bottom - allow user to press key to continue
                    minitel.set_position(1, 24)
                    minitel.color(character='yellow')
                    minitel.send("Appuyez pour continuer...")

                    print("\nWaiting for user to press key...")
                    try:
                        minitel.receive_sequence(block=True, timeout=120)
                    except Exception as e:
                        print(f"Timeout waiting for key: {e}")

                    # Continue loop to ask another question
                    continue

                else:
                    # Stop animation before displaying error
                    animation.stop()

                    minitel.clear()
                    minitel.set_position(1, 1)
                    minitel.color(character='red')
                    minitel.send(f"API Error: {response.status_code}")
                    minitel.set_position(1, 3)
                    minitel.send(response.text[:40])
                    time.sleep(3)
                    print(f"API Error: {response.status_code}")
                    print(response.text)
                    # Continue loop to try again
                    continue

            except requests.exceptions.Timeout:
                # Stop animation before displaying error
                animation.stop()

                minitel.clear()
                minitel.set_position(1, 1)
                minitel.color(character='red')
                minitel.send("Request timeout!")
                minitel.set_position(1, 3)
                minitel.send("Both API servers not responding")
                time.sleep(3)
                print("Request timeout - both servers tried")
                continue

            except requests.exceptions.ConnectionError:
                # Stop animation before displaying error
                animation.stop()

                minitel.clear()
                minitel.set_position(1, 1)
                minitel.color(character='red')
                minitel.send("Connection error!")
                minitel.set_position(1, 3)
                minitel.send("Both API servers unreachable")
                time.sleep(3)
                print("Connection error - both servers tried")
                continue

            except Exception as e:
                # Stop animation before displaying error
                animation.stop()

                minitel.clear()
                minitel.set_position(1, 1)
                minitel.color(character='red')
                minitel.send(f"Error: {str(e)[:30]}")
                minitel.set_position(1, 3)
                minitel.send("Check network and API")
                time.sleep(3)
                print(f"Error: {e}")
                continue

        except NameError as e:
            minitel.clear()
            minitel.set_position(1, 1)
            minitel.color(character='red')
            minitel.send("Error: TextField not available")
            minitel.set_position(1, 3)
            minitel.send("Check UI module imports")
            time.sleep(3)
            print(f"NameError: {e}")
            break

        except KeyboardInterrupt:
            print("\nUser interrupted (Ctrl+C)")
            break

        except Exception as e:
            print(f"Unexpected error in main loop: {e}")
            minitel.clear()
            minitel.set_position(1, 1)
            minitel.color(character='red')
            minitel.send("Unexpected error!")
            minitel.set_position(1, 3)
            minitel.send(str(e)[:40])
            time.sleep(3)
            break

    print("Minitia session ended.")


def display_splash_screen(minitel):
    """Display splash screen with Minitia logo.

    Loads and displays assets/minitia.jpg on the Minitel.
    """
    # Build path relative to this script
    script_dir = Path(__file__).parent
    splash_path = script_dir / 'assets' / 'minitia.jpg'

    if not splash_path.exists():
        print(f"Splash screen not found: {splash_path}")
        return

    try:
        from PIL import Image
        print(f"Loading splash screen: {splash_path}")
        img = Image.open(splash_path)

        # Resize to fill Minitel screen (80x72 pixels, must be 2x3 multiples)
        # 80x72 = full screen (40x24 characters in semi-graphic mode)
        img = img.resize((80, 72), Image.Resampling.LANCZOS)

        print(f"Displaying splash screen at full screen (80x72 pixels)")

        # Convert and display
        converter = ImageMinitel(minitel)
        converter.import_image(img)
        minitel.clear()
        converter.send(1, 1)

        # Show splash for 1.5 seconds
        time.sleep(1.5)

    except ImportError:
        print("PIL/Pillow not installed - skipping splash screen")
    except Exception as e:
        print(f"Error displaying splash screen: {e}")


def main():
    """Main entry point for Minitia API interface."""
    if Minitel is None:
        print("ERROR: PySerial module not installed")
        print("\nTo use this program, install PySerial:")
        print("  pip install pyserial")
        sys.exit(1)

    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Minitia: AI-powered Minitel interface')
    parser.add_argument('device', nargs='?', default='/dev/serial0',
                        help='Serial device (default: /dev/serial0)')
    parser.add_argument('--splash-screen', action='store_true',
                        help='Display splash screen on startup')
    parser.add_argument('--speed', type=int, choices=[300, 1200, 4800, 9600],
                        help='Set serial port speed (default: auto-detect)')
    args = parser.parse_args()

    device = args.device
    show_splash = args.splash_screen
    manual_speed = args.speed

    print(f"Connecting to Minitel on {device}...")

    try:
        minitel = Minitel(device)
        print("Connected!")

        # CRITICAL: Initialize Minitel - these steps MUST be done first!
        print("\nInitializing Minitel...")

        # Step 1: Detect or set speed
        if manual_speed:
            print(f"  - Setting speed to {manual_speed} bps...", end=" ", flush=True)
            minitel._serial.baudrate = manual_speed
            minitel.speed = manual_speed
            print(f"OK (serial port now at {minitel._serial.baudrate} bps)")
        else:
            print("  - Detecting speed...", end=" ", flush=True)
            speed = minitel.detect_speed()
            if speed > 0:
                # Clear input buffer after speed change to avoid stale data
                try:
                    while minitel.input_queue.qsize() > 0:
                        minitel.input_queue.get_nowait()
                except:
                    pass
                time.sleep(0.1)  # Brief delay for synchronization
                print(f"OK ({speed} bps, serial port at {minitel._serial.baudrate} bps)")
            else:
                print("FAILED - continuing with default 1200 bps")

        # Step 2: Identify Minitel and get capabilities
        print("  - Identifying device...", end=" ", flush=True)
        minitel.identify()
        print(f"OK ({minitel.capabilities.get('name', 'Unknown')})")

        # Step 3: Optionally upgrade speed (if device supports it)
        if minitel.capabilities.get('max_speed', 1200) >= 9600:
            print("  - Setting speed to 9600 bps...", end=" ", flush=True)
            if minitel.set_speed(9600):
                print("OK")
            else:
                print("FAILED - using current speed")

        # Step 4: Set mode to VIDEOTEX (standard mode)
        print("  - Setting mode to VIDEOTEX...", end=" ", flush=True)
        if minitel.set_mode('VIDEOTEX'):
            print("OK")
        else:
            print("FAILED")

        # Step 5: Configure keyboard for extended mode
        print("  - Configuring keyboard...", end=" ", flush=True)
        if minitel.configure_keyboard(extended=True, cursor=False, lowercase=True):
            print("OK")
        else:
            print("FAILED")

        # Step 6: Turn off keyboard echo (CRITICAL!)
        print("  - Disabling keyboard echo...", end=" ", flush=True)
        if minitel.set_echo(False):
            print("OK")
        else:
            print("FAILED")

        # Step 7: Clear screen and hide cursor
        print("  - Clearing screen and hiding cursor...", end=" ", flush=True)
        minitel.clear()
        minitel.set_cursor_visible(False)
        print("OK")

        print("\nMinitel initialized and ready!\n")

        # Display splash screen if requested
        if show_splash:
            display_splash_screen(minitel)

        # Ask a question to the AI
        ask_ai_question(minitel)

    except Exception as e:
        print(f"Failed to connect: {e}")
        print(f"Make sure:")
        print(f"  1. A Minitel is connected to {device}")
        print(f"  2. The device file exists and is readable")
        print(f"  3. You have permission to access the serial port")
        sys.exit(1)

    finally:
        if 'minitel' in locals():
            minitel.close()
            print("Connection closed.")


if __name__ == '__main__':
    main()
